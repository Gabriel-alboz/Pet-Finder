import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import AsyncMock, patch
from scripts import validate_quiz_create_manual as manual


class QuizFirstCreationTests(unittest.IsolatedAsyncioTestCase):
    async def run_case(self, create=False, responses=None, consent=manual.CONSENT):
        output = io.StringIO()
        with patch.object(manual, "configured_base"), patch.dict(manual.os.environ,
                XANO_QUIZ_API_BASE_URL=manual.EXPECTED_QUIZ_BASE), patch.object(
                manual, "login", AsyncMock(return_value=("PRIVATE_TOKEN", 1, {}))) as login, patch.object(
                manual, "pace", AsyncMock()), patch.object(manual, "quiz_request",
                AsyncMock(side_effect=responses or [None])) as request, redirect_stdout(output):
            await manual.run(create, confirm=lambda _: consent)
        self.assertNotIn("PRIVATE", output.getvalue())
        self.assertNotIn(manual.SYNTHETIC["city"], output.getvalue())
        self.assertEqual(login.call_args.args, ("ADOTANTE",))
        return request.call_args_list, output.getvalue()

    async def test_default_only_reads(self):
        calls, output = await self.run_case()
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(calls[0].args), 1)
        self.assertIn("ESCRITA_NAO_INICIADA", output)

    async def test_existing_quiz_is_never_overwritten(self):
        calls, output = await self.run_case(True, [manual.SYNTHETIC])
        self.assertEqual(len(calls), 1)
        self.assertIn("QUIZ_EXISTENTE_NAO_ALTERADO", output)

    async def test_cancel_before_write(self):
        calls, output = await self.run_case(True, [None], "")
        self.assertEqual(len(calls), 1)
        self.assertIn("CANCELADO", output)

    async def test_drift_prevents_put(self):
        calls, output = await self.run_case(True, [None, manual.SYNTHETIC])
        self.assertTrue(all(len(call.args) == 1 for call in calls))
        self.assertIn("ALTERACAO_CONCORRENTE", output)

    async def test_creation_retains_exactly_one_fixture_without_delete(self):
        calls, output = await self.run_case(True, [None, None, None, manual.SYNTHETIC])
        self.assertEqual(sum(len(call.args) == 2 for call in calls), 1)
        self.assertIn("CRIACAO_E_PERSISTENCIA_APROVADAS", output)
        self.assertIn("RESTAURACAO_A_AUSENCIA_NAO_EXECUTADA", output)

    async def test_put_timeout_is_not_retried_or_assumed_acknowledged(self):
        calls, output = await self.run_case(True, [None, None, TimeoutError("PRIVATE"), manual.SYNTHETIC])
        self.assertEqual(sum(len(call.args) == 2 for call in calls), 1)
        self.assertIn("ACK_NAO_CONFIRMADO MATRIZ_INCONCLUSIVA", output)

    async def test_post_write_read_failure_remains_uncertain(self):
        calls, output = await self.run_case(True, [None, None, None, RuntimeError("PRIVATE")])
        self.assertEqual(sum(len(call.args) == 2 for call in calls), 1)
        self.assertIn("ESCRITA_RESULTADO_INDETERMINADO", output)

    async def test_bad_config_never_prompts_or_calls(self):
        with (patch.object(manual, "configured_base"), patch.dict(manual.os.environ,
                XANO_QUIZ_API_BASE_URL="https://other.test"), patch.object(manual, "login", AsyncMock()) as login,
                redirect_stdout(io.StringIO())):
            await manual.run(True)
        login.assert_not_awaited()
