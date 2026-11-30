"""Interactive, sanitized read-only pet diagnosis; no domain record writes."""
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from scripts.validate_profile_edit_manual import hidden
from scripts.inspect_batch_bc import client as admin_client
from Pet_Finder.services.xano import authenticate
from Pet_Finder.services.pets import pet_page

AUTH = "https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1"
PETS = "https://x8ki-letl-twmt.n7.xano.io/api:Taw_TLZq:v1"


async def main():
    os.environ["XANO_API_BASE_URL"] = AUTH
    email = hidden("E-mail ONG (oculto): ")
    password = hidden("Senha ONG (oculta): ")
    try:
        session = await authenticate(email, password)
    finally:
        email = password = ""
    if session.user.account_type != "ONG":
        print("Conta não é ONG; diagnóstico interrompido.")
        return
    async with httpx.AsyncClient(base_url=PETS + "/", timeout=20, follow_redirects=False) as connection:
        response = await connection.get("ngo/pets", params={"page": 1, "per_page": 20}, headers={"Authorization": "Bearer " + session.token})
    print("GET /ngo/pets HTTP:", response.status_code)
    if response.status_code != 200:
        return
    body = response.json()
    print("Envelope contém apenas data:", isinstance(body, dict) and set(body) == {"data"})
    data = body.get("data") if isinstance(body, dict) else None
    print("Tipo de data:", "lista" if isinstance(data, list) else "objeto" if isinstance(data, dict) else "outro")
    if isinstance(data, list):
        print("Registros recebidos:", len(data))
    elif isinstance(data, dict) and isinstance(data.get("items"), list):
        print("Registros recebidos:", len(data["items"]))
    try:
        normalized = pet_page(data, 1, owned=True)
        print("Registros normalizados:", len(normalized["items"]))
        print("Proprietários retornados correspondem à sessão:", all(item["owner_id"] == session.user.user_id for item in normalized["items"]))
    except Exception:
        print("Normalização: rejeitada")
    count = 0
    page = 1
    with admin_client() as connection:
        while True:
            response = connection.get("workspace/151970/table/918407/content", params={"per_page": 100, "page": page})
            print("Consulta administrativa HTTP:", response.status_code)
            if response.status_code != 200:
                return
            body = response.json()
            if not isinstance(body, dict) or not isinstance(body.get("items"), list):
                print("Resposta administrativa inesperada.")
                return
            count += sum(row.get("owner_id") == session.user.user_id for row in body["items"] if isinstance(row, dict))
            next_page = body.get("nextPage")
            if next_page is None or next_page is False:
                break
            if type(next_page) is not int or next_page <= page:
                print("Paginação administrativa inválida.")
                return
            page = next_page
    print("Registros persistidos para a conta:", count)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as error:
        print("Diagnóstico interrompido:", type(error).__name__)
