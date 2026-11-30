"""Contract expectations and client regressions; not a Xano runtime emulator."""
import contextlib
import copy
import io
import json
from pathlib import Path
import unittest
from unittest.mock import AsyncMock, Mock, patch

from scripts import validate_profile_edit_manual as manual
from test_profile_edit_manual import profile


class OptionalProfileContractTests(unittest.IsolatedAsyncioTestCase):
    def test_strict_candidate_guard_is_before_database_and_does_not_change_identity_rules(self):
        base=Path("backups/xano-definitions/20261127T134222Z-profile-strict/profile_PATCH.local-before.xs").read_text(encoding="utf-8")
        strict=Path("staging/xano-profile-strict/account/profile_PATCH.xs").read_text(encoding="utf-8")
        start=strict.index("    // Raw request body;")
        end=strict.index("    db.get user {")
        guard=strict[start:end]
        self.assertEqual(strict[:start]+strict[end:],base)
        self.assertIn("util.get_raw_input {",guard)
        self.assertIn('encoding = "none"',guard)
        self.assertIn('exclude_middleware = false',guard)
        self.assertIn("$raw_input|json_decode",guard)
        self.assertIn("foreach ($raw_body|keys)",guard)
        self.assertIn("$allowed_input_keys|some:$$ === $input_key",guard)
        self.assertNotIn("owner_id",guard)
        self.assertNotIn("$auth",guard)
        self.assertNotIn("db.",guard)
        self.assertLess(end,strict.index("db.patch user"))

    async def test_verified_native_precondition_and_original_reads_finish_without_restore_write(self):
        original = profile()
        for verified in (True, False):
            with self.subTest(verified=verified):
                diag = manual.Diagnostic(read_only=False, verify_definition=True)
                context = manual._CURRENT.set(diag)
                async def reject(*_):
                    diag.http_status = 400
                    diag.native_rejections.add(diag.key)
                    diag.rejection_signatures[diag.key] = (400, "CAMPOS_INCOMPATIVEIS")
                    raise RuntimeError("synthetic-only")
                answers = iter(["ALTERAR E RESTAURAR", ""])
                try:
                    with patch.object(manual, "get_account_profile", AsyncMock(return_value=original)), patch.object(manual, "update_account_profile", AsyncMock(side_effect=reject)) as update, patch.object(manual, "published_precondition_matches", return_value=verified), contextlib.redirect_stdout(io.StringIO()) as output:
                        with self.assertRaises(Exception):
                            await manual.check_account("ONG", "synthetic-token", 1, original, confirm=lambda _: next(answers))
                    self.assertEqual(update.await_count, 1)
                    self.assertNotIn("RESTAURACAO_CONFIRMADA", output.getvalue())
                    if verified:
                        self.assertIn("REJEICAO_PRE_ESCRITA_COMPROVADA", output.getvalue())
                        self.assertEqual(diag.restorations[diag.key], "RESTAURACAO_NAO_NECESSARIA")
                        self.assertEqual(diag.writes[diag.key], "ESCRITA_REJEITADA")
                    else:
                        self.assertNotIn("REJEICAO_PRE_ESCRITA_COMPROVADA", output.getvalue())
                        self.assertEqual(diag.restorations[diag.key], "RESTAURACAO_PENDENTE")
                finally:
                    manual._CURRENT.reset(context)

    def test_admin_verification_fails_closed_on_source_or_id_change(self):
        source = Path("xano/api/authentication/account/profile_PATCH.xs").read_text(encoding="utf-8")
        for definition, expected in (
            ({"id":4138794,"verb":"PATCH","xanoscript":{"value":source}}, True),
            ({"id":4113519,"verb":"PATCH","xanoscript":{"value":source}}, False),
            ({"id":4138794,"verb":"PATCH","xanoscript":{"value":source.replace('field_value = $auth.id','field_value = 0')}}, False),
        ):
            definition["input"] = [{"name":name,"type":type_name,"nullable":True,"default":None,"required":False}
                                   for name,type_name in (("about_me","text"),("description","text"),("adoption_preferences","json"))]
            response = Mock()
            response.json.return_value = definition
            admin = Mock()
            admin.__enter__ = Mock(return_value=admin)
            admin.__exit__ = Mock(return_value=False)
            admin.get.return_value = response
            with patch("scripts.inspect_batch_bc.client", return_value=admin):
                self.assertEqual(manual.published_precondition_matches("CAMPOS_INCOMPATIVEIS"), expected)
            admin.get.assert_called_once()
        with patch("scripts.inspect_batch_bc.client", side_effect=RuntimeError("synthetic-private")):
            self.assertFalse(manual.published_precondition_matches("CAMPOS_INCOMPATIVEIS"))

    def test_candidate_only_changes_the_three_optional_declarations(self):
        old = Path("backups/local-validation/profile_PATCH.readonly-current.xs").read_text(encoding="utf-8")
        new = Path("backups/xano-definitions/20261127T134222Z-profile-strict/profile_PATCH.local-before.xs").read_text(encoding="utf-8")
        from scripts.publish_profile_batch_a import canonical_source
        for old_line, new_line in (
            ("text about_me? filters=trim", "text? about_me?=null filters=trim"),
            ("text description? filters=trim", "text? description?=null filters=trim"),
            ("json adoption_preferences?", "json? adoption_preferences?=null"),
        ):
            self.assertEqual(new.count(new_line), 1)
            new = new.replace(new_line, old_line)
        self.assertEqual(canonical_source(new), canonical_source(old))

    async def test_valid_adopter_and_ngo_edits_restore_full_original_including_identity(self):
        for kind in manual.KINDS:
            with self.subTest(kind=kind):
                original = profile(kind)
                changed = copy.deepcopy(original)
                payload, field = manual.temporary(manual.editable(original, kind), kind)
                changed["adopter_profile" if kind == "ADOTANTE" else "ngo_profile"][field] = payload[field]
                answers = iter(["ALTERAR E RESTAURAR", ""])
                with patch.object(manual, "get_account_profile", AsyncMock(side_effect=[original, changed, changed, original])), patch.object(manual, "update_account_profile", AsyncMock()) as update, contextlib.redirect_stdout(io.StringIO()) as output:
                    await manual.check_account(kind, "synthetic-token", 1, original, confirm=lambda _: next(answers))
                self.assertEqual(update.await_count, 2)
                self.assertEqual(update.call_args.args[-1], manual.editable(original, kind))
                for call in update.await_args_list:
                    self.assertFalse(set(call.args[-1]) & {"id", "email", "cpf", "cnpj", "password", "role", "account_type", "owner_id"})
                self.assertIn("RESTAURACAO_CONFIRMADA", output.getvalue())
                self.assertEqual(original, profile(kind))

    def test_contract_matrix_distinguishes_omitted_null_and_empty(self):
        # Explicit expected outcomes for later authorized real testing. This
        # verifies fixtures, not platform coercion or execution of XanoScript.
        matrix = json.loads(Path("backups/local-validation/profile-optionals-cases.json").read_text(encoding="utf-8"))
        self.assertEqual({case["kind"] for case in matrix}, set(manual.KINDS))
        self.assertEqual({case["mode"] for case in matrix}, {"omitted", "null", "empty", "incompatible", "valid"})
        for case in matrix:
            self.assertIn(case["expected"], ("accept", "reject"))
            self.assertFalse(set(case.get("overrides", {})) & {"id", "email", "password", "cpf", "cnpj", "role", "account_type"})
        for kind in manual.KINDS:
            cases = [c for c in matrix if c["kind"] == kind]
            self.assertTrue(any(c["mode"] == "null" and c["expected"] == "accept" for c in cases))
            self.assertTrue(any(c["mode"] == "null" and c["expected"] == "reject" for c in cases))
            self.assertTrue(any(c["mode"] == "incompatible" and c["expected"] == "reject" for c in cases))

    async def test_pending_retention_unknown_answer_does_not_call_http_or_drop_snapshot(self):
        original = profile()
        sessions = [("ONG", "synthetic-token", 1, original)]
        diag = manual.Diagnostic()
        diag.restorations[("ONG", "EDICAO")] = "RESTAURACAO_PENDENTE"
        with patch.object(manual, "hidden", side_effect=["CONSULTAR", "unknown", "ENCERRAR COM PENDENCIA"]), patch.object(manual, "get_account_profile", AsyncMock(return_value=copy.deepcopy(original))) as read, patch.object(manual, "update_account_profile", AsyncMock()) as write, contextlib.redirect_stdout(io.StringIO()) as output:
            await manual.preserve_pending(sessions, diag)
        read.assert_awaited_once()
        write.assert_not_awaited()
        self.assertEqual(sessions[0][3], original)
        self.assertIn("ORIGINAIS_OBSERVADOS_RECUPERACAO_PENDENTE", output.getvalue())
        self.assertIn("ENCERRAMENTO_MANUAL_COM_PENDENCIA", output.getvalue())
        self.assertNotIn("ENCERRAMENTO_SEGURO", output.getvalue())

    async def test_read_only_success_reports_current_process_safe_to_close(self):
        a, n = profile("ADOTANTE"), profile("ONG")
        a["id"], n["id"] = 1, 2
        with patch.object(manual, "configured_base", return_value=manual.EXPECTED_BASE), patch.object(manual, "login", AsyncMock(side_effect=[("token-a", 1, a), ("token-n", 2, n)])), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertTrue(await manual.main())
        self.assertIn("ENCERRAMENTO_SEGURO_DA_EXECUCAO_ATUAL", output.getvalue())
        self.assertNotIn("ENCERRAMENTO_NAO_SEGURO", output.getvalue())
