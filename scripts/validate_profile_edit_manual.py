"""Sanitized manual profile diagnosis. Default: read-only. Import has no HTTP."""
import argparse
import asyncio
import copy
from contextvars import ContextVar
from dataclasses import dataclass, field
import getpass
import json
import sys
import warnings
import time
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from Pet_Finder.services.xano import (
    _auth_base_url, _auth_json, XanoAuthError, XanoCredentialsError,
)
from Pet_Finder.domain.profile_validation import identity, validate_profile, UFS

EXPECTED_BASE = "https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1"
LEGACY_BASE = EXPECTED_BASE.removesuffix(":v1")
KINDS = ("ADOTANTE", "ONG")
_CURRENT = ContextVar("profile_manual_diagnostic", default=None)
_last_request = 0.0
SAFE_PATHS = {"$.data", "$.authToken", "$.user_id"} | {
    "$.data." + key for key in ("name", "phone", "address", "city", "uf",
                               "adopter_profile.about_me", "ngo_profile.description")
} | {"$.data.adopter_profile.adoption_preferences." + key for key in
     ("species", "sizes", "age_ranges", "preferred_sex", "preferred_city", "preferred_uf", "description")}


class ManualCheckError(Exception):
    def __init__(self, code, path="$.data"):
        super().__init__(code)
        self.safe_path = path if isinstance(path, str) and path in SAFE_PATHS else "$.data"


ERROR_CODES = {
    "CONFIGURACAO_INVALIDA": "ERRO_CONFIGURACAO",
    "ARGUMENTOS_INVALIDOS": "ERRO_CONFIGURACAO",
    "MODO_SOMENTE_LEITURA": "ERRO_VALIDACAO_LOCAL",
    "LEGADO_NAO_REVERSIVEL": "ERRO_VALIDACAO_LOCAL",
    "CONTAS_NAO_DISTINTAS": "ERRO_VALIDACAO_LOCAL",
    "ALTERACAO_CONCORRENTE": "ERRO_VALIDACAO_LOCAL",
    "LOGIN_INVALIDO": "ERRO_CONTRATO_JSON",
    "TOKEN_INVALIDO": "ERRO_CONTRATO_JSON",
    "IDENTIDADE_LOGIN_AUSENTE": "ERRO_CONTRATO_JSON",
    "IDENTIDADE_DIVERGENTE": "ERRO_CONTRATO_JSON",
    "CONTRATO_PERFIL_INVALIDO": "ERRO_CONTRATO_JSON",
    "ACK_INVALIDO": "ERRO_CONTRATO_JSON",
    "DIVERGENCIA_APOS_EDICAO": "ERRO_ATUALIZACAO",
    "DIVERGENCIA_TESTE_EXTRA": "ERRO_ATUALIZACAO",
    "ISOLAMENTO_REPROVADO": "ERRO_VALIDACAO_LOCAL",
    "RESTAURACAO_CONFLITANTE": "ERRO_RESTAURACAO",
    "RESTAURACAO_NAO_CONFIRMADA": "ERRO_RESTAURACAO",
    "RESTAURACAO_NAO_OBSERVADA": "ERRO_RESTAURACAO",
    "RESTAURACAO_PENDENTE": "ERRO_RESTAURACAO",
    "RESTAURACAO_SOMENTE_CONSULTA": "ERRO_RESTAURACAO",
}

# These are static endpoint messages, never arbitrary API error text. A matching
# message is consistent with a precondition, not proof of the executed stack.
REJECTION_SIGNATURES = {
    "Parametros nao permitidos.": "PARAMETROS_NAO_PERMITIDOS",
    "Corpo JSON deve ser um objeto.": "CORPO_NAO_OBJETO",
    "Corpo JSON invalido.": "CORPO_JSON_INVALIDO",
    "Campos incompatíveis com a conta.": "CAMPOS_INCOMPATIVEIS",
    "Confira a descricao institucional.": "DESCRICAO_INVALIDA",
    "Perfil requer revisao administrativa.": "JSON_LEGADO_INVALIDO",
    "Confira os campos informados.": "CAMPOS_COMUNS_INVALIDOS",
    "Informe um telefone com DDD.": "TELEFONE_INVALIDO",
    "Informe uma UF valida.": "UF_INVALIDA",
}


@dataclass
class Diagnostic:
    read_only: bool = True
    stage: str = "CONFIGURACAO"
    account: str = "GERAL"
    operation: str = "EDICAO"
    http_status: int | None = None
    writes: dict = field(default_factory=dict)
    restorations: dict = field(default_factory=dict)
    rejection_signatures: dict = field(default_factory=dict)
    retain_pending: bool = False  # CLI only; tests/library callers do not block.
    verify_definition: bool = False
    native_rejections: set = field(default_factory=set)
    proven_prewrite: set = field(default_factory=set)
    proof_probes: dict = field(default_factory=dict)
    case_results: dict = field(default_factory=dict)

    @property
    def key(self):
        return self.account, self.operation

    def step(self, stage, account=None):
        self.stage = stage
        if account in KINDS:
            self.account = account
        self.http_status = None
        self.emit("ETAPA_INICIADA")

    def emit(self, event, *, origin=None, cause="NA", path="$.data"):
        account, operation, stage, status = origin or (
            self.account, self.operation, self.stage, self.http_status)
        write = self.writes.get((account, operation), "ESCRITA_NAO_INICIADA")
        restore = self.restorations.get((account, operation), "RESTAURACAO_NAO_NECESSARIA")
        print(f"{event} ETAPA={stage} CONTA={account} OPERACAO={operation} "
              f"HTTP={status if status is not None else 'NA'} CAUSA={cause} "
              f"CAMINHO={path} ESCRITA={write} RESTAURACAO={restore} EXECUCAO=ATUAL")

    def started(self):
        self.writes[self.key] = "ESCRITA_INICIADA"
        self.restorations[self.key] = "RESTAURACAO_PENDENTE"
        self.emit("ESCRITA_INICIADA")

    def uncertain(self):
        self.writes[self.key] = "ESCRITA_RESULTADO_INDETERMINADO"
        self.emit("ESCRITA_RESULTADO_INDETERMINADO")

    def confirmed(self):
        self.writes[self.key] = "ESCRITA_CONFIRMADA"
        self.emit("ESCRITA_CONFIRMADA")

    def report(self, error):
        # Only types, fixed codes, fixed paths and numeric status are inspected.
        # Never stringify an HTTP/service exception, its URL or its body.
        snapshot = getattr(error, "_profile_safe_diagnostic", None)
        if snapshot is None:
            status = self.http_status
            if isinstance(error, httpx.HTTPStatusError):
                status = error.response.status_code
            if type(status) is not int or not 100 <= status <= 599:
                status = None
            category, cause = "ERRO_INTERNO", "EXCECAO_NAO_CLASSIFICADA"
            path = getattr(error, "safe_path", "$.data")
            if not isinstance(path, str) or path not in SAFE_PATHS:
                path = "$.data"
            code = error.args[0] if isinstance(error, ManualCheckError) and error.args else None
            chain, current = [], error
            for _ in range(5):
                if not isinstance(current, BaseException) or any(current is item for item in chain):
                    break
                chain.append(current)
                current = current.__context__
            if isinstance(code, str) and code in ERROR_CODES:
                category, cause = ERROR_CODES[code], code
            elif isinstance(error, (KeyboardInterrupt, asyncio.CancelledError)):
                cause = "INTERRUPCAO_USUARIO"
            elif isinstance(error, getpass.GetPassWarning):
                category, cause = "ERRO_VALIDACAO_LOCAL", "TERMINAL_SEM_ENTRADA_OCULTA"
            elif isinstance(error, EOFError):
                category, cause = "ERRO_VALIDACAO_LOCAL", "ENTRADA_INDISPONIVEL"
            elif any(isinstance(item, (httpx.RequestError, TimeoutError)) for item in chain):
                category, cause = "ERRO_CONEXAO", "TRANSPORTE_OU_TIMEOUT"
            elif any(isinstance(item, json.JSONDecodeError) for item in chain):
                category, cause = "ERRO_CONTRATO_JSON", "JSON_INVALIDO"
            elif isinstance(error, XanoAuthError) and status is not None and 200 <= status < 300:
                category, cause = "ERRO_CONTRATO_JSON", "JSON_OU_CONTRATO_INVALIDO"
            elif isinstance(error, XanoCredentialsError):
                category, cause = "ERRO_AUTENTICACAO_" + self.account, "AUTENTICACAO_REJEITADA"
            elif isinstance(error, (XanoAuthError, httpx.HTTPStatusError)):
                cause = "HTTP_REJEITADO" if status is not None else "SERVICO_INDISPONIVEL"
                if self.stage == "AUTENTICACAO":
                    category = "ERRO_AUTENTICACAO_" + self.account
                elif self.stage in ("LEITURA_PERFIL", "LEITURA_PRE_ESCRITA", "ISOLAMENTO", "RECONCILIACAO_SOMENTE_LEITURA"):
                    category = "ERRO_LEITURA_PERFIL"
                else:
                    category = "ERRO_ATUALIZACAO"
            elif self.stage == "VALIDACAO_LOCAL" and isinstance(error, (KeyError, TypeError, ValueError)):
                category, cause = "ERRO_VALIDACAO_LOCAL", "ESTRUTURA_LOCAL_INVALIDA"
            if "RESTAURACAO" in self.stage:
                category = "ERRO_RESTAURACAO"
            snapshot = (category, cause, path,
                        (self.account, self.operation, self.stage, status))
            error._profile_safe_diagnostic = snapshot
        category, cause, path, origin = snapshot
        self.emit(category, origin=origin, cause=cause, path=path)

    def summary(self):
        for account in KINDS:
            for operation in ("EDICAO", "CAMPO_EXTRA"):
                if operation == "CAMPO_EXTRA" and (account, operation) not in self.writes:
                    continue
                self.account, self.operation = account, operation
                self.step("RESUMO")
                self.emit("ESTADO_FINAL")
        for (account,operation),(event,status,name) in self.case_results.items():
            self.emit("RESULTADO_"+event,cause=name,
                      origin=(account,operation,"RESUMO_CASOS",status))

    def pending(self):
        return any(state in ("RESTAURACAO_PENDENTE", "RESTAURACAO_FALHOU")
                   for state in self.restorations.values())


def configured_base():
    try:
        base = _auth_base_url().rstrip("/")
    except Exception:
        raise ManualCheckError("CONFIGURACAO_INVALIDA") from None
    if base not in (EXPECTED_BASE, LEGACY_BASE):
        raise ManualCheckError("CONFIGURACAO_INVALIDA")
    # Only the known Authentication canonical is accepted; target v1 explicitly.
    return EXPECTED_BASE + "/"


async def pace():
    global _last_request
    await asyncio.sleep(max(0, 3 - (time.monotonic() - _last_request)))
    _last_request = time.monotonic()


async def _request(method, endpoint, *, token="", payload=None, raw=False, wire_body=None):
    diag = _CURRENT.get()
    if (method, endpoint) not in {
        ("POST", "auth/login"), ("GET", "account/profile"), ("PATCH", "account/profile")
    }:
        raise ManualCheckError("CONFIGURACAO_INVALIDA")
    if diag is not None and diag.read_only and method == "PATCH":
        raise ManualCheckError("MODO_SOMENTE_LEITURA")
    if wire_body is not None and (not raw or method != "PATCH" or not isinstance(wire_body,bytes)):
        raise ManualCheckError("CONFIGURACAO_INVALIDA")
    if diag is not None and method == "PATCH":
        diag.native_rejections.discard(diag.key)
        diag.proven_prewrite.discard(diag.key)
        diag.proof_probes.pop(diag.key,None)
        diag.rejection_signatures.pop(diag.key, None)
    base = configured_base()

    async def response_seen(response):
        if diag is not None:
            diag.http_status = response.status_code
            if method == "PATCH" and response.status_code in (400, 422):
                # Read bytes in memory only; never print/store the error body.
                body = None
                try:
                    await response.aread()
                    body = response.json()
                    message = body.get("message") if isinstance(body, dict) else None
                    signature = REJECTION_SIGNATURES.get(message) if isinstance(message, str) else None
                    signature = signature or "REJEICAO_SEM_ASSINATURA_CONHECIDA"
                except (ValueError, httpx.RequestError):
                    signature = "REJEICAO_SEM_ASSINATURA_CONHECIDA"
                diag.rejection_signatures[diag.key] = (response.status_code, signature)
                if (isinstance(body, dict) and body.get("code") == "ERROR_CODE_INPUT_ERROR"
                        and signature in REJECTION_SIGNATURES.values()):
                    diag.native_rejections.add(diag.key)
                diag.emit("REJEICAO_HTTP_OBSERVADA", cause=signature)

    await pace()
    async with httpx.AsyncClient(base_url=base, timeout=15, follow_redirects=False,
                                 event_hooks={"response": [response_seen]}) as client:
        if raw:
            if wire_body is not None:
                return await client.request(method, endpoint, content=wire_body,
                                            headers={"Authorization":"Bearer " + token, "Content-Type":"application/json"})
            return await client.request(method, endpoint, json=payload,
                                        headers={"Authorization": "Bearer " + token} if token else {})
        return await _auth_json(client, method, endpoint, payload=payload, token=token)


def token_valid(token):
    return isinstance(token, str) and bool(token) and token == token.strip() and "\r" not in token and "\n" not in token


async def get_account_profile(token, user_id, kind):
    if not token_valid(token) or type(user_id) is not int or user_id <= 0 or kind not in KINDS:
        raise ManualCheckError("TOKEN_INVALIDO")
    body = await _request("GET", "account/profile", token=token)
    if validate_profile(body, kind):
        raise ManualCheckError("CONTRATO_PERFIL_INVALIDO")
    data = body["data"]
    if identity(data["id"]) != user_id:
        raise ManualCheckError("IDENTIDADE_DIVERGENTE")
    return copy.deepcopy(data)


async def update_account_profile(token, user_id, kind, payload):
    allowed = {"name", "phone", "address", "city", "uf"}
    allowed |= {"about_me", "adoption_preferences"} if kind == "ADOTANTE" else {"description"}
    if (not token_valid(token) or type(user_id) is not int or user_id <= 0 or kind not in KINDS or
            not isinstance(payload, dict) or set(payload) != allowed):
        raise ManualCheckError("LEGADO_NAO_REVERSIVEL")
    result = await _request("PATCH", "account/profile", token=token, payload=payload)
    if result != {"data": {"updated": True}} or result["data"]["updated"] is not True:
        raise ManualCheckError("ACK_INVALIDO")


def hidden(prompt):
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        return getpass.getpass(prompt)


def editable(data, kind):
    if kind not in KINDS:
        raise ManualCheckError("LEGADO_NAO_REVERSIVEL")
    result = {key: copy.deepcopy(data[key]) for key in ("name", "phone", "address", "city", "uf")}
    if kind == "ONG":
        result["description"] = data["ngo_profile"]["description"]
    else:
        result.update({key: copy.deepcopy(data["adopter_profile"][key]) for key in ("about_me", "adoption_preferences")})
    limits = {"name": 200, "phone": 11, "address": 300, "city": 120, "uf": 2}
    for key, limit in limits.items():
        value = result[key]
        if not isinstance(value, str) or not value or value != value.strip() or len(value) > limit:
            raise ManualCheckError("LEGADO_NAO_REVERSIVEL", "$.data." + key)
    if not result["phone"].isascii() or not result["phone"].isdigit() or len(result["phone"]) not in (10, 11):
        raise ManualCheckError("LEGADO_NAO_REVERSIVEL", "$.data.phone")
    if result["uf"] not in UFS - {""}:
        raise ManualCheckError("LEGADO_NAO_REVERSIVEL", "$.data.uf")
    if kind == "ADOTANTE":
        p = result["adoption_preferences"]
        for key in ("species", "sizes", "age_ranges"):
            if (not isinstance(p[key], list) or len(p[key]) > 20 or
                    any(not isinstance(v, str) or not v or v != v.strip() or len(v) > 50 for v in p[key]) or
                    len(set(p[key])) != len(p[key])):
                raise ManualCheckError("LEGADO_NAO_REVERSIVEL", "$.data.adopter_profile.adoption_preferences." + key)
        for key, limit in (("preferred_city", 120), ("preferred_uf", 2), ("description", 1000)):
            if not isinstance(p[key], str) or p[key] != p[key].strip() or len(p[key]) > limit:
                raise ManualCheckError("LEGADO_NAO_REVERSIVEL", "$.data.adopter_profile.adoption_preferences." + key)
        if p["preferred_uf"] not in UFS:
            raise ManualCheckError("LEGADO_NAO_REVERSIVEL", "$.data.adopter_profile.adoption_preferences.preferred_uf")
        if p["preferred_sex"] is not None and (not isinstance(p["preferred_sex"], str) or len(p["preferred_sex"]) > 50):
            raise ManualCheckError("LEGADO_NAO_REVERSIVEL", "$.data.adopter_profile.adoption_preferences.preferred_sex")
    field_name, limit = ("about_me", 1000) if kind == "ADOTANTE" else ("description", 2000)
    value = result[field_name]
    path = "$.data." + ("adopter_profile." if kind == "ADOTANTE" else "ngo_profile.") + field_name
    if not isinstance(value, str) or value != value.strip() or len(value) > limit or (kind == "ONG" and not value):
        raise ManualCheckError("LEGADO_NAO_REVERSIVEL", path)
    return result


def temporary(original, kind):
    result = copy.deepcopy(original)
    field_name = "about_me" if kind == "ADOTANTE" else "description"
    limit = 1000 if kind == "ADOTANTE" else 2000
    value = result[field_name]
    if not isinstance(value, str) or value != value.strip():
        raise ManualCheckError("LEGADO_NAO_REVERSIVEL")
    marker = " [validacao temporaria]"
    result[field_name] = value + marker if value and len(value) + len(marker) <= limit else "Validacao temporaria Pet Finder."
    return result, field_name


async def login(kind):
    if kind not in KINDS:
        raise ManualCheckError("LEGADO_NAO_REVERSIVEL")
    diag = _CURRENT.get()
    if diag is not None:
        diag.step("CONFIGURACAO", kind)
    configured_base()  # Before any credential prompt.
    if diag is not None:
        diag.step("CREDENCIAIS", kind)
    email = password = ""
    try:
        email, password = hidden(kind + " e-mail (oculto): "), hidden(kind + " senha (oculta): ")
        if diag is not None:
            diag.step("AUTENTICACAO", kind)
        if not email.strip() or not password:
            raise XanoCredentialsError("Credenciais ausentes.")
        body = await _request("POST", "auth/login", payload={"email": email.strip().lower(), "password": password})
        token = body.get("authToken")
        if not token_valid(token):
            raise ManualCheckError("LOGIN_INVALIDO", "$.authToken")
        user_id = identity(body.get("user_id"))
        if not user_id:
            raise ManualCheckError("IDENTIDADE_LOGIN_AUSENTE", "$.user_id")
        if diag is not None:
            diag.emit("AUTENTICACAO_CONFIRMADA")
            diag.step("LEITURA_PERFIL", kind)
        data = await get_account_profile(token, user_id, kind)
        if not isinstance(data.get("email"), str) or data["email"].casefold() != email.strip().casefold():
            raise ManualCheckError("IDENTIDADE_DIVERGENTE")
        if diag is not None:
            diag.emit("PERFIL_E_IDENTIDADE_CONFIRMADOS")
        return token, user_id, data
    finally:
        password = email = ""


async def _restore(kind, token, user_id, original, expected, payload, confirm, diag, *, uncertain):
    consultation_only = False
    restoration_attempted = False
    while True:
        try:
            diag.step("RESTAURACAO_LEITURA", kind)
            current = await get_account_profile(token, user_id, kind)
            if current == original:
                diag.emit("DADOS_OBSERVADOS_IGUAIS_AOS_ORIGINAIS")
            if diag.key in diag.proven_prewrite and current != original:
                raise ManualCheckError("RESTAURACAO_CONFLITANTE")
            if current not in (original, expected):
                raise ManualCheckError("RESTAURACAO_CONFLITANTE")
            if uncertain and current == original:
                # An unchanged snapshot does not rule out a late initial commit.
                rejection = diag.rejection_signatures.get(diag.key)
                if rejection is not None:
                    status, signature = rejection
                    diag.emit("REJEICAO_PRE_ESCRITA_NAO_COMPROVADA", cause=signature,
                              origin=(kind, diag.operation, "ATUALIZACAO_REJEITADA", status))
                raise ManualCheckError("RESTAURACAO_NAO_OBSERVADA")
            if current != original:
                diag.confirmed()  # Our exact intended change is now observable.
                if consultation_only:
                    raise ManualCheckError("RESTAURACAO_SOMENTE_CONSULTA")
                diag.step("RESTAURACAO_ATUALIZACAO")
                restoration_attempted = True
                await update_account_profile(token, user_id, kind, payload)
            diag.step("RESTAURACAO_CONFERENCIA")
            if await get_account_profile(token, user_id, kind) != original:
                raise ManualCheckError("RESTAURACAO_NAO_CONFIRMADA")
            state = "RESTAURACAO_CONFIRMADA" if restoration_attempted else "RESTAURACAO_NAO_NECESSARIA"
            diag.restorations[diag.key] = state
            diag.emit("RESTAURACAO_CONFIRMADA" if restoration_attempted else "ORIGINAIS_CONFIRMADOS_SEM_RESTAURACAO")
            return
        except BaseException as error:
            diag.restorations[diag.key] = "RESTAURACAO_FALHOU"
            diag.report(error)
            diag.restorations[diag.key] = "RESTAURACAO_PENDENTE"
            diag.emit("RESTAURACAO_NAO_CONFIRMADA", cause="ORIGINAIS_SOMENTE_EM_MEMORIA")
            diag.emit("RESTAURACAO_PENDENTE")
            if isinstance(error, (KeyboardInterrupt, asyncio.CancelledError)):
                raise
            diag.step("CONFIRMACAO_RESTAURACAO")
            answer = confirm("Nao fechar o terminal. CONSULTAR faz apenas GET; TENTAR RESTAURAR permite PATCH dos originais (oculto): ")
            if answer not in ("CONSULTAR", "TENTAR RESTAURAR"):
                raise ManualCheckError("RESTAURACAO_PENDENTE") from None
            consultation_only = answer == "CONSULTAR"
            # Retries happen only after this explicit local confirmation.


async def _check_account(kind, token, user_id, original, confirm, diag):
    if kind not in KINDS:
        raise ManualCheckError("LEGADO_NAO_REVERSIVEL")
    if diag.read_only:
        raise ManualCheckError("MODO_SOMENTE_LEITURA")
    diag.account, diag.operation = kind, "EDICAO"
    diag.step("VALIDACAO_LOCAL")
    payload = editable(original, kind)
    changed, field_name = temporary(payload, kind)
    expected = copy.deepcopy(original)
    expected["adopter_profile" if kind == "ADOTANTE" else "ngo_profile"][field_name] = changed[field_name]
    diag.step("CONFIRMACAO_ESCRITA")
    if confirm("Autoriza alterar e restaurar somente a apresentacao? Digite ALTERAR E RESTAURAR (oculto): ") != "ALTERAR E RESTAURAR":
        diag.emit("CANCELADO_SEM_ESCRITA")
        return False
    diag.step("LEITURA_PRE_ESCRITA")
    if await get_account_profile(token, user_id, kind) != original:
        raise ManualCheckError("ALTERACAO_CONCORRENTE")
    uncertain = True
    try:
        diag.step("ATUALIZACAO")
        diag.started()  # Conservative: a client exception may follow a committed write.
        await update_account_profile(token, user_id, kind, changed)
        uncertain = False
        diag.step("CONFERENCIA_ATUALIZACAO")
        if await get_account_profile(token, user_id, kind) != expected:
            raise ManualCheckError("DIVERGENCIA_APOS_EDICAO")
        diag.confirmed()
        diag.emit("EDICAO_E_ISOLAMENTO_DE_CAMPOS_APROVADOS")
    except BaseException as error:
        diag.uncertain()
        diag.report(error)  # Preserve the original failed stage before restoration.
        if diag.verify_definition and diag.key in diag.native_rejections:
            if await asyncio.to_thread(published_precondition_matches, diag.rejection_signatures[diag.key][1]):
                uncertain = False
                diag.proven_prewrite.add(diag.key)
                diag.writes[diag.key] = "ESCRITA_REJEITADA"
                diag.emit("REJEICAO_PRE_ESCRITA_COMPROVADA")
        raise
    finally:
        await _restore(kind, token, user_id, original, expected, payload, confirm, diag, uncertain=uncertain)
    diag.operation = "CAMPO_EXTRA"
    diag.step("CONFIRMACAO_CAMPO_EXTRA")
    if confirm("Autoriza owner_id=0 sintetico sem alterar identidade? Digite TESTAR EXTRA (oculto): ") != "TESTAR EXTRA":
        diag.emit("TESTE_EXTRA_PENDENTE")
        return False
    diag.step("LEITURA_PRE_ESCRITA")
    if await get_account_profile(token, user_id, kind) != original:
        raise ManualCheckError("ALTERACAO_CONCORRENTE")
    uncertain = True
    try:
        diag.step("TESTE_CAMPO_EXTRA")
        diag.started()
        response = await _request("PATCH", "account/profile", token=token,
                                  payload={**payload, "owner_id": 0}, raw=True)
        if response.status_code not in (200, 400, 422):
            response.raise_for_status()
            raise ManualCheckError("ACK_INVALIDO")
        uncertain = False
        rejected = response.status_code in (400, 422)
        if not rejected:
            ack = response.json()
            if ack != {"data": {"updated": True}} or ack["data"]["updated"] is not True:
                raise ManualCheckError("ACK_INVALIDO")
        diag.step("CONFERENCIA_CAMPO_EXTRA")
        if await get_account_profile(token, user_id, kind) != original:
            raise ManualCheckError("DIVERGENCIA_TESTE_EXTRA")
        diag.writes[diag.key] = "ESCRITA_REJEITADA" if rejected else "ESCRITA_CONFIRMADA"
        diag.restorations[diag.key] = "RESTAURACAO_NAO_NECESSARIA"
        diag.emit("CAMPO_EXTRA_REJEITADO" if rejected else "CAMPO_EXTRA_NAO_REJEITADO_OU_INCONCLUSIVO",
                  origin=(kind, "CAMPO_EXTRA", "TESTE_CAMPO_EXTRA", response.status_code))
        return rejected
    except BaseException as error:
        diag.uncertain()
        diag.report(error)
        # Original payload only: never invent a different supposed original.
        await _restore(kind, token, user_id, original, original, payload, confirm, diag, uncertain=uncertain)
        raise


async def check_account(kind, token, user_id, original, confirm=hidden):
    existing = _CURRENT.get()
    diag = existing or Diagnostic(read_only=False)
    context = _CURRENT.set(diag)
    try:
        return await _check_account(kind, token, user_id, original, confirm, diag)
    finally:
        _CURRENT.reset(context)


def published_precondition_matches(signature):
    """Opt-in administrative read, no records. Fail closed on any mismatch/error."""
    if signature not in REJECTION_SIGNATURES.values():
        return False
    try:
        from scripts.inspect_batch_bc import client
        from scripts.publish_profile_batch_a import optional_source_signature
        with client() as admin:
            response = admin.get("workspace/151970/apigroup/434180/api/4138794",
                                 params={"branch": "v1", "include_xanoscript": "true", "include_draft": "false"})
            response.raise_for_status()
            definition = response.json()
        source = definition["xanoscript"]["value"]
        expected = (Path(__file__).resolve().parents[1] / "xano/api/authentication/account/profile_PATCH.xs").read_text(encoding="utf-8")
        declared = {item["name"]:item for item in definition.get("input", [])}
        for name, type_name in (("about_me","text"),("description","text"),("adoption_preferences","json")):
            item = declared.get(name, {})
            if (item.get("nullable") is not True or item.get("default", "") is not None
                    or item.get("required") is not False or item.get("type") != type_name):
                return False
        message = next(text for text, code in REJECTION_SIGNATURES.items() if code == signature)
        return (definition.get("id") == 4138794 and definition.get("verb") == "PATCH"
                and optional_source_signature(source) == optional_source_signature(expected)
                and source.count("db.patch user") == 1
                and source.count('error = "' + message + '"') == 1
                and source.index('error = "' + message + '"') < source.index("db.patch user"))
    except Exception:
        return False


async def check_extra_fields(sessions, diag, confirm=None):
    """Original-value control and negative cases; no temporary presentation edit."""
    if diag.read_only:
        raise ManualCheckError("MODO_SOMENTE_LEITURA")
    if not diag.verify_definition:
        raise ManualCheckError("CONFIGURACAO_INVALIDA")
    confirm = confirm or hidden
    passed = True
    names=("CONTROLE_LEGITIMO","OWNER_ID","CHAVE_DESCONHECIDA","ARRAY","NULO","TEXTO","NUMERO")
    for kind,_,_,_ in sessions:
        for name in names:
            diag.case_results[(kind,"CAMPO_EXTRA_"+name)]=("CASO_NAO_EXECUTADO",None,name)
    for kind, token, user_id, original in sessions:
        payload = editable(original,kind)
        cases = (("CONTROLE_LEGITIMO",payload,None),
                 ("OWNER_ID",{**payload,"owner_id":0},True),
                 ("CHAVE_DESCONHECIDA",{**payload,"unexpected_profile_field":True},True),
                 ("ARRAY",[],False),("NULO",None,False),
                 ("TEXTO","synthetic",False),("NUMERO",0,False))
        for name, body, needs_guard in cases:
            diag.account,diag.operation = kind,"CAMPO_EXTRA_"+name
            positive=needs_guard is None
            diag.step("CONFIRMACAO_CASO")
            diag.emit("CASO_PREPARADO",cause=name)
            if confirm("Este PATCH pode gravar o registro, inclusive com os valores originais. Para este caso digite VALIDAR CASO (oculto): ") != "VALIDAR CASO":
                diag.emit("CASO_NAO_AUTORIZADO",cause=name)
                diag.case_results[diag.key]=("CASO_NAO_AUTORIZADO",None,name)
                passed = False
                continue
            for other_kind,other_token,other_id,other_original in sessions:
                if await get_account_profile(other_token,other_id,other_kind) != other_original:
                    raise ManualCheckError("ALTERACAO_CONCORRENTE")
            try:
                diag.step("TESTE_CAMPO_EXTRA",kind)
                diag.started()
                diag.case_results[diag.key]=("CASO_EM_ANDAMENTO",None,name)
                response = await _request("PATCH","account/profile",token=token,raw=True,
                                          wire_body=json.dumps(body,ensure_ascii=False).encode("utf-8"))
                status = response.status_code
                if status not in (200,400,422):
                    response.raise_for_status()
                    raise ManualCheckError("ACK_INVALIDO")
                if status == 200:
                    ack = response.json()
                    if ack != {"data":{"updated":True}} or ack["data"]["updated"] is not True:
                        raise ManualCheckError("ACK_INVALIDO")
                diag.step("CONFERENCIA_E_ISOLAMENTO")
                for other_kind,other_token,other_id,other_original in sessions:
                    if await get_account_profile(other_token,other_id,other_kind) != other_original:
                        raise ManualCheckError("ISOLAMENTO_REPROVADO")
                rejected = status in (400,422)
                guard = (diag.rejection_signatures.get(diag.key,(None,None))[1] == "PARAMETROS_NAO_PERMITIDOS"
                         and diag.key in diag.native_rejections)
                if rejected:
                    # For scalar/array/null payloads the verified object guard
                    # makes db.patch unreachable even if native input validation
                    # rejects first. Unknown-key objects require its exact error.
                    cached=diag.rejection_signatures.get(diag.key,(None,None))[1]
                    if positive:
                        probe=cached if diag.key in diag.native_rejections and cached in REJECTION_SIGNATURES.values() else None
                    else:
                        probe = "PARAMETROS_NAO_PERMITIDOS" if needs_guard and guard else "CORPO_NAO_OBJETO" if not needs_guard else None
                    if probe:
                        diag.proof_probes[diag.key]=probe
                    proven = bool(probe) and await asyncio.to_thread(published_precondition_matches,probe)
                    if not proven:
                        diag.uncertain()
                        diag.case_results[diag.key]=("CASO_INCONCLUSIVO",status,name)
                        diag.emit("CASO_REPROVADO_OU_INCONCLUSIVO",cause=name,
                                  origin=(kind,diag.operation,"TESTE_CAMPO_EXTRA",status))
                        return False
                approved = (status==200) if positive else rejected
                diag.writes[diag.key] = "ESCRITA_REJEITADA" if rejected else "ESCRITA_CONFIRMADA"
                diag.restorations[diag.key] = "RESTAURACAO_NAO_NECESSARIA"
                origin=(kind,diag.operation,"TESTE_CAMPO_EXTRA",status)
                diag.case_results[diag.key]=("CASO_APROVADO" if approved else "CASO_REPROVADO",status,name)
                diag.emit("CASO_APROVADO" if approved else "CASO_REPROVADO_OU_INCONCLUSIVO",cause=name,origin=origin)
                diag.emit("ORIGINAIS_E_ISOLAMENTO_OBSERVADOS",cause=name,origin=origin)
                passed = approved and passed
                if positive and not approved:
                    return False
            except BaseException as error:
                diag.uncertain()
                diag.emit("CASO_INTERROMPIDO",cause=name)
                diag.case_results[diag.key]=("CASO_INTERROMPIDO",diag.http_status,name)
                diag.report(error)
                # No known changed state was requested. A divergence is not ours
                # to overwrite. main retains both originals for manual recovery.
                raise
    return passed


async def main(read_only=True, *, diagnostic=None, extras_only=False):
    diag = diagnostic or Diagnostic(read_only=read_only)
    diag.read_only = read_only
    context = _CURRENT.set(diag)
    sessions = []
    print("ESTADOS_DA_EXECUCAO_ATUAL; leitura nao determina escritas de execucoes anteriores.")
    try:
        diag.step("CONFIGURACAO")
        configured_base()
        diag.emit("CONFIGURACAO_VALIDADA_V1")
        for kind in KINDS:
            sessions.append((kind, *await login(kind)))
        diag.step("COMPARACAO_CONTAS")
        if sessions[0][2] == sessions[1][2]:
            raise ManualCheckError("CONTAS_NAO_DISTINTAS")
        for kind, _, _, data in sessions:
            diag.account, diag.operation = kind, "EDICAO"
            diag.step("VALIDACAO_LOCAL")
            temporary(editable(data, kind), kind)
            diag.emit("VALIDACAO_LOCAL_APROVADA")
        if read_only:
            print("DIAGNOSTICO_SOMENTE_LEITURA_CONCLUIDO; PATCH_NAO_EXECUTADO_NESTA_EXECUCAO.")
            return True
        if extras_only:
            passed = await check_extra_fields(sessions,diag)
            print("MATRIZ_CAMPOS_EXTRAS_APROVADA" if passed else "MATRIZ_CAMPOS_EXTRAS_PENDENTE_OU_REPROVADA")
            return passed
        passed = True
        for kind, token, user_id, original in sessions:
            passed = await check_account(kind, token, user_id, original) and passed
            for other_kind, other_token, other_id, other_original in sessions:
                diag.operation = "EDICAO"
                diag.step("ISOLAMENTO", other_kind)
                if await get_account_profile(other_token, other_id, other_kind) != other_original:
                    raise ManualCheckError("ISOLAMENTO_REPROVADO")
        print("MATRIZ_APROVADA" if passed else "MATRIZ_PENDENTE_OU_REPROVADA")
        return passed
    except BaseException as error:
        diag.report(error)
        return False
    finally:
        diag.summary()
        if diag.pending():
            print("ENCERRAMENTO_NAO_SEGURO; ORIGINAIS_EM_MEMORIA; nao reiniciar o teste.")
            if diag.retain_pending:
                await preserve_pending(sessions, diag)
        else:
            print("ENCERRAMENTO_SEGURO_DA_EXECUCAO_ATUAL; nao reconcilia execucoes anteriores.")
        sessions.clear()
        _CURRENT.reset(context)


async def preserve_pending(sessions, diag):
    """Keep snapshots in this process; no PATCH and no automatic HTTP retries."""
    while diag.pending():
        try:
            answer = hidden("Originais retidos. CONSULTAR: somente GET; ENCERRAR COM PENDENCIA: perde os originais sem comprovar recuperacao (oculto): ")
        except (EOFError, KeyboardInterrupt, getpass.GetPassWarning):
            print("PENDENCIA_PRESERVADA_EM_MEMORIA; entrada indisponivel; nenhum HTTP executado.")
            # Do not silently destroy the only snapshots on EOF/cancellation.
            await asyncio.Event().wait()
            return
        if answer == "ENCERRAR COM PENDENCIA":
            print("ENCERRAMENTO_MANUAL_COM_PENDENCIA; RECUPERACAO_NAO_COMPROVADA.")
            return
        if answer != "CONSULTAR":
            print("OPCAO_NAO_RECONHECIDA; ORIGINAIS_PRESERVADOS; nenhum HTTP executado.")
            continue
        for kind, token, user_id, original in sessions:
            if not any(key[0] == kind and state in ("RESTAURACAO_PENDENTE", "RESTAURACAO_FALHOU")
                       for key, state in diag.restorations.items()):
                continue
            try:
                diag.operation = next(key[1] for key,state in diag.restorations.items()
                                      if key[0]==kind and state in ("RESTAURACAO_PENDENTE","RESTAURACAO_FALHOU"))
                diag.step("RECONCILIACAO_SOMENTE_LEITURA", kind)
                current = await get_account_profile(token, user_id, kind)
                diag.emit("ORIGINAIS_OBSERVADOS_RECUPERACAO_PENDENTE" if current == original
                          else "DIVERGENCIA_OBSERVADA_RECUPERACAO_PENDENTE")
                if current == original and diag.verify_definition:
                    keys=[key for key,state in diag.restorations.items()
                          if key[0]==kind and state in ("RESTAURACAO_PENDENTE","RESTAURACAO_FALHOU")]
                    for key in keys:
                        probe=diag.proof_probes.get(key)
                        if probe and await asyncio.to_thread(published_precondition_matches,probe):
                            isolated=True
                            for other_kind,other_token,other_id,other_original in sessions:
                                if await get_account_profile(other_token,other_id,other_kind)!=other_original:
                                    isolated=False
                            if isolated:
                                diag.operation=key[1]
                                diag.writes[key]="ESCRITA_REJEITADA"
                                diag.restorations[key]="RESTAURACAO_NAO_NECESSARIA"
                                diag.emit("REJEICAO_PRE_ESCRITA_COMPROVADA")
                                diag.emit("ORIGINAIS_CONFIRMADOS_SEM_RESTAURACAO")
            except Exception as error:
                diag.report(error)
    print("ENCERRAMENTO_SEGURO_DA_EXECUCAO_ATUAL; rejeicao comprovada e originais observados.")


class SafeArgumentParser(argparse.ArgumentParser):
    def error(self, message):
        raise ManualCheckError("ARGUMENTOS_INVALIDOS")


def cli():
    diag = Diagnostic(retain_pending=True)
    try:
        parser = SafeArgumentParser(description=__doc__)
        modes = parser.add_mutually_exclusive_group()
        modes.add_argument("--read-only", action="store_true", help="Login, GET e validacao local; sem PATCH (padrao).")
        modes.add_argument("--edit", action="store_true", help="Teste reversivel somente mediante autorizacao e confirmacoes locais.")
        modes.add_argument("--extra-fields", action="store_true", help="Controle com originais e campos extras/tipos; confirmacao por PATCH; sem edicao temporaria.")
        parser.add_argument("--verify-definition", action="store_true", help="Permite leitura administrativa da definicao para comprovar rejeicoes conhecidas; sem escrita administrativa.")
        diag.stage = "ARGUMENTOS"
        args = parser.parse_args()
        if args.extra_fields and not args.verify_definition:
            raise ManualCheckError("CONFIGURACAO_INVALIDA")
        diag.verify_definition = args.verify_definition
        return 0 if asyncio.run(main(read_only=not (args.edit or args.extra_fields), diagnostic=diag,
                                    extras_only=args.extra_fields)) else 1
    except Exception as error:
        diag.report(error)
        return 1
    except KeyboardInterrupt as error:
        diag.report(error)
        return 130


if __name__ == "__main__":
    sys.exit(cli())
