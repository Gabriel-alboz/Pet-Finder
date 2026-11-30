import contextlib
import copy
import io
import runpy
from pathlib import Path
import unittest
from unittest.mock import AsyncMock, patch
from scripts import validate_profile_edit_manual as manual
from test_profile_validation import fixture


def profile(kind="ONG"):
    value = fixture(kind)["data"]
    value.update(name="Synthetic", address="Fixture", city="Fixture", uf="SP")
    if kind == "ONG":
        value["ngo_profile"]["description"] = "Synthetic reversible description"
    return value


class ManualEditTests(unittest.IsolatedAsyncioTestCase):
    def test_import_does_not_prompt_or_call_http(self):
        with patch("getpass.getpass", side_effect=AssertionError()), patch("httpx.AsyncClient", side_effect=AssertionError()), patch("asyncio.run", side_effect=AssertionError()):
            runpy.run_path(str(Path("scripts/validate_profile_edit_manual.py")))

    async def test_cancel_causes_no_write(self):
        with patch.object(manual, "update_account_profile", AsyncMock()) as write, contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(await manual.check_account("ONG", "synthetic", 1, profile(), confirm=lambda _: ""))
            write.assert_not_called()

    async def test_minimal_edit_restored_and_no_values_printed(self):
        original = profile()
        changed = copy.deepcopy(original)
        payload, field = manual.temporary(manual.editable(original, "ONG"), "ONG")
        changed["ngo_profile"][field] = payload[field]
        reads = [original, changed, changed, original]
        answers = iter(["ALTERAR E RESTAURAR", ""])
        output = io.StringIO()
        with patch.object(manual, "get_account_profile", AsyncMock(side_effect=reads)), patch.object(manual, "update_account_profile", AsyncMock()) as write, contextlib.redirect_stdout(output):
            await manual.check_account("ONG", "synthetic-token", 1, original, confirm=lambda _: next(answers))
        self.assertEqual(write.await_count, 2)
        self.assertEqual(write.call_args_list[-1].args[-1], manual.editable(original, "ONG"))
        self.assertNotIn("synthetic-token", output.getvalue())
        self.assertNotIn("Synthetic", output.getvalue())
        self.assertIn("RESTAURACAO_CONFIRMADA", output.getvalue())

    async def test_ambiguous_write_failure_still_attempts_restore(self):
        original = profile()
        changed = copy.deepcopy(original)
        payload, field = manual.temporary(manual.editable(original, "ONG"), "ONG")
        changed["ngo_profile"][field] = payload[field]
        with patch.object(manual, "get_account_profile", AsyncMock(side_effect=[original, changed, original])), patch.object(manual, "update_account_profile", AsyncMock(side_effect=[TimeoutError(), None])) as write, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(TimeoutError):
                await manual.check_account("ONG", "synthetic", 1, original, confirm=lambda _: "ALTERAR E RESTAURAR")
        self.assertEqual(write.await_count, 2)

    async def test_concurrent_changes_are_not_overwritten(self):
        original = profile()
        with patch.object(manual, "get_account_profile", AsyncMock(return_value={**original, "city": "Other fixture"})), patch.object(manual, "update_account_profile", AsyncMock()) as write, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(manual.ManualCheckError):
                await manual.check_account("ONG", "synthetic", 1, original, confirm=lambda _: "ALTERAR E RESTAURAR")
        write.assert_not_called()

    async def test_restore_outage_requires_manual_retry_and_keeps_originals(self):
        original = profile()
        changed = copy.deepcopy(original)
        payload, field = manual.temporary(manual.editable(original, "ONG"), "ONG")
        changed["ngo_profile"][field] = payload[field]
        answers = iter(["ALTERAR E RESTAURAR", "TENTAR RESTAURAR", ""])
        reads = [original, changed, TimeoutError(), changed, original]
        with patch.object(manual, "get_account_profile", AsyncMock(side_effect=reads)), patch.object(manual, "update_account_profile", AsyncMock()) as write, contextlib.redirect_stdout(io.StringIO()) as output:
            await manual.check_account("ONG", "synthetic", 1, original, confirm=lambda _: next(answers))
        self.assertEqual(write.call_args.args[-1], manual.editable(original, "ONG"))
        self.assertIn("RESTAURACAO_NAO_CONFIRMADA", output.getvalue())
        self.assertIn("RESTAURACAO_CONFIRMADA", output.getvalue())
