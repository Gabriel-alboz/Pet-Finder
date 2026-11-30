"""Server-only attestation for sanitized pet photos; no remote side effects."""
import base64
import hashlib
import hmac
import json
import secrets
import time

from Pet_Finder.services.images import SanitizedImage, MAX_BYTES

MAX_LIFETIME_SECONDS = 120


def _base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def photo_payload(image: SanitizedImage, *, owner_id: int, pet_id: int, secret: bytes, now: int | None = None) -> tuple[str, str]:
    """Return sanitized JPEG base64 and a short-lived HS256 attestation.

    The Xano endpoint must independently validate this JWS, the digest, the
    authenticated owner, the pet, expiry, and unique nonce before any storage.
    This local primitive alone does not authorize an upload.
    """
    if (not isinstance(image, SanitizedImage) or not isinstance(image.content, bytes)
            or not image.content or len(image.content) > MAX_BYTES or image.media_type != "image/jpeg"
            or type(owner_id) is not int or owner_id <= 0 or type(pet_id) is not int or pet_id <= 0
            or not isinstance(secret, bytes) or len(secret) < 32):
        raise ValueError("Não foi possível preparar a foto.")
    timestamp = int(time.time()) if now is None else now
    if type(timestamp) is not int or timestamp < 0:
        raise ValueError("Não foi possível preparar a foto.")
    encoded_image = base64.b64encode(image.content).decode("ascii")
    claims = {"owner_id": owner_id, "pet_id": pet_id,
              "image_sha256": hashlib.sha256(encoded_image.encode("ascii")).hexdigest(),
              "iat": timestamp, "exp": timestamp + MAX_LIFETIME_SECONDS,
              "jti": secrets.token_hex(16), "purpose": "pet-photo-v1"}
    encode_json = lambda value: _base64url(json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    signing_input = encode_json({"alg": "HS256", "typ": "JWT"}) + "." + encode_json(claims)
    signature = hmac.digest(secret, signing_input.encode("ascii"), "sha256")
    return encoded_image, signing_input + "." + _base64url(signature)
