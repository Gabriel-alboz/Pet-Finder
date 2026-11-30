"""Idempotent demo seed for Xano. Dry-run by default; never prints secrets."""
import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Pet_Finder.services.xano import XanoAuthError, authenticate
from Pet_Finder.domain.pets import validate_pet_details
from Pet_Finder.services.pets import set_pet_availability

SECRETS = ROOT / ".demo-secrets.json"
AUTH_BASE = "https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1/"
ORG_BASE = "https://x8ki-letl-twmt.n7.xano.io/api:A7eXLPWX:v1/"
PET_BASE = "https://x8ki-letl-twmt.n7.xano.io/api:Taw_TLZq:v1/"
QUIZ_BASE = "https://x8ki-letl-twmt.n7.xano.io/api:NRr6mqHV:v1/"
ADOPTION_BASE = "https://x8ki-letl-twmt.n7.xano.io/api:Xhkf5_4s:v1/"
COMM_BASE = "https://x8ki-letl-twmt.n7.xano.io/api:Kl3Pu3OX:v1/"

NGOS = [
    {"label":"DEMO — Instituto Patas do Bem","email":"demo.patas@example.test","city":"São Paulo","uf":"SP","description":"ONG demonstrativa voltada ao resgate e adoção responsável de cães e gatos."},
    {"label":"DEMO — Projeto Novo Lar","email":"demo.novolar@example.test","city":"Campinas","uf":"SP","description":"ONG demonstrativa que reúne animais em espera por um lar responsável."},
    {"label":"DEMO — Amigos de Quatro Patas","email":"demo.amigos@example.test","city":"Curitiba","uf":"PR","description":"Projeto demonstrativo de acolhimento responsável e adoção consciente."},
    {"label":"DEMO — Refúgio Amor Animal","email":"demo.refugio@example.test","city":"Belo Horizonte","uf":"MG","description":"Refúgio demonstrativo para animais disponíveis a adotantes compatíveis."},
]
ADOPTERS = [
    {"label":"DEMO — Adotante São Paulo","email":"demo.adotante1@example.test","city":"São Paulo","uf":"SP"},
    {"label":"DEMO — Adotante Campinas","email":"demo.adotante2@example.test","city":"Campinas","uf":"SP"},
]

PET_NAMES = [
    ("DEMO — Reserva Apolo", "CAO", "Vira-lata", "MACHO", "ADULTO", "MEDIO", "ALTO", "São Paulo", "SP", True, True),
    ("DEMO — Teste Luna", "GATO", "SRD", "FEMEA", "ADULTO", "PEQUENO", "MODERADO", "São Paulo", "SP", True, True),
    ("DEMO — Cão Nino", "CAO", "Beagle", "MACHO", "FILHOTE", "PEQUENO", "ALTO", "Campinas", "SP", True, True),
    ("DEMO — Gata Mel", "GATO", "Angorá", "FEMEA", "ADULTO", "PEQUENO", "BAIXO", "Campinas", "SP", True, False),
    ("DEMO — Cão Thor", "CAO", "Pastor", "MACHO", "ADULTO", "GRANDE", "MODERADO", "Curitiba", "PR", True, True),
    ("DEMO — Gata Nina", "GATO", "SRD", "FEMEA", "IDOSO", "PEQUENO", "BAIXO", "Curitiba", "PR", True, True),
    ("DEMO — Cão Bento", "CAO", "Poodle", "MACHO", "FILHOTE", "PEQUENO", "MODERADO", "Belo Horizonte", "MG", True, True),
    ("DEMO — Gato Simba", "GATO", "SRD", "MACHO", "ADULTO", "MEDIO", "ALTO", "Belo Horizonte", "MG", True, False),
]

QUIZ = {
    "species":"SEM_PREFERENCIA", "size":"SEM_PREFERENCIA", "home_type":"APARTAMENTO",
    "outdoor_space":False, "daily_time":"1_A_3H", "activity_level":"MODERADO",
    "has_children":False, "has_other_animals":False, "age_range":"SEM_PREFERENCIA",
    "personality":"TRANQUILO", "accept_special_needs":True,
    "experience":"PRIMEIRA_ADOCAO", "city":"São Paulo", "uf":"SP",
}


def load_secrets():
    if not SECRETS.is_file():
        raise RuntimeError("demo_credentials_missing")
    return json.loads(SECRETS.read_text(encoding="utf-8"))


async def org_profile(session, ngo):
    fields = {
        "name": ngo["label"], "description": ngo["description"], "city": ngo["city"],
        "uf": ngo["uf"], "public_phone": "", "public_email": ngo["email"],
    }
    async with httpx.AsyncClient(base_url=ORG_BASE, timeout=15, follow_redirects=False) as client:
        headers = {"Authorization": "Bearer " + session.token}
        current = await client.get("ngo/public-profile", headers=headers)
        if current.status_code == 429:
            raise RuntimeError("DEMO_STOP_LIMIT")
        if current.status_code != 200:
            raise RuntimeError("institutional_profile_unverified")
        profile = current.json().get("data")
        if not isinstance(profile, dict) or not isinstance(profile.get("fields"), dict):
            raise RuntimeError("institutional_profile_invalid")
        if profile.get("published") is True:
            return
        response = await client.put(
            "ngo/public-profile", headers=headers, json={**fields, "published": True}
        )
        if response.status_code == 429:
            retry = response.headers.get("retry-after")
            print("DEMO_RATE_LIMITED RETRY_AFTER=" + (retry if retry else "INDEFINIDO"))
            raise RuntimeError("DEMO_STOP_LIMIT")
        if response.status_code not in (200,201):
            raise RuntimeError("institutional_profile_rejected")


async def create_pet(session, name, species, breed, sex, age_range, size, energy, city, uf, compatible_children, compatible_animals):
    payload = {
        "name":name, "species":species, "breed":breed, "sex":sex, "age_range":age_range,
        "size":size, "age_months":3 if age_range == "FILHOTE" else 120 if age_range == "IDOSO" else 24,
        "weight_kg":4.5 if species == "GATO" else 12.0, "color":"Não informado",
        "description":"Pet demonstrativo criado para apresentação acadêmica. Temperamento fictício, saúde e adoção devem ser confirmados pelo responsável.",
        "personality":"Tranquilo e adaptável", "energy_level":energy,
        "compatible_children":compatible_children, "compatible_animals":compatible_animals,
        "vaccinated":True, "neutered":True, "dewormed":True, "special_needs":False,
        "special_needs_description":"Nenhuma necessidade especial informada", "city":city, "uf":uf,
        "suitable_home_types":["APARTAMENTO","CASA"],
    }
    payload = validate_pet_details(payload)
    async with httpx.AsyncClient(base_url=PET_BASE, timeout=15, follow_redirects=False) as client:
        response = await client.post("ngo/pets", headers={"Authorization":"Bearer "+session.token}, json=payload)
        if response.status_code == 429:
            retry = response.headers.get("retry-after")
            print("DEMO_RATE_LIMITED RETRY_AFTER=" + (retry if retry else "INDEFINIDO"))
            raise RuntimeError("DEMO_STOP_LIMIT")
        if response.status_code not in (200,201):
            print("PET_CREATE_STATUS="+str(response.status_code))
            raise RuntimeError("pet_create_rejected")
        data=response.json().get("data",{})
        pet_id = data.get("id")
        if type(pet_id) is not int or pet_id <= 0:
            raise RuntimeError("pet_create_unconfirmed")
        return pet_id


async def list_own(session):
    pets = {}
    page = 1
    expected_total = None
    async with httpx.AsyncClient(base_url=PET_BASE, timeout=15, follow_redirects=False) as client:
        while page <= 100:
            response = await client.get(
                "ngo/pets", headers={"Authorization": "Bearer " + session.token},
                params={"page": page, "per_page": 20},
            )
            if response.status_code == 429:
                raise RuntimeError("DEMO_STOP_LIMIT")
            if response.status_code != 200:
                raise RuntimeError(f"owned_inventory_http_{response.status_code}")
            data = response.json().get("data")
            if not isinstance(data, dict) or data.get("curPage") != page:
                raise RuntimeError("owned_inventory_invalid")
            items, total = data.get("items"), data.get("itemsTotal")
            if not isinstance(items, list) or type(total) is not int or total < 0:
                raise RuntimeError("owned_inventory_invalid")
            if expected_total is None:
                expected_total = total
            if total != expected_total:
                raise RuntimeError("owned_inventory_changed")
            for item in items:
                if (not isinstance(item, dict) or type(item.get("id")) is not int
                        or item["id"] in pets or not isinstance(item.get("name"), str)
                        or item.get("owner_id") != session.user.user_id):
                    raise RuntimeError("owned_inventory_invalid")
                pets[item["id"]] = item
            if "nextPage" not in data:
                raise RuntimeError("owned_inventory_incomplete")
            next_page = data["nextPage"]
            if next_page is None and len(pets) == total:
                return list(pets.values())
            if type(next_page) is not int or next_page != page + 1 or not items:
                raise RuntimeError("owned_inventory_incomplete")
            page = next_page
    raise RuntimeError("owned_inventory_page_limit")


async def save_quiz(session):
    async with httpx.AsyncClient(base_url=QUIZ_BASE, timeout=15, follow_redirects=False) as client:
        response=await client.put("quiz", headers={"Authorization":"Bearer "+session.token}, json=QUIZ)
        if response.status_code == 429:
            retry = response.headers.get("retry-after")
            print("DEMO_RATE_LIMITED RETRY_AFTER=" + (retry if retry else "INDEFINIDO"))
            raise RuntimeError("DEMO_STOP_LIMIT")
        if response.status_code not in (200,201):
            raise RuntimeError("quiz_save_rejected")


async def seed(execute=False, ngo_email=None):
    print("DEMO_DRY_RUN" if not execute else "DEMO_EXECUTAR")
    print("NGOS_PREPARADAS="+str(len(NGOS))+" ADOTANTES_PREPARADOS="+str(len(ADOPTERS)))
    if not execute:
        print("SEM_ESCRITA EXECUTE=--execute")
        return
    data = load_secrets()
    os.environ["XANO_API_BASE_URL"] = AUTH_BASE
    os.environ["XANO_PETS_API_BASE_URL"] = PET_BASE

    for index, ngo in enumerate(NGOS):
        if ngo_email and ngo["email"] != ngo_email:
            continue
        entry=data["ngos"][ngo["email"]]
        ngo={**ngo,"_password":entry["password"]}
        session = await authenticate(ngo["email"], ngo["_password"])
        if session.user.account_type != "ONG":
            raise RuntimeError("unexpected_demo_role")
        own = await list_own(session)
        await org_profile(session, ngo)
        existing={item.get("name") for item in own}
        reused = sum(name.startswith("DEMO — ") for name in existing)
        created = 0
        print("ONG_PRONTA="+ngo["label"])
        for i in range(5):
            if created + reused >= 5:
                break
            base_index=index * 5 + i
            if base_index < len(PET_NAMES):
                p=PET_NAMES[base_index]
            else:
                species, sex, age, size, energy = (
                    ("CAO", "MACHO", "ADULTO", "GRANDE", "ALTO"),
                    ("GATO", "FEMEA", "FILHOTE", "PEQUENO", "MODERADO"),
                    ("CAO", "FEMEA", "IDOSO", "MEDIO", "BAIXO"),
                    ("GATO", "MACHO", "ADULTO", "PEQUENO", "MODERADO"),
                    ("CAO", "MACHO", "FILHOTE", "PEQUENO", "ALTO"),
                )[i]
                p=(f"DEMO — Pet {base_index+1}",species,"SRD",sex,age,size,energy,ngo["city"],ngo["uf"],True,i != 2)
            if p[0] not in existing:
                await asyncio.sleep(3)
                pet_id = await create_pet(session, *p[:7], ngo["city"], ngo["uf"], *p[9:])
                created += 1
                if i < 4:
                    await asyncio.sleep(3)
                    await set_pet_availability(session.token, pet_id, "DISPONIVEL")
        print(f"PETS_CRIADOS={created} PETS_REAPROVEITADOS={reused}")

    if ngo_email:
        return

    for adopter in ADOPTERS:
        entry=data["adopters"][adopter["email"]]
        adopter={**adopter,"_password":entry["password"]}
        session = await authenticate(adopter["email"], adopter["_password"])
        if session.user.account_type != "ADOTANTE":
            raise RuntimeError("unexpected_demo_role")
        await save_quiz(session)
        print("ADOTANTE_PRONTO="+adopter["label"])

    print("PETS_DEMO_ALVO=20_+_estados_existentes_preservados")
    print("SENHAS_LOCAIS=.demo-secrets.json")


def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute",action="store_true")
    parser.add_argument("--ngo-email", choices=[item["email"] for item in NGOS])
    args=parser.parse_args()
    try:
        asyncio.run(seed(args.execute, args.ngo_email))
    except XanoAuthError as error:
        parser.exit(1, f"Falha de autenticação no seed. {error}\n")
    except RuntimeError as error:
        parser.exit(1, f"Seed interrompido ({error}). Confira o inventário antes de repetir.\n")
    except (httpx.HTTPError, ValueError):
        parser.exit(1, "A API falhou ou retornou um inventário inválido. Confira antes de repetir.\n")

if __name__ == "__main__":
    cli()
