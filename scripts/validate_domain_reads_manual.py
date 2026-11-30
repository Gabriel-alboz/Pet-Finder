"""Manual B/C reads only. Import/runpy performs no HTTP, input or authentication.

POST is used only by the existing login helper after explicit consent. Domain
calls are GET only, fixed to this workspace's four known canonical API URLs.
No files, logs, personal values, tokens or response bodies are printed or saved.
"""
import argparse
import asyncio
import os
from pathlib import Path
import sys
import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validate_profile_edit_manual import hidden, login, pace
from Pet_Finder.services.pets import pet_page, _pet
from Pet_Finder.services.organizations import organization_page, organization, public_settings_data
from Pet_Finder.services.quiz import quiz_data
from Pet_Finder.dashboard import dashboard_data

ORIGIN = "https://x8ki-letl-twmt.n7.xano.io"
BASES = {"XANO_API_BASE_URL": ORIGIN + "/api:yFqRLsBC:v1",
         "XANO_PETS_API_BASE_URL": ORIGIN + "/api:Taw_TLZq:v1",
         "XANO_QUIZ_API_BASE_URL": ORIGIN + "/api:NRr6mqHV:v1",
         "XANO_ORGANIZATIONS_API_BASE_URL": ORIGIN + "/api:A7eXLPWX:v1"}
PETS, ORGS, QUIZ = "XANO_PETS_API_BASE_URL", "XANO_ORGANIZATIONS_API_BASE_URL", "XANO_QUIZ_API_BASE_URL"
ENDPOINTS = {4138884: (PETS, "pets"), 4138886: (PETS, "pets/{id}"),
             4138904: (PETS, "ngo/pets"), 4138947: (PETS, "ngo/dashboard"),
             4139043: (ORGS, "organizations"), 4139044: (ORGS, "organizations/{id}"),
             4139045: (ORGS, "ngo/public-profile"), 4139046: (ORGS, "organizations/{id}/pets"),
             4138878: (QUIZ, "quiz")}


class ReadCheckError(Exception):
    """Fixed-category failures only; never wrap a server response."""


def configured():
    if any(os.getenv(key, "").strip().rstrip("/") != expected for key, expected in BASES.items()):
        raise ReadCheckError("CONFIGURACAO_INVALIDA")


def security_headers(headers):
    directives = {part.strip().lower() for part in headers.get("cache-control", "").split(",")}
    vary = {part.strip().lower() for part in headers.get("vary", "").split(",")}
    return {"private", "no-store"} <= directives and "authorization" in vary


class ReadMatrix:
    def __init__(self, client_factory=httpx.AsyncClient):
        self.client_factory = client_factory
        self.calls = self.failed = self.pending = 0

    def emit(self, category, endpoint):
        # Every caller supplies a literal category and a registry ID, never data.
        if endpoint not in ENDPOINTS or not category.replace("_", "").isalnum() or not category.isascii():
            raise ReadCheckError("SAIDA_INVALIDA")
        print(str(endpoint) + " " + category + " $.data")

    def defer(self, category, endpoint):
        self.pending += 1
        self.emit(category, endpoint)

    async def get(self, endpoint, token, *, record_id=None, params=None):
        if endpoint not in ENDPOINTS or self.calls >= 64:
            raise ReadCheckError("ESCOPO_OU_LIMITE_INVALIDO")
        env, route = ENDPOINTS[endpoint]
        if "{id}" in route:
            if type(record_id) is not int or record_id <= 0:
                raise ReadCheckError("ID_AUTORIZADO_AUSENTE")
            route = route.replace("{id}", str(record_id))
        elif record_id is not None:
            raise ReadCheckError("ESCOPO_INVALIDO")
        await pace()
        self.calls += 1
        async with self.client_factory(base_url=BASES[env] + "/", timeout=15, follow_redirects=False) as client:
            response = await client.get(route, params=params, headers={"Authorization": "Bearer " + token} if token else {})
        if response.status_code == 429 or response.status_code >= 500:
            raise ReadCheckError("LIMITE_OU_FALHA_SERVICO")
        return response

    async def rejection(self, endpoint, token, *, expected, record_id=None, params=None):
        response = await self.get(endpoint, token, record_id=record_id, params=params)
        if response.status_code == expected:
            self.emit("ACESSO_REJEITADO_COMO_ESPERADO", endpoint)
        else:
            self.failed += 1
            self.emit("REPROVADO_REJEICAO_DE_ACESSO", endpoint)

    async def success(self, endpoint, token, validator, **kwargs):
        response = await self.get(endpoint, token, **kwargs)
        if response.status_code != 200:
            self.failed += 1
            self.emit("REPROVADO_HTTP", endpoint)
            return None
        if not security_headers(response.headers):
            self.failed += 1
            self.emit("REPROVADO_HEADERS", endpoint)
            return None
        try:
            body = response.json()
            if not isinstance(body, dict) or set(body) != {"data"}:
                raise ValueError()
            data = validator(body["data"])
        except Exception:
            self.failed += 1
            self.emit("REPROVADO_CONTRATO", endpoint)
            return None
        self.emit("LEITURA_E_HEADERS_APROVADOS", endpoint)
        return data

    async def catalog(self, token):
        result = await self.success(4138884, token, lambda value: pet_page(value, 1), params={"page": 1, "per_page": 20})
        if result is None:
            return
        if not result["items"]:
            self.defer("PENDENTE_DETALHE_FILTROS_SEM_REGISTROS", 4138886)
            return
        sample = result["items"][0]
        def detail(data):
            value = _pet(data)
            if value["id"] != sample["id"] or value["status"] != "DISPONIVEL":
                raise ValueError()
            return value
        await self.success(4138886, token, detail, record_id=sample["id"])
        def filtered(data):
            value = pet_page(data, 1)
            if any(row["species"] != sample["species"] or row["uf"] != sample["uf"] for row in value["items"]):
                raise ValueError()
            return value
        selection = await self.success(4138884, token, filtered, params={"page": 1, "per_page": 20, "species": sample["species"], "uf": sample["uf"]})
        if selection is not None and not selection["items"]:
            self.defer("INCONCLUSIVO_FILTRO_OU_ALTERACAO_CONCORRENTE", 4138884)
        if result["nextPage"]:
            page = result["nextPage"]
            await self.success(4138884, token, lambda value: pet_page(value, page), params={"page": page, "per_page": 20})
        else:
            self.defer("PENDENTE_PAGINACAO_SEM_SEGUNDA_PAGINA", 4138884)

    async def directory(self, token):
        result = await self.success(4139043, token, organization_page, params={"cursor": 0})
        if result is None:
            return
        if result["has_more"]:
            cursor = result["next_cursor"]
            await self.success(4139043, token, lambda data: organization_page(data, cursor), params={"cursor": cursor})
        else:
            self.defer("PENDENTE_CURSOR_SEM_PROXIMO_BLOCO", 4139043)
        await self.success(4139043, token, lambda data: organization_page(data, available_only=True), params={"cursor": 0, "available_only": "true"})
        if not result["items"]:
            self.defer("PENDENTE_DETALHE_E_RELACAO_SEM_ONG_PUBLICADA", 4139044)
            self.defer("PENDENTE_SEM_ONG_PUBLICADA", 4139046)
            return
        sample = result["items"][0]
        def detail(data):
            value = organization(data)
            if value["id"] != sample["id"]:
                raise ValueError()
            return value
        await self.success(4139044, token, detail, record_id=sample["id"])
        def related(data):
            value = pet_page(data, 1)
            if any(row["owner_id"] != sample["id"] for row in value["items"]):
                raise ValueError()
            return value
        related_pets = await self.success(4139046, token, related, record_id=sample["id"], params={"page": 1, "per_page": 20})
        if related_pets is not None and not related_pets["items"]:
            self.defer("PENDENTE_RELACAO_SEM_PETS", 4139046)
        def filtered(data):
            value = organization_page(data)
            if any(row["city"] != sample["city"] or row["uf"] != sample["uf"] for row in value["items"]):
                raise ValueError()
            return value
        selection = await self.success(4139043, token, filtered, params={"cursor": 0, "city": sample["city"], "uf": sample["uf"]})
        if selection is not None and not selection["items"]:
            self.defer("INCONCLUSIVO_FILTRO_OU_ALTERACAO_CONCORRENTE", 4139043)

    async def run(self, sessions):
        adopter, ngo = sessions
        if adopter[0] == ngo[0]:
            raise ReadCheckError("CONTAS_NAO_DISTINTAS")
        for _, token in sessions:
            await self.catalog(token)
            await self.directory(token)
        def own_pets(data):
            result = pet_page(data, 1, owned=True)
            if any(pet["owner_id"] != ngo[0] for pet in result["items"]):
                raise ValueError()
            return result
        own = await self.success(4138904, ngo[1], own_pets, params={"page": 1, "per_page": 20})
        await self.success(4138947, ngo[1], dashboard_data)
        await self.success(4139045, ngo[1], public_settings_data)
        for endpoint in (4138904, 4138947, 4139045):
            await self.rejection(endpoint, adopter[1], expected=403)
        for endpoint in (4138884, 4139043, 4138878, 4138904, 4138947, 4139045):
            await self.rejection(endpoint, "", expected=401)
        failures = self.failed
        quiz = await self.success(4138878, adopter[1], quiz_data)
        if quiz is None and self.failed == failures:
            self.defer("PENDENTE_QUIZ_AUSENTE", 4138878)
        await self.rejection(4138878, ngo[1], expected=403)
        await self.rejection(4138884, adopter[1], expected=400, params={"page": 0})
        await self.rejection(4139043, adopter[1], expected=400, params={"cursor": -1})
        if own is not None:
            private = next((pet for pet in own["items"] if pet["status"] != "DISPONIVEL"), None)
            if private:
                await self.rejection(4138886, adopter[1], expected=404, record_id=private["id"])
            else:
                self.defer("PENDENTE_SEM_PET_PRIVADO", 4138886)
        self.defer("PENDENTE_ISOLAMENTO_SEGUNDA_ONG", 4138904)
        self.defer("PENDENTE_ISOLAMENTO_SEGUNDO_ADOTANTE", 4138878)
        self.defer("PENDENTE_ESCRITA_QUIZ_NAO_AUTORIZADA", 4138878)
        print("LEITURAS_REPROVADAS" if self.failed else "LEITURAS_SEM_REPROVACOES_COM_COBERTURA_PENDENTE")
        print("RESUMO_LEITURAS chamadas="+str(self.calls)+" reprovacoes="+str(self.failed)+" pendencias="+str(self.pending))
        return self.failed == 0


async def main(authorized=False):
    if not authorized:
        print("AUTORIZACAO_DE_LEITURA_NECESSARIA")
        return
    configured()
    if hidden("Somente contas de teste autorizadas. Digite VALIDAR LEITURAS (oculto): ") != "VALIDAR LEITURAS":
        print("CANCELADO_SEM_CHAMADAS")
        return
    sessions = []
    try:
        for kind in ("ADOTANTE", "ONG"):
            token, identity, _ = await login(kind)
            sessions.append((identity, token))
        return await ReadMatrix().run(sessions)
    finally:
        sessions.clear()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authorized-read-only", action="store_true")
    args = parser.parse_args()
    try:
        result=asyncio.run(main(args.authorized_read_only))
        sys.exit(1 if result is False else 0)
    except (Exception, KeyboardInterrupt):
        print("INTERROMPIDO_SEM_DIAGNOSTICO_PESSOAL; nenhuma escrita de dominio executada.")
        sys.exit(1)
