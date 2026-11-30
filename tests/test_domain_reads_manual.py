"""Read-only manual harness tests use synthetic MockTransport, never Xano."""
import contextlib
import io
import os
from pathlib import Path
import runpy
import unittest
from unittest.mock import AsyncMock, patch
import httpx
from scripts import validate_domain_reads_manual as manual

HEADERS = {"cache-control": "private, no-store", "vary": "Origin, Authorization"}


class DomainReadManualTests(unittest.IsolatedAsyncioTestCase):
    async def test_main_returns_matrix_failure_or_success_for_powershell(self):
        for result in (False,True):
            matrix=manual.ReadMatrix()
            matrix.run=AsyncMock(return_value=result)
            with patch.dict(os.environ,manual.BASES),patch.object(manual,"hidden",return_value="VALIDAR LEITURAS"),patch.object(manual,"login",AsyncMock(side_effect=[("synthetic-a",1,{}),("synthetic-n",2,{})])),patch.object(manual,"ReadMatrix",return_value=matrix),contextlib.redirect_stdout(io.StringIO()):
                self.assertIs(await manual.main(True),result)
            matrix.run.assert_awaited_once()

    def test_cli_failure_exit_code_is_nonzero_without_running_http(self):
        import sys
        def finish(coro):
            coro.close()
            return False
        with patch.object(sys,"argv",["validate_domain_reads_manual.py","--authorized-read-only"]),patch("asyncio.run",side_effect=finish),patch("httpx.AsyncClient",side_effect=AssertionError("NO_HTTP")),contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit) as result:
                runpy.run_path(str(Path(manual.__file__)),run_name="__main__")
        self.assertEqual(result.exception.code,1)

    def factory(self, handler):
        def build(**kwargs):
            self.assertFalse(kwargs["follow_redirects"])
            return httpx.AsyncClient(transport=httpx.MockTransport(handler), **kwargs)
        return build

    def test_import_has_no_authentication_prompts_or_http(self):
        path = Path(__file__).resolve().parents[1] / "scripts/validate_domain_reads_manual.py"
        with patch("getpass.getpass", side_effect=AssertionError("PROMPT")), patch("httpx.AsyncClient", side_effect=AssertionError("HTTP")), patch("builtins.input", side_effect=AssertionError("INPUT")), contextlib.redirect_stdout(io.StringIO()) as output:
            runpy.run_path(str(path))
        self.assertEqual(output.getvalue(), "")

    async def test_no_authorization_does_not_prompt_or_authenticate(self):
        with patch.object(manual, "hidden", side_effect=AssertionError()), patch.object(manual, "login", AsyncMock()) as login, contextlib.redirect_stdout(io.StringIO()):
            await manual.main(False)
        login.assert_not_awaited()

    async def test_cancel_and_wrong_origin_never_authenticate(self):
        with patch.dict(os.environ, manual.BASES), patch.object(manual, "hidden", return_value=""), patch.object(manual, "login", AsyncMock()) as login, contextlib.redirect_stdout(io.StringIO()):
            await manual.main(True)
            login.assert_not_awaited()
        with patch.dict(os.environ, {**manual.BASES, "XANO_API_BASE_URL": "https://untrusted.example.test"}), patch.object(manual, "hidden", side_effect=AssertionError()), patch.object(manual, "login", AsyncMock()) as login:
            with self.assertRaises(manual.ReadCheckError):
                await manual.main(True)
            login.assert_not_awaited()

    async def test_empty_matrix_is_read_only_sanitized_and_reports_missing_coverage(self):
        requests = []
        def handler(request):
            requests.append(request)
            self.assertEqual(request.method, "GET")
            token = request.headers.get("authorization", "")
            route = request.url.path.split(":v1/")[-1]
            if not token:
                return httpx.Response(401, json={"private": "PRIVATE_BODY"})
            if (route.startswith("ngo/") and "ADOPTER" in token) or (route == "quiz" and "NGO" in token):
                return httpx.Response(403, json={"private": "PRIVATE_BODY"})
            if request.url.params.get("page") == "0" or request.url.params.get("cursor") == "-1":
                return httpx.Response(400, json={"private": "PRIVATE_BODY"})
            if route == "organizations":
                data = dict(items=[], has_more=False, next_cursor=None)
            elif route == "ngo/public-profile":
                data = dict(revision=-1, published=False, fields={key: "" for key in ("name", "description", "city", "uf", "public_phone", "public_email")})
            elif route == "ngo/dashboard":
                data = dict(total_pets=0, available_pets=0, adopted_pets=0, paused_pets=0, archived_pets=0)
            elif route == "quiz":
                data = None
            else:
                data = dict(items=[], curPage=1, nextPage=None, itemsTotal=0)
            return httpx.Response(200, headers=HEADERS, json={"data": data})
        matrix = manual.ReadMatrix(self.factory(handler))
        with patch.object(manual, "pace", AsyncMock()), contextlib.redirect_stdout(io.StringIO()) as output:
            await matrix.run([(1, "PRIVATE_TOKEN_ADOPTER"), (2, "PRIVATE_TOKEN_NGO")])
        self.assertEqual(matrix.failed, 0)
        self.assertGreater(matrix.pending, 0)
        self.assertLess(len(requests), 64)
        text = output.getvalue()
        self.assertIn("PENDENTE_DETALHE_FILTROS_SEM_REGISTROS", text)
        self.assertIn("PENDENTE_QUIZ_AUSENTE", text)
        self.assertNotIn("PRIVATE_", text)
        self.assertNotIn("MATRIZ_APROVADA", text)

    async def test_redirects_bad_contract_and_headers_do_not_leak_response(self):
        for response in (httpx.Response(302, headers={"location": "https://untrusted.example.test"}),
                         httpx.Response(200, json={"data": "PRIVATE_BODY"}),
                         httpx.Response(200, headers=HEADERS, json={"data": {"private": "PRIVATE_BODY"}})):
            matrix = manual.ReadMatrix(self.factory(lambda request: response))
            with patch.object(manual, "pace", AsyncMock()), contextlib.redirect_stdout(io.StringIO()) as output:
                data = await matrix.success(4138884, "PRIVATE_TOKEN", lambda data: manual.pet_page(data, 1))
            self.assertIsNone(data)
            self.assertEqual(matrix.failed, 1)
            self.assertNotIn("PRIVATE_", output.getvalue())
            self.assertNotIn("untrusted", output.getvalue())

    async def test_writer_ids_are_rejected_and_capacity_is_not_retried(self):
        matrix = manual.ReadMatrix(self.factory(lambda request: httpx.Response(429)))
        with self.assertRaises(manual.ReadCheckError):
            await matrix.get(4138879, "synthetic")
        self.assertEqual(matrix.calls, 0)
        with patch.object(manual, "pace", AsyncMock()), self.assertRaises(manual.ReadCheckError):
            await matrix.get(4138884, "synthetic")
        self.assertEqual(matrix.calls, 1)

    async def test_arbitrary_ids_and_same_account_are_rejected_before_requests(self):
        matrix = manual.ReadMatrix(self.factory(lambda request: self.fail("Unexpected HTTP")))
        for record_id in (True, -1, "1/other"):
            with self.assertRaises(manual.ReadCheckError):
                await matrix.get(4138886, "synthetic", record_id=record_id)
        with self.assertRaises(manual.ReadCheckError):
            await matrix.run([(1, "synthetic"), (1, "other")])
        self.assertEqual(matrix.calls, 0)

    async def test_populated_catalog_checks_detail_identity_and_combined_filters(self):
        from test_pet_service import item
        for bad_filter in (False, True):
            sample = {**item(), "name": "PRIVATE_SYNTHETIC_NAME"}
            def handler(request):
                if request.url.path.endswith("/pets/1"):
                    data = sample
                else:
                    value = {**sample, "uf": "RJ"} if bad_filter and "species" in request.url.params else sample
                    data = dict(items=[value], curPage=1, nextPage=None, itemsTotal=1)
                return httpx.Response(200, headers=HEADERS, json={"data": data})
            matrix = manual.ReadMatrix(self.factory(handler))
            with patch.object(manual, "pace", AsyncMock()), contextlib.redirect_stdout(io.StringIO()) as output:
                await matrix.catalog("PRIVATE_TOKEN")
            self.assertEqual(matrix.failed, int(bad_filter))
            self.assertEqual(matrix.calls, 3)
            self.assertNotIn("PRIVATE_", output.getvalue())

    async def test_related_pets_of_another_organization_are_rejected_without_values(self):
        from test_organizations import organization
        from test_pet_service import item
        ngo = {**organization(), "available_pets": 1}
        def handler(request):
            if request.url.path.endswith("/organizations/2/pets"):
                data = dict(items=[{**item(), "owner_id": 3}], curPage=1, nextPage=None, itemsTotal=1)
            elif request.url.path.endswith("/organizations/2"):
                data = ngo
            else:
                data = dict(items=[ngo], has_more=False, next_cursor=None)
            return httpx.Response(200, headers=HEADERS, json={"data": data})
        matrix = manual.ReadMatrix(self.factory(handler))
        with patch.object(manual, "pace", AsyncMock()), contextlib.redirect_stdout(io.StringIO()) as output:
            await matrix.directory("PRIVATE_TOKEN")
        self.assertEqual(matrix.failed, 1)
        self.assertIn("4139046 REPROVADO_CONTRATO $.data", output.getvalue())
        self.assertNotIn(ngo["name"], output.getvalue())
