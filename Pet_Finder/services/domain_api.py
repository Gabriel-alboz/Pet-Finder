"""Shared server-only transport for newly published domain groups."""
import os
from urllib.parse import urlsplit
import httpx
from Pet_Finder.services.xano import _auth_json, XanoServiceUnavailable, XanoSessionExpired


async def request_domain(env, token, method, path, *, payload=None, params=None):
    base = os.getenv(env, "").strip()
    parsed = urlsplit(base)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment):
        raise XanoServiceUnavailable("Serviço ainda não disponível.")
    if not isinstance(token, str) or not token or token != token.strip() or "\r" in token or "\n" in token:
        raise XanoSessionExpired("Sua sessão expirou. Entre novamente.")
    async with httpx.AsyncClient(base_url=base.rstrip("/") + "/", timeout=15, follow_redirects=False, params=params) as client:
        body = await _auth_json(client, method, path, payload=payload, token=token)
    if not isinstance(body, dict) or set(body) != {"data"}:
        raise XanoServiceUnavailable("Resposta inesperada do serviço.")
    return body["data"]
