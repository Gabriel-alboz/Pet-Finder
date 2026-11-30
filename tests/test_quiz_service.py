import os
import unittest
from unittest.mock import patch
import httpx
from Pet_Finder.services.quiz import quiz_request
from Pet_Finder.services.xano import XanoServiceUnavailable, XanoSessionExpired
from test_pet_quiz_contracts import quiz_fixture

REAL_CLIENT = httpx.AsyncClient


class QuizServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_read_and_upsert_methods_and_token(self):
        for answers in (None, quiz_fixture()):
            def handle(request):
                self.assertEqual(request.method, "GET" if answers is None else "PUT")
                self.assertEqual(request.url.path, "/api:quiz:v1/quiz")
                self.assertEqual(request.headers["authorization"], "Bearer private-fixture")
                body = {"data": {"version": 1, "answers": quiz_fixture(), "updated_at": 1}} if answers is None else {"data": {"saved": True}}
                return httpx.Response(200, json=body)
            with patch.dict(os.environ, XANO_QUIZ_API_BASE_URL="https://example.test/api:quiz:v1"), patch(
                "httpx.AsyncClient", lambda **kw: REAL_CLIENT(**kw, transport=httpx.MockTransport(handle))):
                result = await quiz_request("private-fixture", answers)
            self.assertEqual(result, quiz_fixture() if answers is None else None)

    async def test_absent_quiz_is_not_an_error(self):
        with patch.dict(os.environ, XANO_QUIZ_API_BASE_URL="https://example.test/api:quiz:v1"), patch(
            "httpx.AsyncClient", lambda **kw: REAL_CLIENT(**kw, transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"data": None})))):
            self.assertIsNone(await quiz_request("private-fixture"))

    async def test_unconfigured_or_bad_token_fails_before_http(self):
        for base, token in (("", "token"), ("http://example.test", "token"), ("https://example.test", "bad\ntoken")):
            with patch.dict(os.environ, XANO_QUIZ_API_BASE_URL=base), patch("httpx.AsyncClient") as client:
                with self.assertRaises((XanoServiceUnavailable, XanoSessionExpired)):
                    await quiz_request(token)
                client.assert_not_called()

    async def test_extra_answer_fields_are_not_accepted(self):
        with patch.dict(os.environ, XANO_QUIZ_API_BASE_URL="https://example.test"), patch("httpx.AsyncClient") as client:
            with self.assertRaises(ValueError):
                await quiz_request("private-fixture", {**quiz_fixture(), "user_id": 2})
            client.assert_not_called()
