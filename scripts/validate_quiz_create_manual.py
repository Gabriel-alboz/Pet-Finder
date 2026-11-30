"""Manual first-quiz acceptance. No HTTP at import; no write by default.

The explicit write mode requires separate authorization to CREATE AND RETAIN
one synthetic quiz on an existing adopter test account. Never deletes or retries.
"""
import argparse
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.validate_profile_edit_manual import configured_base, hidden, login, pace
from Pet_Finder.domain.quiz import validate_answers
from Pet_Finder.services.quiz import quiz_request

EXPECTED_QUIZ_BASE = "https://x8ki-letl-twmt.n7.xano.io/api:NRr6mqHV:v1"
CONSENT = "CRIAR E MANTER QUIZ SINTETICO"
SYNTHETIC = {
    "species": "SEM_PREFERENCIA", "size": "SEM_PREFERENCIA",
    "home_type": "CASA", "daily_time": "1_A_3H", "activity_level": "MODERADO",
    "age_range": "SEM_PREFERENCIA", "personality": "SEM_PREFERENCIA",
    "experience": "PRIMEIRA_ADOCAO", "outdoor_space": False,
    "has_children": False, "has_other_animals": False, "accept_special_needs": True,
    "city": "Municipio de teste", "uf": "SP",
}


async def run(create_and_retain=False, *, confirm=hidden):
    stage, attempted, acknowledged = "CONFIGURACAO", False, False
    try:
        configured_base()
        if os.getenv("XANO_QUIZ_API_BASE_URL", "").strip().rstrip("/") != EXPECTED_QUIZ_BASE:
            raise ValueError()
        fixture = validate_answers(SYNTHETIC)
        stage = "IDENTIDADE_ADOTANTE"
        token, _, _ = await login("ADOTANTE")  # hidden credentials + own profile
        stage = "LEITURA_QUIZ"
        await pace()
        original = await quiz_request(token)
        print("QUIZ_AUSENTE" if original is None else "QUIZ_EXISTENTE_NAO_ALTERADO")
        if not create_and_retain or original is not None:
            print("ESCRITA_NAO_INICIADA")
            return
        print("ESCOPO=quiz_response.answers; CRIACAO_RETIDA; SEM_RESTAURACAO_A_AUSENCIA")
        print("Feche outros editores. Digite a frase de autorizacao de criacao/retenção local.")
        if confirm("Confirmacao (oculta): ") != CONSENT:
            print("CANCELADO ESCRITA_NAO_INICIADA")
            return
        # Detect drift; this is NOT a concurrency guarantee or compare-and-swap.
        stage = "RELEITURA_ANTES_DA_CRIACAO"
        await pace()
        if await quiz_request(token) is not None:
            print("ALTERACAO_CONCORRENTE ESCRITA_NAO_INICIADA")
            return
        stage, attempted = "PUT_UNICO", True
        print("ESCRITA_INICIADA")
        await pace()
        try:
            await quiz_request(token, fixture)
            acknowledged = True
            print("ESCRITA_CONFIRMADA")
        except Exception:
            print("ESCRITA_RESULTADO_INDETERMINADO SEM_REPETICAO")
        stage = "CONFERENCIA_APOS_PUT"
        await pace()
        observed = await quiz_request(token)
        if observed == fixture:
            print("FIXTURE_OBSERVADA RETENCAO_NECESSARIA")
            print("CRIACAO_E_PERSISTENCIA_APROVADAS" if acknowledged else
                  "ACK_NAO_CONFIRMADO MATRIZ_INCONCLUSIVA")
        else:
            print("FIXTURE_NAO_CONFIRMADA MATRIZ_INCONCLUSIVA SEM_NOVA_ESCRITA")
        print("RESTAURACAO_A_AUSENCIA_NAO_EXECUTADA; NAO_EXCLUIR_REGISTROS")
    except (EOFError, KeyboardInterrupt):
        print("INTERROMPIDO ETAPA=" + stage)
        print("ESCRITA_RESULTADO_INDETERMINADO" if attempted else "ESCRITA_NAO_INICIADA")
    except Exception:
        print("ERRO_SANITIZADO ETAPA=" + stage)
        print("ESCRITA_RESULTADO_INDETERMINADO" if attempted else "ESCRITA_NAO_INICIADA")


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create-and-retain", action="store_true",
                        help="Requires separate authorization for one retained test quiz.")
    args = parser.parse_args()
    asyncio.run(run(args.create_and_retain))


if __name__ == "__main__":
    cli()
