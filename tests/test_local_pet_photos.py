import base64
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys
import sqlite3
from contextlib import closing
from unittest.mock import patch, AsyncMock
from PIL import Image

from Pet_Finder.services import local_pet_photos, pet_photos
from Pet_Finder.services.images import sanitize_pet_image
from Pet_Finder.services.xano import AuthenticatedUser, XanoServiceUnavailable
from test_pet_service import item


class LocalPhotoTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=".")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "photos"
        stream = BytesIO()
        with Image.new("RGB", (4, 4), "red") as image:
            image.save(stream, format="PNG")
        self.image = sanitize_pet_image(stream.getvalue())

    def test_persistence_replacement_and_owner_binding(self):
        with patch.object(local_pet_photos, "ROOT", self.root):
            local_pet_photos.store_photo(10, 1, self.image)
            original = local_pet_photos.load_photo(1, 10)
            self.assertEqual(base64.b64decode(original.split(",", 1)[1]), self.image.content)
            probe = "import sys; from pathlib import Path; from Pet_Finder.services import local_pet_photos as p; p.ROOT=Path(sys.argv[1]); print(p.load_photo(1,10) is not None)"
            result = subprocess.run([sys.executable, "-c", probe, str(self.root)], capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout.strip(), "True")
            self.assertIsNone(local_pet_photos.load_photo(1, 11))
            local_pet_photos.store_photo(10, 1, self.image)
            self.assertEqual(local_pet_photos.load_photo(1, 10), original)
            self.assertEqual(len(list(self.root.glob("*.jpg"))), 2)

    async def test_unowned_pet_cannot_be_uploaded(self):
        env = {"PETFINDER_PET_PHOTOS_ENABLED": "1", "PETFINDER_PET_PHOTOS_STORAGE": "local", "XANO_PETS_API_BASE_URL": "https://example.test"}
        with patch.dict("os.environ", env), patch.object(local_pet_photos, "ROOT", self.root), patch.object(pet_photos, "get_current_user", AsyncMock(return_value=AuthenticatedUser(10, "Synthetic", "ONG"))), patch.object(pet_photos, "get_pet", AsyncMock(return_value={**item(), "owner_id": 20})):
            with self.assertRaises(XanoServiceUnavailable):
                await pet_photos.upload_pet_photo("synthetic", 10, 1, self.image)
        self.assertFalse(self.root.exists())

    def test_tampered_reference_is_not_used_to_read_other_files(self):
        with patch.object(local_pet_photos, "ROOT", self.root):
            local_pet_photos.store_photo(10, 1, self.image)
            with closing(sqlite3.connect(str(self.root / "photos.sqlite3"))) as database:
                with database:
                    database.execute("UPDATE photos SET filename=? WHERE pet_id=?", ("../secret.txt", 1))
            with self.assertRaises(ValueError):
                local_pet_photos.load_photo(1, 10)

    async def test_unavailable_third_party_photo_not_returned(self):
        env = {"PETFINDER_PET_PHOTOS_ENABLED": "1", "PETFINDER_PET_PHOTOS_STORAGE": "local", "XANO_PETS_API_BASE_URL": "https://example.test"}
        with patch.dict("os.environ", env), patch.object(local_pet_photos, "ROOT", self.root), patch.object(pet_photos, "get_current_user", AsyncMock(return_value=AuthenticatedUser(10, "Synthetic", "ONG"))), patch.object(pet_photos, "get_pet", AsyncMock(return_value={**item(), "status": "PAUSADO", "owner_id": 20})):
            with self.assertRaises(XanoServiceUnavailable):
                await pet_photos.get_pet_photo("synthetic", 1)
        self.assertFalse(self.root.exists())
