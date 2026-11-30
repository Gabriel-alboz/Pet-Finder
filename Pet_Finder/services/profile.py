"""Own-profile read; response values never appear in exceptions or logs."""

import copy
import httpx
from Pet_Finder.domain.profile_validation import validate_profile, identity
from Pet_Finder.services.xano import _auth_base_url, _auth_json, XanoServiceUnavailable, XanoSessionExpired


async def get_account_profile(token: str, user_id: int, account_type: str) -> dict:
    if (not isinstance(token, str) or not token or token != token.strip()
            or "\r" in token or "\n" in token or type(user_id) is not int or user_id <= 0
            or account_type not in ("ADOTANTE", "ONG")):
        raise XanoSessionExpired("Sua sessão expirou. Entre novamente.")
    async with httpx.AsyncClient(base_url=_auth_base_url(), timeout=10, follow_redirects=False) as client:
        body = await _auth_json(client, "GET", "account/profile", token=token)
    if validate_profile(body, account_type):
        raise XanoServiceUnavailable("Não foi possível carregar o perfil com segurança.")
    data = body["data"]
    if identity(data["id"]) != user_id:
        raise XanoSessionExpired("Sua sessão não é válida. Entre novamente.")
    return copy.deepcopy(data)


async def update_account_profile(token: str, user_id: int, account_type: str, payload: dict) -> None:
    """Staged PATCH client; enabled only after selective endpoint publication."""
    allowed = {"name", "phone", "address", "city", "uf"}
    allowed |= {"about_me", "adoption_preferences"} if account_type == "ADOTANTE" else {"description"}
    if account_type not in ("ADOTANTE", "ONG") or not isinstance(payload, dict) or set(payload) != allowed:
        raise XanoServiceUnavailable("Confira os campos de atualização.")
    # Validate token and identity before writing; full profile validation stays on read.
    if not isinstance(token, str) or not token or token != token.strip() or "\r" in token or "\n" in token or type(user_id) is not int or user_id <= 0:
        raise XanoSessionExpired("Sua sessão expirou. Entre novamente.")
    async with httpx.AsyncClient(base_url=_auth_base_url(), timeout=10, follow_redirects=False) as client:
        result = await _auth_json(client, "PATCH", "account/profile", payload=payload, token=token)
    if result != {"data": {"updated": True}} or result["data"]["updated"] is not True:
        raise XanoServiceUnavailable("Não foi possível confirmar a atualização. Consulte o perfil antes de tentar novamente.")
