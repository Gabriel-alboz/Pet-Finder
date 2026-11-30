"""Only explicit public fields, never a projection of private user/profile."""
import os
from Pet_Finder.services.domain_api import request_domain
from Pet_Finder.services.adoptions import positive, revision
from Pet_Finder.services.xano import XanoServiceUnavailable
from Pet_Finder.domain.profile_validation import phone_valid, UFS
from Pet_Finder.domain.profile_validation import DOCUMENT
import re

FIELDS = {"id", "name", "description", "city", "uf", "public_phone", "public_email", "available_pets"}
PUBLIC_FIELDS = {"name", "description", "city", "uf", "public_phone", "public_email"}


def public_fields(values, published):
    if not isinstance(values, dict) or set(values) != PUBLIC_FIELDS or type(published) is not bool:
        raise ValueError("Campos públicos inválidos.")
    limits = {"name": 200, "description": 2000, "city": 120, "uf": 2, "public_phone": 11, "public_email": 254}
    if any(not isinstance(values[k], str) or len(values[k].strip()) > limit for k, limit in limits.items()):
        raise ValueError("Confira os limites dos campos públicos.")
    result = {k: value.strip() for k, value in values.items()}
    result["uf"], result["public_email"] = result["uf"].upper(), result["public_email"].lower()
    if (result["uf"] not in UFS or not phone_valid(result["public_phone"]) or
            (result["public_email"] and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", result["public_email"])) or
            any(DOCUMENT.search(result[k]) for k in ("name", "description", "city"))):
        raise ValueError("Confira os formatos e não inclua documentos em textos públicos.")
    if published and not all(result[k] for k in ("name", "description", "city", "uf")):
        raise ValueError("Preencha a apresentação antes de publicar.")
    return result


async def get_public_settings(token):
    data = await request_domain("XANO_ORGANIZATIONS_API_BASE_URL", token, "GET", "ngo/public-profile")
    return public_settings_data(data)


def public_settings_data(data):
    if not isinstance(data, dict) or set(data) != {"revision", "published", "fields"} or type(data["revision"]) is not int or data["revision"] < -1:
        raise XanoServiceUnavailable("Perfil público inválido.")
    try:
        fields = public_fields(data["fields"], data["published"])
    except ValueError:
        raise XanoServiceUnavailable("Perfil público inválido.") from None
    return {**data, "fields": fields}


async def save_public_settings(token, fields, published, expected_revision):
    payload = public_fields(fields, published)
    if type(expected_revision) is not int or expected_revision < -1:
        raise ValueError("Recarregue o perfil público.")
    result = await request_domain("XANO_ORGANIZATIONS_API_BASE_URL", token, "PUT", "ngo/public-profile",
                                  payload={**payload, "published": published, "expected_revision": expected_revision})
    if (not isinstance(result, dict) or set(result) != {"saved", "revision"} or result["saved"] is not True or
            type(result["revision"]) is not int or result["revision"] != expected_revision + 1):
        raise XanoServiceUnavailable("Não foi possível confirmar. Recarregue antes de repetir.")


def organization(value):
    if (not isinstance(value, dict) or set(value) != FIELDS or not positive(value["id"]) or not revision(value["available_pets"]) or
            any(not isinstance(value[k], str) or len(value[k]) > limit for k, limit in {"name": 200, "description": 2000, "city": 120, "uf": 2, "public_email": 254}.items()) or
            value["uf"] not in UFS - {""} or not phone_valid(value["public_phone"])):
        raise XanoServiceUnavailable("Organização inválida.")
    try:
        fields = {key: value[key] for key in PUBLIC_FIELDS}
        if public_fields(fields, True) != fields:
            raise ValueError()
    except ValueError:
        raise XanoServiceUnavailable("Organização inválida.") from None
    return value


async def organizations(token, cursor=0, filters=None):
    filters = {} if filters is None else filters
    if not revision(cursor) or not isinstance(filters, dict) or set(filters) - {"name", "city", "uf", "available_only"} or any(not isinstance(v, str) or len(v) > 200 for k, v in filters.items() if k != "available_only") or type(filters.get("available_only", False)) is not bool:
        raise ValueError("Filtros inválidos.")
    params = {"cursor": cursor, **filters}
    if "available_only" in params:
        params["available_only"] = "true" if params["available_only"] else "false"
    data = await request_domain("XANO_ORGANIZATIONS_API_BASE_URL", token, "GET", "organizations", params=params)
    return organization_page(data, cursor, available_only=filters.get("available_only", False))


def organization_page(data, cursor=0, *, available_only=False):
    if not revision(cursor) or type(available_only) is not bool:
        raise ValueError("Cursor inválido.")
    if (not isinstance(data, dict) or set(data) != {"items", "has_more", "next_cursor"} or not isinstance(data["items"], list) or len(data["items"]) > 20 or
            type(data["has_more"]) is not bool or
            (data["has_more"] and (not positive(data["next_cursor"]) or (cursor > 0 and data["next_cursor"] >= cursor))) or
            (not data["has_more"] and data["next_cursor"] is not None)):
        raise XanoServiceUnavailable("Listagem de organizações inválida.")
    items = [organization(item) for item in data["items"]]
    ids = [item["id"] for item in items]
    if (len(set(ids)) != len(items) or ids != sorted(ids, reverse=True) or
            any(cursor > 0 and key >= cursor for key in ids) or
            any(key < data["next_cursor"] for key in ids if data["has_more"]) or
            any(item["available_pets"] == 0 for item in items if available_only)):
        raise XanoServiceUnavailable("Listagem de organizações inválida.")
    return {**data, "items": items}


async def get_organization(token, ngo_id):
    if not positive(ngo_id):
        raise ValueError("Organização inválida.")
    data = organization(await request_domain("XANO_ORGANIZATIONS_API_BASE_URL", token, "GET", f"organizations/{ngo_id}"))
    if data["id"] != ngo_id:
        raise XanoServiceUnavailable("Organização inválida.")
    return data


async def organization_pets(token, ngo_id, page=1):
    from Pet_Finder.services.pets import pet_page
    if not positive(ngo_id) or not positive(page):
        raise ValueError("Organização ou página inválida.")
    data = await request_domain("XANO_ORGANIZATIONS_API_BASE_URL", token, "GET", f"organizations/{ngo_id}/pets",
                                params={"page": page, "per_page": 20})
    result = pet_page(data, page)
    if any(item["owner_id"] != ngo_id for item in result["items"]):
        raise XanoServiceUnavailable("Organização do pet inválida.")
    return result


# Conventional mutable profile contract used only by the local candidate API.
def public_settings_data(data):
    legacy_revision = None
    if isinstance(data, dict) and set(data) == {"revision", "published", "fields"} and type(data["revision"]) is int and data["revision"] >= -1:
        legacy = data
        legacy_revision = legacy["revision"]
        data = {"published": legacy["published"], "fields": legacy["fields"], "updated_at": None}
    if (not isinstance(data, dict) or set(data) != {"published", "fields", "updated_at"} or
            type(data["published"]) is not bool or
            (data["updated_at"] is not None and (type(data["updated_at"]) is not int or data["updated_at"] < 0))):
        raise XanoServiceUnavailable("Perfil publico invalido.")
    try:
        fields = public_fields(data["fields"], data["published"])
    except ValueError:
        raise XanoServiceUnavailable("Perfil publico invalido.") from None
    return {**data, "fields": fields, **({"revision": legacy_revision} if legacy_revision is not None else {})}


async def save_public_settings(token, fields, published, expected_revision=None):
    payload = public_fields(fields, published)
    if os.getenv("PETFINDER_INSTITUTIONAL_PROFILE_ENABLED", "0") != "1":
        if type(expected_revision) is not int or expected_revision < -1:
            raise ValueError("Recarregue o perfil publico.")
        result = await request_domain("XANO_ORGANIZATIONS_API_BASE_URL", token, "PUT", "ngo/public-profile",
                                     payload={**payload, "published": published, "expected_revision": expected_revision})
        if (not isinstance(result, dict) or set(result) != {"saved", "revision"} or result["saved"] is not True or
                type(result["revision"]) is not int or result["revision"] != expected_revision + 1):
            raise XanoServiceUnavailable("Nao foi possivel confirmar a revisao.")
        return
    result = await request_domain("XANO_ORGANIZATIONS_API_BASE_URL", token, "PUT", "ngo/public-profile",
                                  payload={**payload, "published": published})
    if (not isinstance(result, dict) or set(result) != {"saved", "id"} or result["saved"] is not True or
            not positive(result["id"])):
        raise XanoServiceUnavailable("Nao foi possivel confirmar. Consulte o perfil antes de repetir.")
