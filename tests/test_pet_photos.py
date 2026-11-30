import os
import unittest
from io import BytesIO
from unittest.mock import AsyncMock, patch

from PIL import Image
from Pet_Finder.services.images import sanitize_pet_image
from Pet_Finder.services.pet_photos import get_pet_photo, get_pet_photos, upload_pet_photo
from Pet_Finder.services.xano import XanoServiceUnavailable


class PetPhotoClientTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        stream = BytesIO()
        with Image.new("RGB", (3, 3), "red") as image:
            image.save(stream, format="PNG")
        self.image = sanitize_pet_image(stream.getvalue())
        self.env = {"PETFINDER_PET_PHOTOS_ENABLED": "1", "XANO_PETS_API_BASE_URL": "https://example.test/api:pets:v1", "PETFINDER_PHOTO_ATTESTATION_KEY": "s" * 32}

    async def test_upload_sends_signed_sanitized_content(self):
        with patch.dict(os.environ, self.env), patch("Pet_Finder.services.pet_photos._auth_json", AsyncMock(return_value={"data": {"saved": True, "pet_id": 2}})) as call:
            await upload_pet_photo("synthetic", 1, 2, self.image)
        payload = call.call_args.kwargs["payload"]
        self.assertEqual(set(payload), {"attestation", "image_base64"})
        self.assertNotIn("s" * 32, str(payload))

    async def test_photo_path_must_stay_on_service_vault(self):
        for path in ("https://evil.test/file", "//evil.test/file", "/vault/../private", "/vault/file?token=secret"):
            with patch.dict(os.environ, self.env), patch("Pet_Finder.services.pet_photos._auth_json", AsyncMock(return_value={"data": {"pet_id": 2, "path": path}})):
                with self.assertRaises(XanoServiceUnavailable):
                    await get_pet_photo("synthetic", 2)
        with patch.dict(os.environ, self.env), patch("Pet_Finder.services.pet_photos._auth_json", AsyncMock(return_value={"data": {"pet_id": 2, "path": "/vault/a/photo.jpg"}})):
            self.assertEqual(await get_pet_photo("synthetic", 2), "https://example.test/vault/a/photo.jpg")

    async def test_photo_feature_is_disabled_by_default(self):
        with patch.dict(os.environ, {**self.env, "PETFINDER_PET_PHOTOS_ENABLED": "0"}), patch("Pet_Finder.services.pet_photos.httpx.AsyncClient") as client:
            with self.assertRaises(XanoServiceUnavailable):
                await upload_pet_photo("synthetic", 1, 2, self.image)
            client.assert_not_called()

    async def test_bulk_photo_lookup_rejects_unrequested_or_duplicate_ids(self):
        cases = [[{"pet_id": 3, "path": "/vault/a.jpg"}],
                 [{"pet_id": 2, "path": "/vault/a.jpg"}, {"pet_id": 2, "path": "/vault/b.jpg"}]]
        for items in cases:
            with patch.dict(os.environ, self.env), patch("Pet_Finder.services.pet_photos._auth_json", AsyncMock(return_value={"data": {"items": items}})):
                with self.assertRaises(XanoServiceUnavailable):
                    await get_pet_photos("synthetic", [2])
        with patch.dict(os.environ, self.env), patch("Pet_Finder.services.pet_photos._auth_json", AsyncMock(return_value={"data": {"items": [{"pet_id": 2, "path": "/vault/a.jpg"}]}})):
            self.assertEqual(await get_pet_photos("synthetic", [2]), {2: "https://example.test/vault/a.jpg"})
