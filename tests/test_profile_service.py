import copy
import os
import time
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from Pet_Finder.services.profile import get_account_profile, update_account_profile
from Pet_Finder.services.xano import XanoServiceUnavailable, XanoSessionExpired
from Pet_Finder.auth import LoginState
from test_profile_validation import fixture
from Pet_Finder.features import profile_read_enabled, profile_write_enabled

REAL_CLIENT = httpx.AsyncClient


class ProfileServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_update_allowlist_and_identity_are_not_client_inputs(self):
        payload = {"name": "Fixture", "phone": "11987654321", "address": "Fixture",
                   "city": "Cidade", "uf": "SP", "description": "Fixture"}
        for extra in ("id", "user_id", "role", "account_type", "cnpj", "email"):
            with patch("httpx.AsyncClient") as client:
                with self.assertRaises(XanoServiceUnavailable):
                    await update_account_profile("private-fixture", 1, "ONG", {**payload, extra: "forged"})
                client.assert_not_called()
        def handle(request):
            self.assertEqual(request.method, "PATCH")
            self.assertNotIn("user_id", request.content.decode())
            return httpx.Response(200, json={"data": {"updated": True}})
        with patch.dict(os.environ, XANO_API_BASE_URL="https://example.test/api:test:v1"), patch(
            "httpx.AsyncClient", lambda **kw: REAL_CLIENT(**kw, transport=httpx.MockTransport(handle))):
            await update_account_profile("private-fixture", 1, "ONG", payload)
    def transport(self, response):
        def handle(request):
            self.assertEqual((request.method, request.url.path), ("GET", "/api:test:v1/account/profile"))
            self.assertEqual(request.headers["authorization"], "Bearer private-fixture")
            return response
        return patch("httpx.AsyncClient", lambda **kw: REAL_CLIENT(**kw, transport=httpx.MockTransport(handle)))

    async def test_both_profiles_and_phone(self):
        for kind in ("ADOTANTE", "ONG"):
            body = fixture(kind)
            with patch.dict(os.environ, XANO_API_BASE_URL="https://example.test/api:test:v1"), self.transport(httpx.Response(200, json=body)):
                data = await get_account_profile("private-fixture", 1, kind)
            self.assertEqual(data, body["data"])

    async def test_wrong_owner_extra_fields_and_raw_document_fail_closed(self):
        for failure in ("owner", "extra", "document"):
            body = fixture("ONG")
            if failure == "owner": body["data"]["id"] = 2
            if failure == "extra": body["data"]["PRIVATE"] = "SECRET"
            if failure == "document": body["data"]["ngo_profile"]["description"] = "1" * 11
            with patch.dict(os.environ, XANO_API_BASE_URL="https://example.test/api:test:v1"), self.transport(httpx.Response(200, json=body)):
                with self.assertRaises((XanoServiceUnavailable, XanoSessionExpired)) as ctx:
                    await get_account_profile("private-fixture", 1, "ONG")
            self.assertNotIn("SECRET", str(ctx.exception))
            self.assertNotIn("11111111111", str(ctx.exception))

    async def test_expired_unavailable_and_invalid_json(self):
        for response in (httpx.Response(401), httpx.Response(403), httpx.Response(429),
                         httpx.Response(500, text="PRIVATE_RESPONSE"), httpx.Response(200, text="not json")):
            with patch.dict(os.environ, XANO_API_BASE_URL="https://example.test/api:test:v1"), self.transport(response):
                with self.assertRaises((XanoServiceUnavailable, XanoSessionExpired)) as ctx:
                    await get_account_profile("private-fixture", 1, "ONG")
                self.assertNotIn("PRIVATE_RESPONSE", str(ctx.exception))


class ProfileStateTests(unittest.IsolatedAsyncioTestCase):
    def test_read_is_active_by_default_but_write_remains_disabled(self):
        with patch.dict(os.environ):
            os.environ.pop("PETFINDER_PROFILE_READ_ENABLED", None)
            os.environ.pop("PETFINDER_PROFILE_WRITE_ENABLED", None)
            self.assertTrue(profile_read_enabled())
            self.assertFalse(profile_write_enabled())

    async def test_expiration_during_fetch_clears_profile_and_redirects(self):
        s = self.state()
        async def delayed(*args):
            s._expires_at = 0
            return fixture("ONG")["data"]
        with patch.dict(os.environ, PETFINDER_PROFILE_READ_ENABLED="1"), patch(
                "Pet_Finder.services.profile.get_account_profile", new=delayed):
            events = await self.run_event(s)
        self.assertEqual(s.account_fields, {})
        self.assertEqual(s._auth_token, "")
        self.assertIn("/login", str(events))

    async def test_older_request_for_same_session_does_not_replace_newer_data(self):
        s = self.state()
        async def stale(*args):
            s._profile_request_id += 1
            s.account_fields = {"name": "Newer fixture"}
            return fixture("ONG")["data"]
        with patch.dict(os.environ, PETFINDER_PROFILE_READ_ENABLED="1"), patch(
                "Pet_Finder.services.profile.get_account_profile", new=stale):
            await self.run_event(s)
        self.assertEqual(s.account_fields, {"name": "Newer fixture"})

    async def test_read_failure_clears_previous_data_and_never_prints_raw_error(self):
        s = self.state()
        s.account_fields = {"name": "Previous fixture"}
        with patch.dict(os.environ, PETFINDER_PROFILE_READ_ENABLED="1"), patch(
                "Pet_Finder.services.profile.get_account_profile", new=AsyncMock(side_effect=RuntimeError("PRIVATE_BODY"))):
            await self.run_event(s)
        self.assertEqual(s.account_fields, {})
        self.assertNotIn("PRIVATE_BODY", s.profile_error)
        self.assertFalse(s.profile_loading)

    def test_shared_navigation_requests_profile_only_for_account_section(self):
        from Pet_Finder.home import _nav_item
        with patch("Pet_Finder.home.profile_read_enabled", return_value=True):
            self.assertIn("load_account_profile", str(_nav_item("account", "settings").event_triggers))
            self.assertNotIn("load_account_profile", str(_nav_item("pets", "paw-print").event_triggers))
    def test_public_routes_redirect_only_with_valid_session(self):
        s = self.state()
        self.assertIn("/home", str(s.redirect_if_authenticated()))
        s._expires_at = 0
        self.assertIsNone(s.redirect_if_authenticated())
        s.explain_password_recovery()
        self.assertIn("Nenhum e-mail foi enviado", s.info_message)
    async def test_write_gate_preserves_fields_and_never_writes(self):
        s = self.state()
        s.account_fields = {"name": "Current"}
        with patch.dict(os.environ, PETFINDER_PROFILE_WRITE_ENABLED="0"), patch(
            "Pet_Finder.services.profile.update_account_profile", new=AsyncMock()) as call:
            _ = [event async for event in s.save_account_profile({"name": "New"})]
        call.assert_not_awaited()
        self.assertEqual(s.account_fields, {"name": "Current"})

    async def test_write_failure_preserves_loaded_fields_and_sanitizes_error(self):
        s = self.state()
        s.account_fields = {"name": "Current"}
        with patch.dict(os.environ, PETFINDER_PROFILE_WRITE_ENABLED="1", PETFINDER_PROFILE_READ_ENABLED="1"), patch(
            "Pet_Finder.services.profile.update_account_profile", new=AsyncMock(side_effect=RuntimeError("PRIVATE_RESPONSE"))):
            _ = [event async for event in s.save_account_profile({"name": "New"})]
        self.assertEqual(s.account_fields, {"name": "Current"})
        self.assertNotIn("PRIVATE_RESPONSE", s.profile_error)
        self.assertFalse(s.profile_saving)
    def state(self):
        s = LoginState(_reflex_internal_init=True)
        s._auth_token, s._user_id, s._account_type = "private-fixture", 1, "ONG"
        s._expires_at, s._home_verified = time.time() + 60, True
        return s

    async def run_event(self, state):
        return [event async for event in state.load_account_profile()]

    async def test_gate_and_invalid_session_never_call_service(self):
        with patch("Pet_Finder.services.profile.get_account_profile", new=AsyncMock()) as call:
            with patch.dict(os.environ, PETFINDER_PROFILE_READ_ENABLED="0"):
                await self.run_event(self.state())
            with patch.dict(os.environ, PETFINDER_PROFILE_READ_ENABLED="1"):
                s = self.state()
                s._expires_at = 0
                await self.run_event(s)
            call.assert_not_awaited()

    async def test_logout_clears_profile_and_token_is_private(self):
        s = self.state()
        with patch.dict(os.environ, PETFINDER_PROFILE_READ_ENABLED="1"), patch(
                "Pet_Finder.services.profile.get_account_profile", new=AsyncMock(return_value=fixture("ONG")["data"])):
            await self.run_event(s)
        self.assertEqual(s.account_fields["phone"], "11987654321")
        self.assertNotIn("private-fixture", str(s.dict()))
        s.logout()
        self.assertEqual(s.account_fields, {})

    async def test_inflight_old_session_cannot_overwrite_new_session(self):
        s = self.state()
        async def response(*args):
            s._auth_token = "different-session"
            s.account_fields = {"name": "Current"}
            return fixture("ONG")["data"]
        with patch.dict(os.environ, PETFINDER_PROFILE_READ_ENABLED="1"), patch(
                "Pet_Finder.services.profile.get_account_profile", new=response):
            await self.run_event(s)
        self.assertEqual(s.account_fields, {"name": "Current"})
