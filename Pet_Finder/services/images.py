"""Server-side decoding and metadata removal; no storage or network side effects."""
from dataclasses import dataclass, field
from io import BytesIO
from uuid import uuid4
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 16_000_000
MAX_EDGE = 2048


class ImageValidationError(ValueError):
    pass


@dataclass(frozen=True)
class SanitizedImage:
    content: bytes = field(repr=False)
    filename: str
    width: int
    height: int
    media_type: str = "image/jpeg"


def sanitize_pet_image(content: bytes) -> SanitizedImage:
    """Ignore client filename/MIME. Verify then decode pixels and encode fresh JPEG.

    This is a real server-side validation primitive, not an authorization to upload
    or a replacement for owner/content enforcement at the Xano storage endpoint.
    """
    if not isinstance(content, bytes) or not 0 < len(content) <= MAX_BYTES:
        raise ImageValidationError("Foto vazia ou maior que 5 MiB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(content)) as probe:
                if probe.format not in {"JPEG", "PNG", "WEBP"}:
                    raise ImageValidationError("Use JPEG, PNG ou WebP estático.")
                if probe.width * probe.height > MAX_PIXELS or getattr(probe, "n_frames", 1) != 1:
                    raise ImageValidationError("Foto animada ou com dimensões excessivas.")
                probe.verify()
            with Image.open(BytesIO(content)) as decoded:
                decoded.load()
                oriented = ImageOps.exif_transpose(decoded)
                oriented.thumbnail((MAX_EDGE, MAX_EDGE), Image.Resampling.LANCZOS)
                # New pixel surface intentionally carries no EXIF, GPS, ICC, XMP,
                # filename, comments or other source metadata.
                rgba = oriented.convert("RGBA")
                clean = Image.new("RGB", rgba.size, (255, 255, 255))
                clean.paste(rgba, mask=rgba.getchannel("A"))
                output = BytesIO()
                clean.save(output, format="JPEG", quality=85, optimize=True)
                data = output.getvalue()
                width, height = clean.size
                clean.close()
                rgba.close()
                oriented.close()
        if len(data) > MAX_BYTES:
            raise ImageValidationError("Foto processada excede o limite.")
        return SanitizedImage(data, uuid4().hex + ".jpg", width, height)
    except ImageValidationError:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ImageValidationError("Não foi possível validar esta foto.") from None


async def read_pet_upload(upload) -> SanitizedImage:
    """Read at most the byte limit plus one; never use or log the original name."""
    try:
        content = await upload.read(MAX_BYTES + 1)
        # Decoding must not block the Reflex event loop.
        import asyncio
        return await asyncio.to_thread(sanitize_pet_image, content)
    finally:
        await upload.close()
