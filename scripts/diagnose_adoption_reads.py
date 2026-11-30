"""Read-only, interactive adoption diagnosis with sanitized output."""
import asyncio
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import httpx
from scripts.validate_profile_edit_manual import hidden
from scripts.inspect_batch_bc import client as admin_client
from Pet_Finder.services.xano import authenticate
from Pet_Finder.services.adoptions import list_requests

AUTH = "https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1"
BASE = "https://x8ki-letl-twmt.n7.xano.io/api:Xhkf5_4s:v1"


async def main():
    os.environ["XANO_API_BASE_URL"] = AUTH
    os.environ["XANO_ADOPTIONS_API_BASE_URL"] = BASE
    email = hidden("E-mail da conta (oculto): ")
    password = hidden("Senha da conta (oculta): ")
    try:
        session = await authenticate(email, password)
    finally:
        email = password = ""
    async with httpx.AsyncClient(base_url=BASE + "/", timeout=20, follow_redirects=False) as connection:
        response = await connection.get("requests", params={"page": 1, "per_page": 20}, headers={"Authorization": "Bearer " + session.token})
    print("Perfil:", session.user.account_type)
    print("GET /requests HTTP:", response.status_code)
    if response.status_code != 200:
        try:
            failure = response.json()
        except ValueError:
            failure = None
        if isinstance(failure, dict):
            print("Campos de erro conhecidos:", ", ".join(k for k in ("code", "message", "payload") if k in failure) or "nenhum")
            message = str(failure.get("message", "")).casefold()
            categories = {"sql": ("sql", "database", "query", "postgres"),
                          "iteracao": ("foreach", "iterable", "array", "iterate"),
                          "variavel": ("variable", "undefined", "null", "property"),
                          "limite": ("rate limit", "too many", "limit"),
                          "banco": ("db.", "column", "table", "relation", "bind", "parameter"),
                          "permissao": ("permission", "authorization", "unauthorized", "forbidden"),
                          "tipo": ("type", "invalid", "cannot", "expected", "argument"),
                          "expressao": ("expression", "filter", "function", "operator", "push"),
                          "campo": ("field", "key", "missing", "not found"),
                          "infraestrutura": ("internal server", "unexpected", "exception", "error", "timeout")}
            print("Categoria técnica:", ", ".join(k for k, markers in categories.items() if any(m in message for m in markers)) or "não classificada")
            markers = ("type", "invalid", "cannot", "expected", "argument", "string", "integer", "boolean", "object", "value", "compare", "conversion", "filter", "operator", "query", "where", "function", "push", "foreach", "error")
            print("Termos técnicos encontrados:", ", ".join(word for word in markers if word in message) or "nenhum")
            allowed = set("a an the is are was were not no invalid valid expected unexpected cannot can could unable to for from of in on at with without by as be must should value values input inputs output data response request api database db table column field key name type string text int integer decimal number boolean bool array list object null missing empty required argument arguments parameter parameters query where filter filters expression operator function syntax operation comparison compare cast conversion format uuid timestamp date time page paging pagination offset sort limit return returns result status code server internal unknown user pet id or and true false".split())
            words = re.findall(r"[a-z]+", message)
            print("Sequência técnica sanitizada:", " ".join(word for word in words if word in allowed) or "indisponível")
            print("Erro de nome do serviço:", bool(re.fullmatch(r"invalid name:\s*[a-z0-9_-]+:\d+\s*", message)))
            name_candidates = ("adoption_request", "adoption_request_history", "user", "pet", "requests", "request_id", "adopter_id", "ngo_id", "pet_id", "id", "status", "message", "created_at", "updated_at", "items", "curpage", "nextpage", "itemstotal", "actor", "result", "row", "push", "auth")
            print("Nomes conhecidos no erro:", ", ".join(name for name in name_candidates if re.search(r"(?<![a-z0-9_])" + re.escape(name) + r"(?![a-z0-9_])", message)) or "nenhum")
            code = failure.get("code")
            known_codes = {"ERROR_CODE_FATAL", "ERROR_CODE_INPUT_ERROR", "ERROR_CODE_ACCESS_DENIED", "ERROR_CODE_NOT_FOUND", "ERROR_CODE_INTERNAL_SERVER_ERROR"}
            print("Código técnico:", code if code in known_codes else "não classificado")
        return
    body = response.json()
    data = body.get("data") if isinstance(body, dict) else None
    print("Envelope apenas data:", isinstance(body, dict) and set(body) == {"data"})
    print("Tipo de data:", "objeto" if isinstance(data, dict) else "lista" if isinstance(data, list) else "outro")
    if isinstance(data, dict):
        for key in ("items", "curPage", "nextPage", "itemsTotal"):
            value = data.get(key)
            print(key + ":", "ausente" if key not in data else "lista com " + str(len(value)) + " itens" if key == "items" and isinstance(value, list) else type(value).__name__)
    try:
        normalized = await list_requests(session.token)
        print("Registros normalizados:", len(normalized["items"]))
    except Exception as error:
        print("Normalização:", type(error).__name__)
    count, page = 0, 1
    field = "adopter_id" if session.user.account_type == "ADOTANTE" else "ngo_id"
    with admin_client() as connection:
        while True:
            response = connection.get("workspace/151970/table/918812/content", params={"per_page": 100, "page": page})
            print("Consulta administrativa HTTP:", response.status_code)
            if response.status_code != 200:
                return
            body = response.json()
            if not isinstance(body, dict) or not isinstance(body.get("items"), list):
                print("Resposta administrativa inesperada.")
                return
            count += sum(row.get(field) == session.user.user_id for row in body["items"] if isinstance(row, dict))
            next_page = body.get("nextPage")
            if next_page is None or next_page is False:
                break
            if type(next_page) is not int or next_page <= page:
                print("Paginação administrativa inválida.")
                return
            page = next_page
    print("Solicitações persistidas para a conta:", count)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as error:
        print("Diagnóstico interrompido:", type(error).__name__)
