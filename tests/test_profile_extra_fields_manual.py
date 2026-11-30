"""Synthetic negative-case matrix. No Xano calls or actual account values."""
import contextlib
import copy
import io
import json
import os
import unittest
from unittest.mock import AsyncMock, patch
import httpx
from scripts import validate_profile_edit_manual as manual
from test_profile_edit_manual import profile


class ExtraFieldsManualTests(unittest.IsolatedAsyncioTestCase):
    def sessions(self):
        a,n=profile("ADOTANTE"),profile("ONG")
        a["id"],n["id"]=1,2
        return [("ADOTANTE","SYNTHETIC_TOKEN_A",1,a),("ONG","SYNTHETIC_TOKEN_N",2,n)]

    async def run_cases(self,status=400,*,authorize=True,timeout=False,concurrent=False,reject_valid=False):
        sessions=self.sessions()
        diag=manual.Diagnostic(read_only=False,verify_definition=True)
        requests=[]
        async def read(token,identity,kind):
            value=copy.deepcopy(next(row[3] for row in sessions if row[0]==kind))
            if concurrent and requests and kind=="ONG":
                value["city"]="SYNTHETIC_CONCURRENT"
            return value
        async def request(method,endpoint,**kwargs):
            self.assertEqual((method,endpoint),("PATCH","account/profile"))
            requests.append(kwargs["wire_body"])
            if timeout:
                raise TimeoutError("SYNTHETIC_PRIVATE")
            value=json.loads(kwargs["wire_body"])
            positive=isinstance(value,dict) and not (set(value)&{"owner_id","unexpected_profile_field"})
            code=200 if positive and not reject_valid else status
            diag.rejection_signatures[diag.key]=(code,"PARAMETROS_NAO_PERMITIDOS")
            if code==400:
                diag.native_rejections.add(diag.key)
            return httpx.Response(code,json={"data":{"updated":True}} if code==200 else
                                  {"code":"ERROR_CODE_INPUT_ERROR","message":"Parametros nao permitidos."})
        with patch.object(manual,"get_account_profile",AsyncMock(side_effect=read)), patch.object(manual,"_request",AsyncMock(side_effect=request)), patch.object(manual,"update_account_profile",AsyncMock()) as write, patch.object(manual,"published_precondition_matches",return_value=True), contextlib.redirect_stdout(io.StringIO()) as output:
            try:
                result=await manual.check_extra_fields(sessions,diag,lambda _:"VALIDAR CASO" if authorize else "")
            except Exception:
                result=False
            write.assert_not_awaited()
        text=output.getvalue()
        self.assertNotIn("SYNTHETIC_",text)
        return result,diag,requests,text,sessions

    async def test_all_cases_report_results_and_never_repeat_presentation_edit(self):
        result,diag,requests,text,_=await self.run_cases()
        self.assertTrue(result)
        self.assertEqual(len(requests),14)
        self.assertEqual(text.count("CASO_APROVADO "),14)
        self.assertEqual(text.count("ORIGINAIS_E_ISOLAMENTO_OBSERVADOS "),14)
        self.assertEqual(requests.count(b"null"),2)
        self.assertEqual(requests.count(b"[]"),2)
        for body in requests:
            value=json.loads(body)
            if isinstance(value,dict):
                if "owner_id" not in value and "unexpected_profile_field" not in value:
                    kind="ONG" if "description" in value else "ADOTANTE"
                    self.assertEqual(value,manual.editable(profile(kind),kind))
                self.assertNotIn("email",value)
                self.assertNotIn("validacao temporaria",body.decode())
        self.assertFalse(diag.pending())

    async def test_skip_never_sends_patch_and_reports_each_pending_case(self):
        result,diag,requests,text,_=await self.run_cases(authorize=False)
        self.assertFalse(result)
        self.assertEqual(requests,[])
        self.assertEqual(text.count("CASO_NAO_AUTORIZADO "),14)
        self.assertFalse(diag.pending())

    async def test_timeout_stops_after_one_request_and_retains_both_snapshots(self):
        result,diag,requests,_,sessions=await self.run_cases(timeout=True)
        self.assertFalse(result)
        self.assertEqual(len(requests),1)
        self.assertTrue(diag.pending())
        self.assertEqual(sessions,self.sessions())

    async def test_http_200_does_not_pass_explicit_rejection_contract(self):
        result,_,requests,text,_=await self.run_cases(status=200)
        self.assertFalse(result)
        self.assertEqual(len(requests),14)
        self.assertEqual(text.count("CASO_APROVADO "),2)

    async def test_guard_rejecting_every_payload_cannot_pass_the_matrix(self):
        result,diag,requests,text,_=await self.run_cases(reject_valid=True)
        self.assertFalse(result)
        self.assertEqual(len(requests),1)
        self.assertFalse(diag.pending())
        self.assertIn("CONTROLE_LEGITIMO",text)
        self.assertEqual(sum(event=="CASO_NAO_EXECUTADO" for event,_,_ in diag.case_results.values()),13)

    async def test_second_account_drift_stops_without_restoration_overwrite(self):
        result,diag,requests,text,sessions=await self.run_cases(concurrent=True)
        self.assertFalse(result)
        self.assertTrue(diag.pending())
        self.assertEqual(len(requests),1)
        self.assertIn("ISOLAMENTO_REPROVADO",text)
        self.assertEqual(sessions,self.sessions())

    async def test_read_only_guard_blocks_negative_matrix(self):
        with self.assertRaises(manual.ManualCheckError),patch.object(manual,"_request",AsyncMock()) as request:
            await manual.check_extra_fields(self.sessions(),manual.Diagnostic(),lambda _:"VALIDAR CASO")
        request.assert_not_awaited()

    async def test_failed_definition_proof_keeps_pending_even_when_reads_match(self):
        sessions=self.sessions()
        diag=manual.Diagnostic(read_only=False,verify_definition=True)
        async def request(*args,**kwargs):
            diag.rejection_signatures[diag.key]=(400,"PARAMETROS_NAO_PERMITIDOS")
            diag.native_rejections.add(diag.key)
            return httpx.Response(400)
        async def read(token,identity,kind):
            return next(row[3] for row in sessions if row[0]==kind)
        with patch.object(manual,"get_account_profile",AsyncMock(side_effect=read)),patch.object(manual,"_request",AsyncMock(side_effect=request)) as send,patch.object(manual,"published_precondition_matches",return_value=False),contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(await manual.check_extra_fields(sessions,diag,lambda _:"VALIDAR CASO"))
        self.assertTrue(diag.pending())
        send.assert_awaited_once()

    async def test_read_only_recovery_can_retry_missing_proof_without_patch(self):
        sessions=self.sessions()
        diag=manual.Diagnostic(read_only=False,verify_definition=True)
        key=("ADOTANTE","CAMPO_EXTRA")
        diag.restorations[key]="RESTAURACAO_PENDENTE"
        diag.proof_probes[key]="PARAMETROS_NAO_PERMITIDOS"
        async def read(token,identity,kind):
            return next(row[3] for row in sessions if row[0]==kind)
        with patch.object(manual,"hidden",return_value="CONSULTAR"),patch.object(manual,"get_account_profile",AsyncMock(side_effect=read)),patch.object(manual,"published_precondition_matches",return_value=True),patch.object(manual,"_request",AsyncMock()) as send,contextlib.redirect_stdout(io.StringIO()) as output:
            await manual.preserve_pending(sessions,diag)
        send.assert_not_awaited()
        self.assertFalse(diag.pending())
        self.assertEqual(diag.restorations[key],"RESTAURACAO_NAO_NECESSARIA")
        self.assertIn("ENCERRAMENTO_SEGURO",output.getvalue())

    async def test_main_extra_fields_never_calls_completed_edit_matrix(self):
        sessions=self.sessions()
        with patch.object(manual,"configured_base",return_value=manual.EXPECTED_BASE),patch.object(manual,"login",AsyncMock(side_effect=[row[1:] for row in sessions])),patch.object(manual,"check_extra_fields",AsyncMock(return_value=True)),patch.object(manual,"check_account",AsyncMock()) as edit,contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertTrue(await manual.main(False,extras_only=True))
        edit.assert_not_awaited()
        self.assertIn("MATRIZ_CAMPOS_EXTRAS_APROVADA",output.getvalue())

    async def test_null_wire_body_is_literal_json_null_and_never_empty_content(self):
        real_client=httpx.AsyncClient
        def handler(request):
            self.assertEqual(request.content,b"null")
            self.assertEqual(request.headers["content-type"],"application/json")
            return httpx.Response(400,json={"code":"ERROR_CODE_INPUT_ERROR","message":"Corpo JSON deve ser um objeto."})
        def factory(**kwargs):
            return real_client(transport=httpx.MockTransport(handler),**kwargs)
        context=manual._CURRENT.set(manual.Diagnostic(read_only=False))
        try:
            with patch.dict(os.environ,XANO_API_BASE_URL=manual.EXPECTED_BASE),patch.object(manual.httpx,"AsyncClient",factory),patch.object(manual,"pace",AsyncMock()),contextlib.redirect_stdout(io.StringIO()):
                response=await manual._request("PATCH","account/profile",token="synthetic",raw=True,wire_body=b"null")
            self.assertEqual(response.status_code,400)
        finally:
            manual._CURRENT.reset(context)
