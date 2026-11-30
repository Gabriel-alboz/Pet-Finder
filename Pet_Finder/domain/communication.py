"""Participant authorization and notification routing, independent of storage."""

REQUEST_STATES = {"PENDENTE", "EM_ANALISE", "APROVADA", "CONCLUIDA"}


class CommunicationError(ValueError):
    pass


def next_message_sequence(last):
    if type(last) is not int or not 0 <= last < 1000:
        raise CommunicationError("Conversa atingiu o limite de mensagens.")
    return last + 1


def authorize_conversation(*, actor_id, adopter_id, ngo_id, request_status):
    if (not all(type(v) is int and v > 0 for v in (actor_id, adopter_id, ngo_id)) or
            adopter_id == ngo_id or actor_id not in (adopter_id, ngo_id) or request_status not in REQUEST_STATES):
        raise CommunicationError("Conversa indisponível.")
    return True


def message_payload(*, actor_id, participants, content):
    if (type(actor_id) is not int or actor_id <= 0 or not isinstance(participants, (tuple, list))
            or len(participants) != 2 or not all(type(v) is int and v > 0 for v in participants)
            or participants[0] == participants[1] or actor_id not in participants):
        raise CommunicationError("Conversa indisponível.")
    if not isinstance(content, str) or not content.strip() or len(content) > 2000 or "\x00" in content:
        raise CommunicationError("A mensagem deve conter de 1 a 2.000 caracteres.")
    # Render as text in Reflex; do not interpret HTML or Markdown.
    return {"sender_id": actor_id, "content": content.strip()}


def notification_recipient(*, event, actor_id, adopter_id, ngo_id):
    if not all(type(v) is int and v > 0 for v in (actor_id, adopter_id, ngo_id)) or adopter_id == ngo_id:
        raise CommunicationError("Evento inválido.")
    if event in {"NOVA_SOLICITACAO", "SOLICITACAO_CANCELADA"} and actor_id == adopter_id:
        return ngo_id
    if event in {"EM_ANALISE", "APROVADA", "RECUSADA", "CONCLUIDA"} and actor_id == ngo_id:
        return adopter_id
    if event == "NOVA_MENSAGEM" and actor_id in (adopter_id, ngo_id):
        return ngo_id if actor_id == adopter_id else adopter_id
    raise CommunicationError("Evento inválido.")
