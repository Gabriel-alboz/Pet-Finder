"""Synthetic failures only; never contacts Xano or asks for real credentials."""
import contextlib
import copy
import getpass
import io
import json
import os
import runpy
import sys
import unittest
from unittest.mock import AsyncMock, patch
import httpx
from scripts import validate_profile_edit_manual as manual
from test_profile_edit_manual import profile

SECRET = "SYNTHETIC_SECRET_NEVER_PRINT"
HEADERS = {"content-type": "application/json"}


def profiles():
    a, n = profile("ADOTANTE"), profile("ONG")
    a.update(id=1, email="adopter@example.test")
    n.update(id=2, email="ngo@example.test")
    return a, n


class ManualDiagnosticTests(unittest.IsolatedAsyncioTestCase):
    async def test_known_completed_operation_without_restore_does_not_claim_restoration(self):
        diag = manual.Diagnostic(read_only=False, account="ONG")
        original = profile()
        with patch.object(manual, "get_account_profile", AsyncMock(return_value=original)), patch.object(manual, "update_account_profile", AsyncMock()) as update, contextlib.redirect_stdout(io.StringIO()) as output:
            await manual._restore("ONG", SECRET, 1, original, original, {}, lambda _: "", diag, uncertain=False)
        update.assert_not_awaited()
        self.assertEqual(diag.restorations[diag.key], "RESTAURACAO_NAO_NECESSARIA")
        self.assertIn("ORIGINAIS_CONFIRMADOS_SEM_RESTAURACAO", output.getvalue())
        self.assertNotIn("RESTAURACAO_CONFIRMADA", output.getvalue())

    async def test_fixed_rejection_signature_is_sanitized_without_claiming_prewrite_proof(self):
        diag = manual.Diagnostic(read_only=False, account="ONG", stage="ATUALIZACAO")
        context = manual._CURRENT.set(diag)
        try:
            for message, expected in [("Campos incompatíveis com a conta.", "CAMPOS_INCOMPATIVEIS"), (SECRET, "REJEICAO_SEM_ASSINATURA_CONHECIDA")]:
                with patch.dict(os.environ, XANO_API_BASE_URL=manual.EXPECTED_BASE), self.network(lambda _: httpx.Response(400, json={"message": message, "private": SECRET})), patch.object(manual, "pace", AsyncMock()), contextlib.redirect_stdout(io.StringIO()) as output:
                    with self.assertRaises(Exception):
                        await manual._request("PATCH", "account/profile", token=SECRET, payload={})
                self.assertEqual(diag.rejection_signatures[diag.key], (400, expected))
                self.assertIn(expected, output.getvalue())
                self.assertNotIn(SECRET, output.getvalue())
                self.assertNotIn("ESCRITA_REJEITADA", output.getvalue())
        finally:
            manual._CURRENT.reset(context)

    async def test_unchanged_rejected_patch_has_observation_but_no_restoration_proof(self):
        diag = manual.Diagnostic(read_only=False, account="ONG")
        diag.writes[diag.key] = "ESCRITA_RESULTADO_INDETERMINADO"
        diag.rejection_signatures[diag.key] = (400, "CAMPOS_INCOMPATIVEIS")
        original = profile()
        with patch.object(manual, "get_account_profile", AsyncMock(return_value=original)), patch.object(manual, "update_account_profile", AsyncMock()) as update, contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(manual.ManualCheckError):
                await manual._restore("ONG", SECRET, 1, original, original, {}, lambda _: "", diag, uncertain=True)
        update.assert_not_awaited()
        self.assertIn("DADOS_OBSERVADOS_IGUAIS_AOS_ORIGINAIS", output.getvalue())
        self.assertIn("REJEICAO_PRE_ESCRITA_NAO_COMPROVADA", output.getvalue())
        self.assertNotIn("RESTAURACAO_CONFIRMADA", output.getvalue())

    async def test_consultation_retry_never_patches_even_if_change_becomes_visible(self):
        original = profile()
        _, changed = self.expected_change(original)
        diag = manual.Diagnostic(read_only=False, account="ONG")
        answers = iter(["CONSULTAR", ""])
        with patch.object(manual, "get_account_profile", AsyncMock(side_effect=[original, changed])) as read, patch.object(manual, "update_account_profile", AsyncMock()) as update, contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(manual.ManualCheckError):
                await manual._restore("ONG", SECRET, 1, original, changed, manual.editable(original, "ONG"), lambda _: next(answers), diag, uncertain=True)
        self.assertEqual(read.await_count, 2)
        update.assert_not_awaited()
        self.assertIn("RESTAURACAO_SOMENTE_CONSULTA", output.getvalue())
        self.assertNotIn("RESTAURACAO_CONFIRMADA", output.getvalue())

    def test_payloads_only_have_role_specific_flat_fields(self):
        for kind in ("ADOTANTE", "ONG"):
            payload = manual.editable(profile(kind), kind)
            self.assertEqual(set(payload), {"name", "phone", "address", "city", "uf"} | ({"description"} if kind == "ONG" else {"about_me", "adoption_preferences"}))
            self.assertNotIn("ngo_profile", payload)
            self.assertNotIn("owner_id", payload)

    def test_published_preconditions_precede_single_authenticated_write(self):
        from pathlib import Path
        source = Path("xano/api/authentication/account/profile_PATCH.xs").read_text(encoding="utf-8")
        self.assertEqual(source.count("db.patch user"), 1)
        self.assertLess(source.rindex("precondition ("), source.index("db.patch user"))
        self.assertIn('field_value = $auth.id', source[source.index("db.patch user"):])
        self.assertNotIn("owner_id", source)

    def network(self, handler):
        real_client = httpx.AsyncClient
        def factory(**kwargs):
            self.assertFalse(kwargs["follow_redirects"])
            self.assertEqual(kwargs["base_url"], manual.EXPECTED_BASE + "/")
            return real_client(transport=httpx.MockTransport(handler), **kwargs)
        return patch.object(manual.httpx, "AsyncClient", factory)

    def handler(self, *, auth_failure=None, get_failure=None, auth_body=None, get_body=None):
        a, n = profiles()
        def respond(request):
            self.assertIn(request.method, {"GET", "POST"})
            self.assertNotIn("auth/me", request.url.path)
            if request.method == "POST":
                kind = "ADOTANTE" if json.loads(request.content)["email"] == a["email"] else "ONG"
                if auth_failure == kind:
                    return httpx.Response(401, json={"private": SECRET})
                body = auth_body if auth_body is not None else {"authToken": SECRET + ("A" if kind == "ADOTANTE" else "N"), "user_id": 1 if kind == "ADOTANTE" else 2}
                return httpx.Response(200, json=body)
            if get_failure:
                return httpx.Response(get_failure, json={"private": SECRET})
            if get_body is not None:
                return httpx.Response(200, json=get_body)
            value = a if request.headers["authorization"].endswith("A") else n
            return httpx.Response(200, json={"data": value})
        return respond

    async def diagnosis(self, handler, *, read_only=True):
        diag, output = manual.Diagnostic(read_only=read_only), io.StringIO()
        with patch.dict(os.environ, XANO_API_BASE_URL=manual.EXPECTED_BASE), self.network(handler), patch.object(manual, "pace", AsyncMock()), patch.object(manual, "hidden", side_effect=["adopter@example.test", SECRET, "ngo@example.test", SECRET]), contextlib.redirect_stdout(output):
            result = await manual.main(read_only, diagnostic=diag)
        self.assertNotIn(SECRET, output.getvalue())
        self.assertNotIn("adopter@example.test", output.getvalue())
        self.assertNotIn("ngo@example.test", output.getvalue())
        return result, diag, output.getvalue()

    def test_import_remains_noninteractive_and_network_free(self):
        with patch("getpass.getpass", side_effect=AssertionError()), patch("httpx.AsyncClient", side_effect=AssertionError()), patch("asyncio.run", side_effect=AssertionError()), contextlib.redirect_stdout(io.StringIO()) as output:
            runpy.run_path("scripts/validate_profile_edit_manual.py")
        self.assertEqual(output.getvalue(), "")

    async def test_bad_configuration_fails_before_prompts_and_http(self):
        for base in ("", "http://untrusted.example.test", "https://untrusted.example.test?secret=" + SECRET):
            with patch.dict(os.environ, XANO_API_BASE_URL=base), patch.object(manual, "hidden", side_effect=AssertionError()), patch("httpx.AsyncClient", side_effect=AssertionError()), contextlib.redirect_stdout(io.StringIO()) as output:
                result = await manual.main()
            self.assertFalse(result)
            self.assertIn("ERRO_CONFIGURACAO ETAPA=CONFIGURACAO", output.getvalue())
            self.assertIn("ESCRITA_NAO_INICIADA", output.getvalue())
            self.assertNotIn(SECRET, output.getvalue())

    def test_known_implicit_branch_is_explicit_without_mutating_environment(self):
        with patch.dict(os.environ, XANO_API_BASE_URL=manual.LEGACY_BASE):
            self.assertEqual(manual.configured_base(), manual.EXPECTED_BASE + "/")
            self.assertEqual(os.environ["XANO_API_BASE_URL"], manual.LEGACY_BASE)

    async def test_default_mode_only_authenticates_reads_and_validates_locally(self):
        requests = []
        base = self.handler()
        def handler(request):
            requests.append((request.method, request.url.path))
            return base(request)
        result, diag, output = await self.diagnosis(handler)
        self.assertTrue(result)
        self.assertEqual([method for method, _ in requests], ["POST", "GET", "POST", "GET"])
        self.assertEqual(diag.writes, {})
        self.assertIn("DIAGNOSTICO_SOMENTE_LEITURA_CONCLUIDO", output)

    async def test_read_only_transport_refuses_even_direct_patch(self):
        diag = manual.Diagnostic(read_only=True)
        context = manual._CURRENT.set(diag)
        try:
            with patch("httpx.AsyncClient", side_effect=AssertionError()):
                with self.assertRaises(manual.ManualCheckError):
                    await manual._request("PATCH", "account/profile", token=SECRET)
        finally:
            manual._CURRENT.reset(context)

    async def test_each_account_auth_failure_has_account_stage_and_status(self):
        for kind in manual.KINDS:
            result, _, output = await self.diagnosis(self.handler(auth_failure=kind))
            self.assertFalse(result)
            self.assertIn("ERRO_AUTENTICACAO_" + kind + " ETAPA=AUTENTICACAO CONTA=" + kind, output)
            self.assertIn("HTTP=401", output)

    async def test_connect_error_is_not_reported_as_bad_credentials(self):
        def handler(request):
            raise httpx.ConnectError(SECRET, request=request)
        result, _, output = await self.diagnosis(handler)
        self.assertFalse(result)
        self.assertIn("ERRO_CONEXAO ETAPA=AUTENTICACAO CONTA=ADOTANTE", output)
        self.assertIn("HTTP=NA", output)

    async def test_login_contract_failure_has_success_http_but_json_category(self):
        for body in ({"authToken": SECRET}, {"authToken": "", "user_id": 1}, [SECRET]):
            result, _, output = await self.diagnosis(self.handler(auth_body=body))
            self.assertFalse(result)
            self.assertIn("ERRO_CONTRATO_JSON ETAPA=AUTENTICACAO", output)
            self.assertIn("HTTP=200", output)

    async def test_malformed_json_is_sanitized(self):
        result, _, output = await self.diagnosis(lambda request: httpx.Response(200, content=SECRET, headers=HEADERS))
        self.assertFalse(result)
        self.assertIn("ERRO_CONTRATO_JSON", output)
        self.assertIn("HTTP=200", output)

    async def test_http_profile_read_failure_has_its_own_stage(self):
        result, _, output = await self.diagnosis(self.handler(get_failure=403))
        self.assertFalse(result)
        self.assertIn("ERRO_LEITURA_PERFIL ETAPA=LEITURA_PERFIL CONTA=ADOTANTE", output)
        self.assertIn("HTTP=403", output)

    async def test_profile_contract_and_owner_mismatch_are_rejected(self):
        a, _ = profiles()
        for body in ({"data": {"private": SECRET}}, {"data": {**a, "id": 99}}):
            result, _, output = await self.diagnosis(self.handler(get_body=body))
            self.assertFalse(result)
            self.assertIn("ERRO_CONTRATO_JSON ETAPA=LEITURA_PERFIL", output)

    async def test_redirect_is_not_followed_and_url_not_printed(self):
        calls = []
        def handler(request):
            calls.append(request)
            return httpx.Response(302, headers={"location": "https://untrusted.example.test/" + SECRET})
        result, _, output = await self.diagnosis(handler)
        self.assertFalse(result)
        self.assertEqual(len(calls), 1)
        self.assertIn("HTTP=302", output)
        self.assertNotIn("untrusted", output)

    async def test_local_preflight_identifies_field_without_value_or_patch(self):
        a, n = profiles()
        a["address"] = ""
        diag = manual.Diagnostic()
        with patch.dict(os.environ, XANO_API_BASE_URL=manual.EXPECTED_BASE), patch.object(manual, "login", AsyncMock(side_effect=[(SECRET, 1, a), (SECRET, 2, n)])), patch.object(manual, "update_account_profile", AsyncMock()) as update, contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertFalse(await manual.main(diagnostic=diag))
        update.assert_not_awaited()
        self.assertIn("ERRO_VALIDACAO_LOCAL ETAPA=VALIDACAO_LOCAL CONTA=ADOTANTE", output.getvalue())
        self.assertIn("CAMINHO=$.data.address", output.getvalue())
        self.assertEqual(diag.writes, {})

    async def test_empty_ngo_description_is_blocked_before_irreversible_restore(self):
        original = profile()
        original["ngo_profile"]["description"] = ""
        with patch.object(manual, "update_account_profile", AsyncMock()) as update, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(manual.ManualCheckError):
                await manual.check_account("ONG", SECRET, 1, original, confirm=lambda _: "ALTERAR E RESTAURAR")
        update.assert_not_awaited()

    async def test_hidden_input_warning_never_falls_back_to_echo(self):
        with patch.dict(os.environ, XANO_API_BASE_URL=manual.EXPECTED_BASE), patch("getpass.getpass", side_effect=getpass.GetPassWarning(SECRET)), patch("httpx.AsyncClient", side_effect=AssertionError()), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertFalse(await manual.main())
        self.assertIn("TERMINAL_SEM_ENTRADA_OCULTA", output.getvalue())
        self.assertNotIn(SECRET, output.getvalue())

    async def test_internal_errors_and_interrupts_print_no_exception_text(self):
        for error in (RuntimeError(SECRET), KeyboardInterrupt(), EOFError(SECRET)):
            with patch.dict(os.environ, XANO_API_BASE_URL=manual.EXPECTED_BASE), patch.object(manual, "hidden", side_effect=error), contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertFalse(await manual.main())
            self.assertNotIn(SECRET, output.getvalue())
            self.assertIn("ESCRITA_NAO_INICIADA", output.getvalue())

    def test_bad_cli_arguments_are_not_echoed(self):
        with patch.object(sys, "argv", ["script", "--password", SECRET]), contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(io.StringIO()) as error:
            self.assertEqual(manual.cli(), 1)
        self.assertIn("ERRO_CONFIGURACAO ETAPA=ARGUMENTOS", output.getvalue())
        self.assertNotIn(SECRET, output.getvalue() + error.getvalue())

    def expected_change(self, original):
        payload = manual.editable(original, "ONG")
        changed_payload, name = manual.temporary(payload, "ONG")
        expected = copy.deepcopy(original)
        expected["ngo_profile"][name] = changed_payload[name]
        return payload, expected

    async def exercise_write(self, reads, writes, confirmations):
        diag, original = manual.Diagnostic(read_only=False), profile()
        context = manual._CURRENT.set(diag)
        try:
            with patch.object(manual, "get_account_profile", AsyncMock(side_effect=reads)), patch.object(manual, "update_account_profile", AsyncMock(side_effect=writes)) as update, contextlib.redirect_stdout(io.StringIO()) as output:
                try:
                    await manual.check_account("ONG", SECRET, 1, original, confirm=lambda _: next(confirmations))
                except BaseException as error:
                    diag.report(error)
                text = output.getvalue()
            self.assertNotIn(SECRET, text)
            return diag, update, text
        finally:
            manual._CURRENT.reset(context)

    async def test_timeout_after_patch_with_visible_change_restores_only_original(self):
        original = profile()
        payload, changed = self.expected_change(original)
        diag, update, text = await self.exercise_write([original, changed, original], [TimeoutError(SECRET), None], iter(["ALTERAR E RESTAURAR"]))
        self.assertIn("ERRO_CONEXAO ETAPA=ATUALIZACAO", text)
        self.assertIn("ESCRITA_RESULTADO_INDETERMINADO", text)
        self.assertIn("RESTAURACAO_CONFIRMADA", text)
        self.assertEqual(update.call_args.args[-1], payload)
        self.assertEqual(diag.restorations[("ONG", "EDICAO")], "RESTAURACAO_CONFIRMADA")

    async def test_timeout_with_unchanged_snapshot_never_claims_no_write(self):
        original = profile()
        diag, update, text = await self.exercise_write([original, original], [TimeoutError(SECRET)], iter(["ALTERAR E RESTAURAR", ""]))
        self.assertEqual(update.await_count, 1)
        self.assertNotIn("RESTAURACAO_CONFIRMADA", text)
        self.assertIn("RESTAURACAO_NAO_OBSERVADA", text)
        self.assertEqual(diag.writes[("ONG", "EDICAO")], "ESCRITA_RESULTADO_INDETERMINADO")
        self.assertEqual(diag.restorations[("ONG", "EDICAO")], "RESTAURACAO_PENDENTE")

    async def test_restore_patch_failure_keeps_pending_and_does_not_retry_itself(self):
        original = profile()
        _, changed = self.expected_change(original)
        diag, update, text = await self.exercise_write([original, changed, changed], [None, TimeoutError(SECRET)], iter(["ALTERAR E RESTAURAR", ""]))
        self.assertEqual(update.await_count, 2)
        self.assertIn("ERRO_RESTAURACAO ETAPA=RESTAURACAO_ATUALIZACAO", text)
        self.assertIn("RESTAURACAO_FALHOU", text)
        self.assertNotIn("RESTAURACAO_CONFIRMADA", text)
        self.assertEqual(diag.restorations[("ONG", "EDICAO")], "RESTAURACAO_PENDENTE")

    async def test_concurrent_change_after_patch_is_never_overwritten(self):
        original = profile()
        _, changed = self.expected_change(original)
        other = {**changed, "city": "Synthetic concurrent change"}
        _, update, text = await self.exercise_write([original, changed, other], [None], iter(["ALTERAR E RESTAURAR", ""]))
        self.assertEqual(update.await_count, 1)
        self.assertIn("RESTAURACAO_CONFLITANTE", text)
        self.assertNotIn("Synthetic concurrent change", text)

    async def test_read_failure_during_confirmation_reports_before_restore(self):
        original = profile()
        _, changed = self.expected_change(original)
        _, update, text = await self.exercise_write([original, TimeoutError(SECRET), changed, original], [None, None], iter(["ALTERAR E RESTAURAR"]))
        self.assertIn("ERRO_CONEXAO ETAPA=CONFERENCIA_ATUALIZACAO", text)
        self.assertIn("RESTAURACAO_CONFIRMADA", text)
        self.assertEqual(update.await_count, 2)

    async def test_extra_field_timeout_is_tracked_separately_and_keeps_pending(self):
        original = profile()
        _, changed = self.expected_change(original)
        diag = manual.Diagnostic(read_only=False)
        context = manual._CURRENT.set(diag)
        try:
            reads = [original, changed, changed, original, original, original]
            answers = iter(["ALTERAR E RESTAURAR", "TESTAR EXTRA", ""])
            with patch.object(manual, "get_account_profile", AsyncMock(side_effect=reads)), patch.object(manual, "update_account_profile", AsyncMock()) as update, patch.object(manual, "_request", AsyncMock(side_effect=TimeoutError(SECRET))), contextlib.redirect_stdout(io.StringIO()) as output:
                with self.assertRaises(manual.ManualCheckError):
                    await manual.check_account("ONG", SECRET, 1, original, confirm=lambda _: next(answers))
            self.assertEqual(update.await_count, 2)
            self.assertEqual(diag.restorations[("ONG", "EDICAO")], "RESTAURACAO_CONFIRMADA")
            self.assertEqual(diag.restorations[("ONG", "CAMPO_EXTRA")], "RESTAURACAO_PENDENTE")
            self.assertIn("ETAPA=TESTE_CAMPO_EXTRA", output.getvalue())
            self.assertNotIn(SECRET, output.getvalue())
        finally:
            manual._CURRENT.reset(context)

    async def test_real_transport_timeout_after_patch_commit_preserves_origin_status(self):
        original = profile()
        stored, methods = copy.deepcopy(original), []
        def handler(request):
            methods.append(request.method)
            if request.method == "GET":
                return httpx.Response(200, json={"data": stored})
            payload = json.loads(request.content)
            stored["ngo_profile"]["description"] = payload["description"]
            if methods.count("PATCH") == 1:
                raise httpx.ReadTimeout(SECRET, request=request)
            return httpx.Response(200, json={"data": {"updated": True}})
        diag = manual.Diagnostic(read_only=False)
        context = manual._CURRENT.set(diag)
        try:
            with patch.dict(os.environ, XANO_API_BASE_URL=manual.EXPECTED_BASE), self.network(handler), patch.object(manual, "pace", AsyncMock()), contextlib.redirect_stdout(io.StringIO()) as output:
                try:
                    await manual.check_account("ONG", SECRET, 1, original, confirm=lambda _: "ALTERAR E RESTAURAR")
                except Exception as error:
                    diag.report(error)
            self.assertEqual(stored, original)
            self.assertEqual(methods.count("PATCH"), 2)
            lines = [line for line in output.getvalue().splitlines() if line.startswith("ERRO_CONEXAO")]
            self.assertTrue(lines)
            self.assertTrue(all("ETAPA=ATUALIZACAO" in line and "HTTP=NA" in line for line in lines))
            self.assertEqual(diag.restorations[("ONG", "EDICAO")], "RESTAURACAO_CONFIRMADA")
            self.assertNotIn(SECRET, output.getvalue())
        finally:
            manual._CURRENT.reset(context)

    async def test_patch_rejection_exposes_only_safe_http_status_and_stage(self):
        original = profile()
        def handler(request):
            return (httpx.Response(422, json={"private": SECRET}) if request.method == "PATCH" else
                    httpx.Response(200, json={"data": original}))
        diag = manual.Diagnostic(read_only=False)
        context = manual._CURRENT.set(diag)
        answers = iter(["ALTERAR E RESTAURAR", ""])
        try:
            with patch.dict(os.environ, XANO_API_BASE_URL=manual.EXPECTED_BASE), self.network(handler), patch.object(manual, "pace", AsyncMock()), contextlib.redirect_stdout(io.StringIO()) as output:
                with self.assertRaises(manual.ManualCheckError):
                    await manual.check_account("ONG", SECRET, 1, original, confirm=lambda _: next(answers))
            lines = [line for line in output.getvalue().splitlines() if line.startswith("ERRO_ATUALIZACAO")]
            self.assertTrue(any("ETAPA=ATUALIZACAO" in line and "HTTP=422" in line for line in lines))
            self.assertNotIn(SECRET, output.getvalue())
        finally:
            manual._CURRENT.reset(context)

    async def test_invalid_patch_ack_is_contract_error_with_200_and_restoration(self):
        original = profile()
        stored, count = copy.deepcopy(original), [0]
        def handler(request):
            if request.method == "GET":
                return httpx.Response(200, json={"data": stored})
            count[0] += 1
            stored["ngo_profile"]["description"] = json.loads(request.content)["description"]
            return httpx.Response(200, json={"data": {"updated": 1 if count[0] == 1 else True}})
        diag = manual.Diagnostic(read_only=False)
        context = manual._CURRENT.set(diag)
        try:
            with patch.dict(os.environ, XANO_API_BASE_URL=manual.EXPECTED_BASE), self.network(handler), patch.object(manual, "pace", AsyncMock()), contextlib.redirect_stdout(io.StringIO()) as output:
                with self.assertRaises(manual.ManualCheckError):
                    await manual.check_account("ONG", SECRET, 1, original, confirm=lambda _: "ALTERAR E RESTAURAR")
            self.assertEqual(stored, original)
            self.assertIn("ERRO_CONTRATO_JSON ETAPA=ATUALIZACAO CONTA=ONG OPERACAO=EDICAO HTTP=200", output.getvalue())
            self.assertIn("RESTAURACAO_CONFIRMADA", output.getvalue())
            self.assertNotIn(SECRET, output.getvalue())
        finally:
            manual._CURRENT.reset(context)

    async def test_isolation_failure_is_not_misreported_as_auth_failure(self):
        a, n = profiles()
        diag = manual.Diagnostic(read_only=False)
        with patch.dict(os.environ, XANO_API_BASE_URL=manual.EXPECTED_BASE), patch.object(manual, "login", AsyncMock(side_effect=[(SECRET, 1, a), (SECRET, 2, n)])), patch.object(manual, "check_account", AsyncMock(return_value=True)), patch.object(manual, "get_account_profile", AsyncMock(return_value={**a, "city": SECRET})), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertFalse(await manual.main(False, diagnostic=diag))
        self.assertIn("ERRO_VALIDACAO_LOCAL ETAPA=ISOLAMENTO", output.getvalue())
        self.assertIn("ISOLAMENTO_REPROVADO", output.getvalue())
        self.assertNotIn(SECRET, output.getvalue())

    async def test_extra_field_result_retains_patch_status_instead_of_followup_get(self):
        original = profile()
        stored = copy.deepcopy(original)
        def handler(request):
            if request.method == "GET":
                return httpx.Response(200, json={"data": stored})
            payload = json.loads(request.content)
            if "owner_id" in payload:
                return httpx.Response(422, json={"private": SECRET})
            stored["ngo_profile"]["description"] = payload["description"]
            return httpx.Response(200, json={"data": {"updated": True}})
        diag = manual.Diagnostic(read_only=False)
        context = manual._CURRENT.set(diag)
        answers = iter(["ALTERAR E RESTAURAR", "TESTAR EXTRA"])
        try:
            with patch.dict(os.environ, XANO_API_BASE_URL=manual.EXPECTED_BASE), self.network(handler), patch.object(manual, "pace", AsyncMock()), contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertTrue(await manual.check_account("ONG", SECRET, 1, original, confirm=lambda _: next(answers)))
            self.assertIn("CAMPO_EXTRA_REJEITADO ETAPA=TESTE_CAMPO_EXTRA CONTA=ONG OPERACAO=CAMPO_EXTRA HTTP=422", output.getvalue())
            self.assertEqual(stored, original)
            self.assertEqual(diag.restorations[("ONG", "EDICAO")], "RESTAURACAO_CONFIRMADA")
            self.assertNotIn(SECRET, output.getvalue())
        finally:
            manual._CURRENT.reset(context)
