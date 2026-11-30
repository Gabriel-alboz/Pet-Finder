"""One synthetic pet race; requires separate write authorization and hidden confirmation.

No HTTP or prompting on import. Does not certify adoption concurrency.
"""
import argparse
import asyncio
from pathlib import Path
import sys
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.validate_profile_edit_manual import hidden, login
from Pet_Finder.domain.pets import EDITABLE
from Pet_Finder.services.pets import get_pet, save_pet


def synthetic(marker):
    return dict(name="Teste concorrencia " + marker, breed="", color="", description="Registro sintetico autorizado para teste de concorrencia.",
                personality="", special_needs_description="", city="Cidade sintetica", uf="SP", species="CAO", sex="DESCONHECIDO",
                age_range="DESCONHECIDO", size="DESCONHECIDO", energy_level="DESCONHECIDO", status="PAUSADO", compatible_children=None,
                compatible_animals=None, vaccinated=None, neutered=None, dewormed=None, special_needs=None, age_months=None,
                weight_kg=None, suitable_home_types=[])


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authorized-synthetic-writes", action="store_true")
    args = parser.parse_args()
    if not args.authorized_synthetic_writes:
        print("BLOQUEADO: exige autorizacao especifica de escrita sintetica e endpoints de mutacao revisados.")
        return
    if hidden("Autoriza criar 1 pet sintetico, disputar 2 edicoes e arquivar? Digite TESTE SINTETICO AUTORIZADO (oculto): ") != "TESTE SINTETICO AUTORIZADO":
        print("CANCELADO_SEM_HTTP")
        return
    token, owner, _ = await login("ONG")
    marker = uuid4().hex
    fields = synthetic(marker)
    pet_id = None
    try:
        try:
            created = await save_pet(token, fields)
            pet_id = created["id"]
        except Exception:
            print("CRIACAO_INCONCLUSIVA; nao repetir. Identificador exclusivamente sintetico para reconciliacao:", marker)
            raise
        base = await get_pet(token, pet_id)
        if base["owner_id"] != owner or base["revision"] != 0:
            raise RuntimeError()
        gate = asyncio.Event()
        async def writer(suffix):
            await gate.wait()
            return await save_pet(token, {**fields, "name": fields["name"] + suffix}, pet_id=pet_id, expected_revision=0)
        jobs = [asyncio.create_task(writer(" A")), asyncio.create_task(writer(" B"))]
        gate.set()
        outcomes = await asyncio.gather(*jobs, return_exceptions=True)
        winners = sum(isinstance(value, dict) for value in outcomes)
        observed = await get_pet(token, pet_id)
        consistent = observed["owner_id"] == owner and observed["revision"] == 1 and observed["name"] in {fields["name"] + " A", fields["name"] + " B"}
        print("UM_VENCEDOR_E_REVISAO_CONSISTENTE" if winners == 1 and consistent else "CONCORRENCIA_REPROVADA_OU_INCONCLUSIVA")
        print("Esta evidencia nao comprova dupla conclusao, rollback parcial ou isolamento global.")
    finally:
        if pet_id is not None:
            current = await get_pet(token, pet_id)
            if current["owner_id"] != owner or not current["name"].startswith(fields["name"]):
                print("ARQUIVAMENTO_BLOQUEADO_POR_DIVERGENCIA")
                raise RuntimeError()
            payload = {key: current[key] for key in EDITABLE}
            payload["status"] = "ARQUIVADO"
            await save_pet(token, payload, pet_id=pet_id, expected_revision=current["revision"])
            archived = await get_pet(token, pet_id)
            if archived["status"] != "ARQUIVADO":
                raise RuntimeError()
            print("PET_SINTETICO_ARQUIVADO; historico preservado, nenhuma exclusao.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (Exception, KeyboardInterrupt):
        print("INTERROMPIDO; dados/erros HTTP suprimidos. Conferir arquivamento antes de repetir.")
        sys.exit(1)
