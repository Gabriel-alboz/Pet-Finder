"""Batch E client. Text remains plain; sender/recipient are never client inputs."""
from uuid import uuid4
from Pet_Finder.services.domain_api import request_domain
from Pet_Finder.services.xano import XanoServiceUnavailable
from Pet_Finder.services.adoptions import positive, revision, valid_id
from Pet_Finder.domain.profile_validation import DOCUMENT

ENV = "XANO_COMMUNICATION_API_BASE_URL"


async def _call(token, method, path, **kwargs):
    return await request_domain(ENV, token, method, path, **kwargs)


def _page(data, page, fields):
    if (not isinstance(data, dict) or set(data) != {"items", "curPage", "nextPage", "itemsTotal"} or
            type(data["curPage"]) is not int or data["curPage"] != page or not revision(data["itemsTotal"]) or
            not isinstance(data["items"], list) or len(data["items"]) > 20 or
            (data["nextPage"] is not None and data["nextPage"] is not False and (not positive(data["nextPage"]) or data["nextPage"] <= page))):
        raise XanoServiceUnavailable("Listagem inválida.")
    ids = set()
    for item in data["items"]:
        if not isinstance(item, dict) or set(item) != fields or not positive(item["id"]) or item["id"] in ids or not revision(item["created_at"]):
            raise XanoServiceUnavailable("Listagem inválida.")
        ids.add(item["id"])
    return data


async def conversations(token, page=1):
    if not positive(page):
        raise ValueError("Página inválida.")
    data = _page(await _call(token, "GET", "conversations", params={"page": page, "per_page": 20}), page, {"id", "pet_name", "created_at", "unread_count", "participant_name"})
    if any(not isinstance(item["pet_name"], str) or len(item["pet_name"]) > 120 or not revision(item["unread_count"]) or
           not isinstance(item["participant_name"], str) or len(item["participant_name"]) > 200 or DOCUMENT.search(item["participant_name"]) for item in data["items"]):
        raise XanoServiceUnavailable("Conversa inválida.")
    return data


async def start_conversation(token, request_id):
    if not valid_id(request_id):
        raise ValueError("Solicitação inválida.")
    data = await _call(token, "POST", "conversations", payload={"request_id": request_id})
    return _id(data)


async def start_pet_conversation(token, pet_id):
    if not positive(pet_id):
        raise ValueError("Animal inválido.")
    return _id(await _call(token, "POST", "conversations", payload={"pet_id": pet_id}))


def _id(data):
    if not isinstance(data, dict) or set(data) != {"id"} or not positive(data["id"]):
        raise XanoServiceUnavailable("Não foi possível confirmar. Atualize antes de repetir.")
    return data["id"]


async def messages(token, conversation_id, after_id=0, *, before_id=0):
    if not positive(conversation_id) or not revision(after_id) or not revision(before_id) or (after_id and before_id):
        raise ValueError("Conversa inválida.")
    data = await _call(token, "GET", f"conversations/{conversation_id}/messages", params={"after_id": after_id, "before_id": before_id})
    if not isinstance(data, dict) or set(data) != {"items"} or not isinstance(data["items"], list) or len(data["items"]) > 20:
        raise XanoServiceUnavailable("Histórico inválido.")
    last = after_id
    for item in data["items"]:
        if (not isinstance(item, dict) or set(item) != {"id", "sender_id", "content", "created_at"} or
                not positive(item["id"]) or item["id"] <= last or (before_id and item["id"] >= before_id) or not positive(item["sender_id"]) or
                not revision(item["created_at"]) or not isinstance(item["content"], str) or not 1 <= len(item["content"]) <= 2000):
            raise XanoServiceUnavailable("Histórico inválido.")
        last = item["id"]
    return data["items"]


async def send_message(token, conversation_id, content, client_id):
    if not positive(conversation_id) or not valid_id(client_id) or not isinstance(content, str) or not content.strip() or len(content) > 2000 or "\x00" in content:
        raise ValueError("Mensagem inválida.")
    return _id(await _call(token, "POST", f"conversations/{conversation_id}/messages", payload={"content": content.strip(), "client_id": client_id}))


async def mark_conversation_read(token, conversation_id, message_id):
    if not positive(conversation_id) or not positive(message_id):
        raise ValueError("Leitura inválida.")
    data = await _call(token, "POST", f"conversations/{conversation_id}/read", payload={"message_id": message_id})
    if data != {"read": True} or data["read"] is not True:
        raise XanoServiceUnavailable("Não foi possível confirmar a leitura.")


async def notifications(token, page=1):
    if not positive(page):
        raise ValueError("Página inválida.")
    data = _page(await _call(token, "GET", "notifications", params={"page": page, "per_page": 20}), page,
                 {"id", "kind", "conversation_id", "request_id", "created_at", "read"})
    for item in data["items"]:
        if type(item["read"]) is not bool:
            raise XanoServiceUnavailable("Notificação inválida.")
        if not isinstance(item["kind"], str) or item["kind"] not in {"NOVA_MENSAGEM", "NOVA_SOLICITACAO", "EM_ANALISE", "APROVADA", "RECUSADA", "SOLICITACAO_CANCELADA", "CONCLUIDA"} or (item["conversation_id"] is not None and not positive(item["conversation_id"])) or (item["request_id"] is not None and not valid_id(item["request_id"])):
            raise XanoServiceUnavailable("Notificação inválida.")
        if (item["kind"] == "NOVA_MENSAGEM" and item["conversation_id"] is None) or (item["kind"] != "NOVA_MENSAGEM" and item["request_id"] is None):
            raise XanoServiceUnavailable("Destino de notificação inválido.")
    return data


async def mark_notification_read(token, notification_id):
    if not positive(notification_id):
        raise ValueError("Notificação inválida.")
    data = await _call(token, "POST", f"notifications/{notification_id}/read")
    if data != {"read": True} or data["read"] is not True:
        raise XanoServiceUnavailable("Não foi possível confirmar a leitura.")


async def unread(token, conversation_id=None):
    if conversation_id is not None and not positive(conversation_id):
        raise ValueError("Conversa inválida.")
    data = await _call(token, "GET", f"conversations/{conversation_id}/unread" if conversation_id else "notifications/unread")
    if not isinstance(data, dict) or set(data) != {"count"} or not revision(data["count"]):
        raise XanoServiceUnavailable("Contagem inválida.")
    return data["count"]
