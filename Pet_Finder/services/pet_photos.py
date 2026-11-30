"""Opt-in client for the unpublished photo contract."""
import os
import re
import asyncio
import sqlite3
from urllib.parse import urlsplit

import httpx
from Pet_Finder.services.images import SanitizedImage
from Pet_Finder.services.photo_attestation import photo_payload
from Pet_Finder.services.xano import XanoServiceUnavailable, XanoSessionExpired, _auth_json
from Pet_Finder.services.xano import get_current_user
from Pet_Finder.services.pets import get_pet, _pet
from Pet_Finder.services import local_pet_photos


def _configuration(token):
    if os.getenv("PETFINDER_PET_PHOTOS_ENABLED", "0") != "1":
        raise XanoServiceUnavailable("Fotos ainda não estão disponíveis.")
    base = os.getenv("XANO_PETS_API_BASE_URL", "").strip()
    url = urlsplit(base)
    if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise XanoServiceUnavailable("Fotos ainda não estão disponíveis.")
    if not isinstance(token, str) or not token or token != token.strip() or "\r" in token or "\n" in token:
        raise XanoSessionExpired("Sua sessão expirou. Entre novamente.")
    return base, url


async def upload_pet_photo(token, owner_id, pet_id, image: SanitizedImage):
    base, _ = _configuration(token)
    if os.getenv("PETFINDER_PET_PHOTOS_STORAGE", "") == "local":
        actor = await get_current_user(token)
        pet = await get_pet(token, pet_id)
        if actor.account_type != "ONG" or actor.user_id != owner_id or pet["owner_id"] != actor.user_id:
            raise XanoServiceUnavailable("Não foi possível confirmar o proprietário do animal.")
        try:
            await asyncio.to_thread(local_pet_photos.store_photo, actor.user_id, pet_id, image)
        except (OSError, ValueError, sqlite3.Error):
            raise XanoServiceUnavailable("Não foi possível salvar a foto localmente.") from None
        return
    secret = os.getenv("PETFINDER_PHOTO_ATTESTATION_KEY", "").encode("utf-8")
    encoded, attestation = photo_payload(image, owner_id=owner_id, pet_id=pet_id, secret=secret)
    async with httpx.AsyncClient(base_url=base.rstrip("/") + "/", timeout=30, follow_redirects=False) as client:
        body = await _auth_json(client, "POST", f"ngo/pets/{pet_id}/photo", token=token,
                                payload={"image_base64": encoded, "attestation": attestation})
    if body != {"data": {"saved": True, "pet_id": pet_id}} or body["data"]["saved"] is not True:
        raise XanoServiceUnavailable("Não foi possível confirmar a foto. Consulte o animal antes de repetir.")


def _photo_url(path, url):
    if path is None:
        return None
    if not isinstance(path, str) or not re.fullmatch(r"/vault/[A-Za-z0-9_./-]+", path) or ".." in path:
        raise XanoServiceUnavailable("Resposta de foto inválida.")
    return f"https://{url.netloc}{path}"


async def get_pet_photo(token, pet_id):
    base, url = _configuration(token)
    if type(pet_id) is not int or pet_id <= 0:
        raise ValueError("Animal inválido.")
    if os.getenv("PETFINDER_PET_PHOTOS_STORAGE", "") == "local":
        actor = await get_current_user(token)
        pet = await get_pet(token, pet_id)
        if pet["status"] != "DISPONIVEL" and pet["owner_id"] != actor.user_id:
            raise XanoServiceUnavailable("Foto indisponível.")
        try:
            return await asyncio.to_thread(local_pet_photos.load_photo, pet_id, pet["owner_id"])
        except (OSError, ValueError, sqlite3.Error):
            raise XanoServiceUnavailable("Não foi possível consultar a foto.") from None
    async with httpx.AsyncClient(base_url=base.rstrip("/") + "/", timeout=15, follow_redirects=False) as client:
        body = await _auth_json(client, "GET", f"pets/{pet_id}/photo", token=token)
    if (not isinstance(body, dict) or set(body) != {"data"} or not isinstance(body["data"], dict)
            or set(body["data"]) != {"pet_id", "path"} or type(body["data"]["pet_id"]) is not int
            or body["data"]["pet_id"] != pet_id):
        raise XanoServiceUnavailable("Resposta de foto inválida.")
    return _photo_url(body["data"]["path"], url)


async def get_pet_photos(token, pet_ids, *, visible_pets=None):
    base, url = _configuration(token)
    if (not isinstance(pet_ids, list) or len(pet_ids) > 20 or
            any(type(pet_id) is not int or pet_id <= 0 for pet_id in pet_ids) or len(set(pet_ids)) != len(pet_ids)):
        raise ValueError("Animais inválidos.")
    if not pet_ids:
        return {}
    if os.getenv("PETFINDER_PET_PHOTOS_STORAGE", "") == "local":
        actor = await get_current_user(token)
        if not isinstance(visible_pets, list) or len(visible_pets) != len(pet_ids):
            raise XanoServiceUnavailable("Não foi possível verificar os animais.")
        pets = [_pet(value) for value in visible_pets]
        if ([pet["id"] for pet in pets] != pet_ids or any(pet["status"] != "DISPONIVEL" and pet["owner_id"] != actor.user_id for pet in pets)):
            raise XanoServiceUnavailable("Não foi possível verificar os animais.")
        try:
            result = {}
            for pet in pets:
                photo = await asyncio.to_thread(local_pet_photos.load_photo, pet["id"], pet["owner_id"])
                if photo is not None:
                    result[pet["id"]] = photo
            return result
        except (OSError, ValueError, sqlite3.Error):
            raise XanoServiceUnavailable("Não foi possível consultar as fotos.") from None
    async with httpx.AsyncClient(base_url=base.rstrip("/") + "/", timeout=15, follow_redirects=False) as client:
        body = await _auth_json(client, "POST", "photos/lookup", token=token, payload={"pet_ids": pet_ids})
    if (not isinstance(body, dict) or set(body) != {"data"} or not isinstance(body["data"], dict)
            or set(body["data"]) != {"items"} or not isinstance(body["data"]["items"], list)
            or len(body["data"]["items"]) > len(pet_ids)):
        raise XanoServiceUnavailable("Resposta de fotos inválida.")
    photos = {}
    for item in body["data"]["items"]:
        if (not isinstance(item, dict) or set(item) != {"pet_id", "path"} or type(item["pet_id"]) is not int
                or item["pet_id"] not in pet_ids or item["pet_id"] in photos):
            raise XanoServiceUnavailable("Resposta de fotos inválida.")
        photos[item["pet_id"]] = _photo_url(item["path"], url)
    return photos
