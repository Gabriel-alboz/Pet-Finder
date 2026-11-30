import base64
import hashlib
import hmac
import json
import unittest
from io import BytesIO

from PIL import Image
from Pet_Finder.services.images import sanitize_pet_image
from Pet_Finder.services.photo_attestation import photo_payload


def decode(value):
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


class PhotoAttestationTests(unittest.TestCase):
    def setUp(self):
        stream = BytesIO()
        with Image.new("RGB", (3, 3), "red") as photo:
            photo.save(stream, format="PNG")
        self.image = sanitize_pet_image(stream.getvalue())

    def test_signature_binds_sanitized_bytes_identity_and_expiry(self):
        key = b"k" * 32
        encoded, token = photo_payload(self.image, owner_id=7, pet_id=9, secret=key, now=1000)
        header, payload, signature = token.split(".")
        self.assertEqual(decode(signature), hmac.digest(key, (header + "." + payload).encode(), "sha256"))
        claims = json.loads(decode(payload))
        self.assertEqual((claims["owner_id"], claims["pet_id"], claims["iat"], claims["exp"]), (7, 9, 1000, 1120))
        self.assertEqual(claims["image_sha256"], hashlib.sha256(encoded.encode("ascii")).hexdigest())
        self.assertEqual(base64.b64decode(encoded), self.image.content)
        self.assertEqual(claims["purpose"], "pet-photo-v1")
        self.assertNotIn(key.decode(), token)
        self.assertNotEqual(token, photo_payload(self.image, owner_id=7, pet_id=9, secret=key, now=1000)[1])

    def test_invalid_id_or_short_secret_is_rejected(self):
        for owner, pet, key in [(True, 1, b"k" * 32), (1, 0, b"k" * 32), (1, 1, b"short")]:
            with self.assertRaises(ValueError):
                photo_payload(self.image, owner_id=owner, pet_id=pet, secret=key)


if __name__ == "__main__":
    unittest.main()
