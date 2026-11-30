from io import BytesIO
import unittest
from unittest.mock import AsyncMock, patch
from PIL import Image, PngImagePlugin
from Pet_Finder.services.images import sanitize_pet_image, read_pet_upload, ImageValidationError, MAX_BYTES


def image_bytes(format="PNG", size=(20, 20), **save):
    output = BytesIO()
    with Image.new("RGB", size, "purple") as image:
        image.save(output, format=format, **save)
    return output.getvalue()


class ImageTests(unittest.TestCase):
    def test_real_jpeg_png_webp_decode_to_clean_jpeg(self):
        for fmt in ("JPEG", "PNG", "WEBP"):
            result = sanitize_pet_image(image_bytes(fmt))
            with Image.open(BytesIO(result.content)) as image:
                self.assertEqual(image.format, "JPEG")
                self.assertEqual(image.size, (20, 20))
            self.assertNotIn("content=", repr(result))
            self.assertTrue(result.filename.endswith(".jpg"))

    def test_metadata_is_not_preserved(self):
        info = PngImagePlugin.PngInfo()
        info.add_text("Comment", "PRIVATE_METADATA")
        result = sanitize_pet_image(image_bytes(pnginfo=info))
        self.assertNotIn(b"PRIVATE_METADATA", result.content)
        with Image.open(BytesIO(result.content)) as image:
            self.assertNotIn("Comment", image.info)
            self.assertFalse(image.getexif())

    def test_exif_is_removed_and_large_image_is_resized(self):
        exif = Image.Exif()
        exif[315] = "PRIVATE_AUTHOR"
        result = sanitize_pet_image(image_bytes("JPEG", (2100, 100), exif=exif))
        self.assertEqual(result.width, 2048)
        self.assertNotIn(b"PRIVATE_AUTHOR", result.content)

    def test_fake_truncated_empty_and_unsupported_bytes_rejected(self):
        for content in (b"", b"<svg>PRIVATE</svg>", b"not a jpeg", image_bytes()[:20], image_bytes("GIF")):
            with self.assertRaises(ImageValidationError) as error:
                sanitize_pet_image(content)
            self.assertNotIn("PRIVATE", str(error.exception))

    def test_animation_size_and_pixel_limits(self):
        output = BytesIO()
        with Image.new("RGB", (10,10), "purple") as a, Image.new("RGB", (10,10), "white") as b:
            a.save(output, format="PNG", save_all=True, append_images=[b], duration=100, loop=0)
        with self.assertRaises(ImageValidationError):
            sanitize_pet_image(output.getvalue())
        with self.assertRaises(ImageValidationError):
            sanitize_pet_image(b"x" * (MAX_BYTES + 1))
        with patch("Pet_Finder.services.images.MAX_PIXELS", 10):
            with self.assertRaises(ImageValidationError):
                sanitize_pet_image(image_bytes())


class UploadReadTests(unittest.IsolatedAsyncioTestCase):
    async def test_read_is_bounded_and_stream_always_closed(self):
        upload = AsyncMock()
        upload.read.return_value = b"bad"
        with self.assertRaises(ImageValidationError):
            await read_pet_upload(upload)
        upload.read.assert_awaited_once_with(MAX_BYTES + 1)
        upload.close.assert_awaited_once()
