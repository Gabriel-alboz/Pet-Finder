"""Single-server presentation storage. Never use as shared production storage."""
import base64
from contextlib import closing
import hashlib
import os
from pathlib import Path
import re
import sqlite3
from uuid import uuid4

from Pet_Finder.services.images import MAX_BYTES, SanitizedImage

ROOT = Path(__file__).resolve().parents[2] / ".local-pet-photos"
NAME = re.compile(r"^[0-9a-f]{32}\.jpg$")


def _root():
    if ROOT.is_symlink():
        raise ValueError("Diretório de fotos inválido.")
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not ROOT.is_dir() or ROOT.is_symlink():
        raise ValueError("Diretório de fotos inválido.")
    return ROOT


def _db(root):
    path = root / "photos.sqlite3"
    if path.is_symlink():
        raise ValueError("Referência de fotos inválida.")
    db = sqlite3.connect(str(path), timeout=10)
    db.execute("CREATE TABLE IF NOT EXISTS photos (pet_id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL, filename TEXT NOT NULL, sha256 TEXT NOT NULL)")
    return db


def store_photo(owner_id, pet_id, image):
    if (type(owner_id) is not int or owner_id <= 0 or type(pet_id) is not int or pet_id <= 0
            or not isinstance(image, SanitizedImage) or not isinstance(image.content, bytes)
            or not 0 < len(image.content) <= MAX_BYTES or image.media_type != "image/jpeg"):
        raise ValueError("Foto inválida.")
    root = _root()
    filename = uuid4().hex + ".jpg"
    path = root / filename
    with path.open("xb") as file:
        file.write(image.content)
        file.flush()
        os.fsync(file.fileno())
    digest = hashlib.sha256(image.content).hexdigest()
    with closing(_db(root)) as db:
        with db:
            db.execute("INSERT INTO photos (pet_id, owner_id, filename, sha256) VALUES (?, ?, ?, ?) ON CONFLICT(pet_id) DO UPDATE SET owner_id=excluded.owner_id, filename=excluded.filename, sha256=excluded.sha256", (pet_id, owner_id, filename, digest))


def load_photo(pet_id, owner_id):
    if type(pet_id) is not int or pet_id <= 0 or type(owner_id) is not int or owner_id <= 0:
        raise ValueError("Animal inválido.")
    root = _root()
    with closing(_db(root)) as db:
        row = db.execute("SELECT filename, sha256 FROM photos WHERE pet_id=? AND owner_id=?", (pet_id, owner_id)).fetchone()
    if row is None:
        return None
    filename, expected = row
    if not isinstance(filename, str) or not NAME.fullmatch(filename):
        raise ValueError("Referência de foto inválida.")
    path = root / filename
    if path.is_symlink() or not path.is_file():
        raise ValueError("Foto indisponível.")
    with path.open("rb") as file:
        data = file.read(MAX_BYTES + 1)
    if not 0 < len(data) <= MAX_BYTES or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Foto indisponível.")
    return "data:image/jpeg;base64," + base64.b64encode(data).decode("ascii")
