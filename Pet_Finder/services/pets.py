"""Strict client for the review-only revision contract; no default live base URL."""
import os
from urllib.parse import urlsplit

import httpx

from Pet_Finder.domain.pets import EDITABLE, PetInputError, validate_pet, validate_pet_details
from Pet_Finder.services.xano import _auth_json, XanoServiceUnavailable, XanoSessionExpired

FILTERS = {"name", "species", "breed", "sex", "size", "age_range", "city", "uf",
           "energy_level", "compatible_children", "compatible_animals"}


class _PetList(list):
    def __init__(self, items, metadata):
        super().__init__(items)
        self.metadata = metadata


def _positive(value):
    return type(value) is int and value > 0


def _revision(value):
    return type(value) is int and value >= 0


def _pet(value):
    legacy = EDITABLE | {"id", "owner_id", "revision"}
    conventional = EDITABLE | {"id", "owner_id", "created_at", "updated_at"}
    if not isinstance(value, dict) or set(value) not in (legacy, conventional):
        raise XanoServiceUnavailable("Resposta de pet inválida.")
    if not _positive(value["id"]) or not _positive(value["owner_id"]) or ("revision" in value and not _revision(value["revision"])):
        raise XanoServiceUnavailable("Resposta de pet inválida.")
    fields = {key: value[key] for key in EDITABLE}
    # ADOTADO is server controlled and never an editable input.
    adopted = fields["status"] == "ADOTADO"
    if adopted:
        fields["status"] = "PAUSADO"
    try:
        validate_pet(fields)
    except (PetInputError, TypeError, ValueError):
        raise XanoServiceUnavailable("Resposta de pet inválida.") from None
    return dict(value)


async def _request(token, method, path, *, params=None, payload=None):
    base = os.getenv("XANO_PETS_API_BASE_URL", "").strip()
    parsed = urlsplit(base)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or
            parsed.password or parsed.query or parsed.fragment):
        raise XanoServiceUnavailable("O catálogo ainda não está disponível.")
    if not isinstance(token, str) or not token or token.strip() != token or "\r" in token or "\n" in token:
        raise XanoSessionExpired("Sua sessão expirou. Entre novamente.")
    async with httpx.AsyncClient(base_url=base.rstrip("/") + "/", timeout=10,
                                follow_redirects=False, params=params) as client:
        body = await _auth_json(client, method, path, token=token, payload=payload)
    pagination_keys = {"curPage", "nextPage", "itemsTotal", "itemsReceived", "prevPage", "offset", "perPage", "pageTotal"}
    is_list_read = method == "GET" and path in {"pets", "ngo/pets"}
    if "data" not in body or (set(body) - {"data"} and
            (not is_list_read or not isinstance(body["data"], list) or set(body) - {"data"} - pagination_keys)):
        raise XanoServiceUnavailable("Resposta do catálogo inválida.")
    if is_list_read and isinstance(body["data"], list) and len(body) > 1:
        return _PetList(body["data"], {key: value for key, value in body.items() if key != "data"})
    return body["data"]


async def list_pets(token, *, page=1, filters=None, owned=False):
    if not _positive(page) or type(owned) is not bool:
        raise ValueError("Paginação inválida.")
    filters = {} if filters is None else filters
    if not isinstance(filters, dict) or set(filters) - FILTERS:
        raise ValueError("Filtros inválidos.")
    params = {"page": page, "per_page": 20}
    for key, value in filters.items():
        if key in {"compatible_children", "compatible_animals"}:
            if type(value) is not bool:
                raise ValueError("Filtro inválido.")
            params[key] = "true" if value else "false"
        elif not isinstance(value, str) or len(value) > 120:
            raise ValueError("Filtro inválido.")
        elif value.strip():
            params[key] = value.strip()
    data = await _request(token, "GET", "ngo/pets" if owned else "pets", params=params)
    return pet_page(data, page, owned=owned)


def pet_page(data, page, *, owned=False):
    required = {"items", "curPage", "nextPage", "itemsTotal"}
    metadata = {"itemsReceived", "prevPage", "offset", "perPage", "pageTotal"}
    def invalid(reason):
        # Only fixed strings and known field names: never emit data or unknown keys.
        raise XanoServiceUnavailable("Paginação do catálogo inválida. Diagnóstico: " + reason + ".")

    array_response = isinstance(data, list)
    if array_response:
        data = {"items": data, **(data.metadata if isinstance(data, _PetList) else {})}
    if not isinstance(data, dict):
        kinds = {list: "lista", type(None): "null", str: "texto", int: "inteiro", float: "decimal", bool: "booleano"}
        invalid("data tipo " + kinds.get(type(data), "outro"))
    if "items" not in data:
        invalid("items ausente")
    # An array response does not promise totals or navigation metadata. Keep
    # missing values unknown, rather than inferring them from the page length.
    partial = array_response and not required <= set(data)
    next_unknown = array_response and "nextPage" not in data
    if not array_response:
        for key in sorted(required):
            if key not in data:
                invalid(key + " ausente")
    if partial:
        data = {"curPage": page, "nextPage": None, "itemsTotal": None, **data}
    if set(data) - required - metadata:
        invalid("data contém chaves adicionais")
    if type(data["curPage"]) is not int:
        invalid("curPage tipo " + type(data["curPage"]).__name__)
    if data["curPage"] != page:
        invalid("curPage difere da página solicitada")
    if data["itemsTotal"] is not None and type(data["itemsTotal"]) is not int:
        invalid("itemsTotal tipo " + type(data["itemsTotal"]).__name__)
    if data["itemsTotal"] is None and not partial:
        invalid("itemsTotal tipo NoneType")
    if data["itemsTotal"] is not None and data["itemsTotal"] < 0:
        invalid("itemsTotal negativo")
    if not isinstance(data["items"], list):
        invalid("items tipo " + type(data["items"]).__name__)
    if len(data["items"]) > 20:
        invalid("items excede o limite")
    if data["nextPage"] is not None and data["nextPage"] is not False:
        if not _positive(data["nextPage"]):
            invalid("nextPage tipo ou valor inválido (" + type(data["nextPage"]).__name__ + ")")
        if data["nextPage"] <= page:
            invalid("nextPage não avança")
    items = [_pet(item) for item in data["items"]]
    if len({item["id"] for item in items}) != len(items) or any(
            item["status"] != "DISPONIVEL" for item in items if not owned):
        raise XanoServiceUnavailable("Resposta do catálogo inválida.")
    result = {key: items if key == "items" else data[key] for key in required}
    if next_unknown:
        result["paginationUnknown"] = True
    return result


async def get_pet(token, pet_id):
    if not _positive(pet_id):
        raise ValueError("Pet inválido.")
    pet = _pet(await _request(token, "GET", f"pets/{pet_id}"))
    if pet["id"] != pet_id:
        raise XanoServiceUnavailable("Resposta de pet inválida.")
    return pet


async def save_pet(token, fields, *, pet_id=None, expected_revision=None):
    """Save legacy revision contract or conventional common-details contract."""
    if os.getenv("PETFINDER_CONVENTIONAL_DATA_MODEL", "0") != "1":
        payload = validate_pet(fields)
        if pet_id is not None:
            if not _positive(pet_id) or not _revision(expected_revision):
                raise ValueError("Recarregue o pet antes de editar.")
            payload["expected_revision"] = expected_revision
        elif expected_revision is not None:
            raise ValueError("Revisão inválida.")
        data = await _request(token, "PATCH" if pet_id is not None else "POST",
                              f"ngo/pets/{pet_id}" if pet_id is not None else "ngo/pets", payload=payload)
        if (not isinstance(data, dict) or set(data) != {"id", "revision"}
                or not _positive(data["id"])
                or not _revision(data["revision"])
                or (pet_id is None and data["revision"] != 0)
                or (pet_id is not None and (data["id"] != pet_id or data["revision"] != expected_revision + 1))):
            raise XanoServiceUnavailable("Não foi possível confirmar a atualização. Recarregue antes de repetir.")
        return data

    if expected_revision is not None:
        raise ValueError("Edição comum não utiliza revisão.")
    payload = validate_pet_details({key: value for key, value in fields.items() if key != "status"})
    if pet_id is not None and not _positive(pet_id):
        raise ValueError("Pet inválido.")
    data = await _request(token, "PATCH" if pet_id is not None else "POST",
                          f"ngo/pets/{pet_id}/details" if pet_id is not None else "ngo/pets", payload=payload)
    if (not isinstance(data, dict) or set(data) != {"id"} or not _positive(data["id"])
            or (pet_id is not None and data["id"] != pet_id)):
        raise XanoServiceUnavailable("Não foi possível confirmar. Consulte a listagem antes de repetir.")
    return data


async def set_pet_availability(token, pet_id, status):
    if not _positive(pet_id):
        raise ValueError("Pet inválido.")
    if status not in {"DISPONIVEL", "PAUSADO", "ARQUIVADO"}:
        raise ValueError("Estado crítico inválido.")
    data = await _request(token, "PATCH", f"ngo/pets/{pet_id}/availability", payload={"status": status})
    if (not isinstance(data, dict) or set(data) != {"id", "status"}
            or data["id"] != pet_id or data["status"] != status):
        raise XanoServiceUnavailable("Não foi possível confirmar o estado crítico.")
    return data
