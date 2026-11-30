"""Client for conventional adoption requests and legacy compatibility."""
import os

from uuid import UUID

from Pet_Finder.services.domain_api import request_domain
from Pet_Finder.services.xano import XanoServiceUnavailable

STATES = {"PENDENTE", "EM_ANALISE", "APROVADA", "RECUSADA", "CANCELADA", "CONCLUIDA"}
FIELDS = {"id", "pet_id", "pet_name", "status", "message", "revision", "created_at", "updated_at"}


def valid_id(value):
    try:
        return isinstance(value, str) and str(UUID(value)) == value
    except ValueError:
        return False


def positive(value):
    return type(value) is int and value > 0


def revision(value):
    return type(value) is int and value >= 0


async def list_requests(token, page=1):
    if not positive(page):
        raise ValueError("Página inválida.")
    data = await request_domain("XANO_ADOPTIONS_API_BASE_URL", token, "GET", "requests", params={"page": page, "per_page": 20})
    if (not isinstance(data, dict) or set(data) != {"items", "curPage", "nextPage", "itemsTotal"} or
            type(data["curPage"]) is not int or data["curPage"] != page or not revision(data["itemsTotal"]) or
            not isinstance(data["items"], list) or len(data["items"]) > 20 or
            (data["nextPage"] is not None and data["nextPage"] is not False and
             (not positive(data["nextPage"]) or data["nextPage"] <= page))):
        raise XanoServiceUnavailable("Listagem de solicitações inválida.")
    seen = set()
    for item in data["items"]:
        if (not isinstance(item, dict) or set(item) != FIELDS or not valid_id(item["id"]) or item["id"] in seen or
                not positive(item["pet_id"]) or not revision(item["revision"]) or not isinstance(item["status"], str) or item["status"] not in STATES or
                not isinstance(item["pet_name"], str) or not 1 <= len(item["pet_name"]) <= 120 or
                not isinstance(item["message"], str) or not 1 <= len(item["message"]) <= 1000 or
                not all(revision(item[k]) for k in ("created_at", "updated_at"))):
            raise XanoServiceUnavailable("Solicitação inválida.")
        seen.add(item["id"])
    return data


async def create_request(token, pet_id, expected_revision, message):
    if (not positive(pet_id) or not isinstance(message, str) or
            not message.strip() or len(message) > 1000 or "\x00" in message):
        raise ValueError("Confira a solicitação.")
    if os.getenv("PETFINDER_CONVENTIONAL_DATA_MODEL", "0") == "1":
        result = await request_domain("XANO_ADOPTIONS_API_BASE_URL", token, "POST", f"pets/{pet_id}/requests",
                                      payload={"message": message.strip()})
        if not isinstance(result, dict) or set(result) != {"id", "pet_id", "revision"} or not valid_id(result["id"]):
            raise XanoServiceUnavailable("Não foi possível confirmar a solicitação.")
        return result
    if not revision(expected_revision):
        raise ValueError("Revisão inválida.")
    result = await request_domain("XANO_ADOPTIONS_API_BASE_URL", token, "POST", f"pets/{pet_id}/requests",
                                  payload={"expected_revision": expected_revision, "message": message.strip()})
    return _accepted(result, pet_id, expected_revision)


def _accepted(result, pet_id, expected_revision, request_id=None):
    if (not isinstance(result, dict) or set(result) != {"id", "pet_id", "revision"} or
            not valid_id(result["id"]) or result["pet_id"] != pet_id or type(result["pet_id"]) is not int or
            result["revision"] != expected_revision + 1 or type(result["revision"]) is not int or
            (request_id is not None and result["id"] != request_id)):
        raise XanoServiceUnavailable("Não foi possível confirmar. Recarregue antes de repetir.")
    return result


async def transition_request(token, request_id, pet_id, expected_revision, target):
    if target == "CONCLUIDA":
        raise ValueError("Conclusão de adoção indisponível até validação de integridade.")
    if not valid_id(request_id) or not positive(pet_id) or target not in STATES - {"PENDENTE"}:
        raise ValueError("Transição inválida.")
    if os.getenv("PETFINDER_CONVENTIONAL_DATA_MODEL", "0") == "1":
        result = await request_domain("XANO_ADOPTIONS_API_BASE_URL", token, "PATCH", f"requests/{request_id}",
                                      payload={"pet_id": pet_id, "target": target})
        if (not isinstance(result, dict) or set(result) != {"id", "pet_id", "revision"}
                or result["id"] != request_id or result["pet_id"] != pet_id):
            raise XanoServiceUnavailable("Não foi possível confirmar a transição.")
        return result
    if not revision(expected_revision):
        raise ValueError("Transição inválida.")
    result = await request_domain("XANO_ADOPTIONS_API_BASE_URL", token, "PATCH", f"requests/{request_id}",
                                  payload={"pet_id": pet_id, "expected_revision": expected_revision, "target": target})
    return _accepted(result, pet_id, expected_revision, request_id)


async def request_history(token, request_id, pet_id):
    if not valid_id(request_id) or not positive(pet_id):
        raise ValueError("Solicitação inválida.")
    data = await request_domain("XANO_ADOPTIONS_API_BASE_URL", token, "GET", f"requests/{request_id}/history", params={"pet_id": pet_id})
    if not isinstance(data, dict) or set(data) != {"items"} or not isinstance(data["items"], list) or not 1 <= len(data["items"]) <= 6:
        raise XanoServiceUnavailable("Histórico inválido.")
    for item in data["items"]:
        if (not isinstance(item, dict) or set(item) != {"status", "changed_at", "actor_type"} or not isinstance(item["status"], str) or item["status"] not in STATES or
                not revision(item["changed_at"]) or not isinstance(item["actor_type"], str) or item["actor_type"] not in {"ADOTANTE", "ONG"}):
            raise XanoServiceUnavailable("Histórico inválido.")
    return data["items"]
