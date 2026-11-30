"""Staged quiz API client; no credentials persist outside the request context."""
import os
from urllib.parse import urlsplit
import httpx
from Pet_Finder.domain.quiz import validate_answers
from Pet_Finder.services.xano import _auth_json, XanoServiceUnavailable, XanoSessionExpired


async def quiz_request(token, answers=None):
    base = os.getenv("XANO_QUIZ_API_BASE_URL", "").strip()
    url = urlsplit(base)
    if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise XanoServiceUnavailable("O quiz ainda não está disponível.")
    if not isinstance(token, str) or not token or token != token.strip() or "\r" in token or "\n" in token:
        raise XanoSessionExpired("Sua sessão expirou. Entre novamente.")
    payload = validate_answers(answers) if answers is not None else None
    async with httpx.AsyncClient(base_url=base.rstrip("/") + "/", timeout=10, follow_redirects=False) as client:
        body = await _auth_json(client, "PUT" if payload is not None else "GET", "quiz", payload=payload, token=token)
    if set(body) != {"data"}:
        raise XanoServiceUnavailable("Resposta do quiz inválida.")
    if payload is not None:
        if body != {"data": {"saved": True}} or body["data"]["saved"] is not True:
            raise XanoServiceUnavailable("Não foi possível confirmar as respostas salvas.")
        return None
    data = body.get("data")
    return quiz_data(data)


def quiz_data(data):
    if data is None:
        return None
    if (not isinstance(data, dict) or set(data) != {"answers", "version", "updated_at"} or
            type(data.get("version")) is not int or data["version"] != 1 or type(data["updated_at"]) is not int or data["updated_at"] < 0):
        raise XanoServiceUnavailable("Não foi possível consultar as respostas.")
    return validate_answers(data.get("answers"))
