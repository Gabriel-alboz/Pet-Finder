import os
import time
import unittest
from unittest.mock import AsyncMock, patch
from Pet_Finder.auth import LoginState
from Pet_Finder.dashboard import DashboardState, fetch_ngo_dashboard
from Pet_Finder.services.xano import XanoServiceUnavailable


def counters():
    return dict(total_pets=5, available_pets=2, adopted_pets=1, archived_pets=1, paused_pets=1)


class DashboardTests(unittest.IsolatedAsyncioTestCase):
    async def test_home_can_compare_saved_quiz_without_enabling_writes(self):
        from test_pet_service import item
        from test_pet_quiz_contracts import quiz_fixture
        state, user = self.adopter()
        result = dict(items=[item()], curPage=1, nextPage=None, itemsTotal=1)
        with patch.object(DashboardState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_DASHBOARD_ENABLED="1", PETFINDER_CATALOG_ENABLED="1", PETFINDER_QUIZ_ENABLED="0", PETFINDER_QUIZ_READ_ENABLED="1"), patch("Pet_Finder.dashboard.list_pets", AsyncMock(return_value=result)), patch("Pet_Finder.dashboard.quiz_request", AsyncMock(return_value=quiz_fixture())) as quiz:
            _ = [event async for event in state.load_adopter()]
            quiz.assert_awaited_once_with("synthetic")
        self.assertTrue(state.pets[0].match_label)

    def adopter(self):
        state = DashboardState(_reflex_internal_init=True)
        user = LoginState(_reflex_internal_init=True)
        user._auth_token, user._user_id, user._account_type = "synthetic", 1, "ADOTANTE"
        user._expires_at, user._home_verified = time.time() + 60, True
        return state, user

    async def test_adopter_home_uses_available_page_without_requiring_quiz(self):
        from test_pet_service import item
        state, user = self.adopter()
        result = dict(items=[item()], curPage=1, nextPage=None, itemsTotal=1)
        with patch.object(DashboardState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_DASHBOARD_ENABLED="1", PETFINDER_CATALOG_ENABLED="1", PETFINDER_QUIZ_ENABLED="0"), patch("Pet_Finder.dashboard.list_pets", AsyncMock(return_value=result)), patch("Pet_Finder.dashboard.quiz_request", AsyncMock()) as quiz:
            _ = [event async for event in state.load_adopter()]
            quiz.assert_not_awaited()
        self.assertEqual(state.pets[0].pet_id, 1)
        self.assertEqual(state.pets[0].match_label, "")

    async def test_adopter_session_change_avoids_additional_quiz_call_and_discards_pets(self):
        from test_pet_service import item
        state, user = self.adopter()
        async def changed(*args, **kwargs):
            user._auth_token = "other-synthetic"
            return dict(items=[item()], curPage=1, nextPage=None, itemsTotal=1)
        with patch.object(DashboardState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_DASHBOARD_ENABLED="1", PETFINDER_CATALOG_ENABLED="1", PETFINDER_QUIZ_ENABLED="1"), patch("Pet_Finder.dashboard.list_pets", changed), patch("Pet_Finder.dashboard.quiz_request", AsyncMock()) as quiz:
            _ = [event async for event in state.load_adopter()]
            quiz.assert_not_awaited()
        self.assertEqual(state.pets, [])

    async def test_quiz_failure_does_not_leak_errors_after_session_change(self):
        from test_pet_service import item
        for changed in (False, True):
            state, user = self.adopter()
            async def failed(*args, **kwargs):
                if changed:
                    user._auth_token = "other-synthetic"
                raise RuntimeError("PRIVATE_MARKER")
            result = dict(items=[item()], curPage=1, nextPage=None, itemsTotal=1)
            with patch.object(DashboardState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_DASHBOARD_ENABLED="1", PETFINDER_CATALOG_ENABLED="1", PETFINDER_QUIZ_ENABLED="1"), patch("Pet_Finder.dashboard.list_pets", AsyncMock(return_value=result)), patch("Pet_Finder.dashboard.quiz_request", failed):
                _ = [event async for event in state.load_adopter()]
            self.assertNotIn("PRIVATE_MARKER", state.error)
            self.assertEqual(len(state.pets), 0 if changed else 1)
            if changed:
                self.assertEqual(state.error, "")
                self.assertFalse(state.adopter_loaded)

    async def test_partition_rejects_inconsistent_or_extra_values(self):
        for bad in ({**counters(), "available_pets": 3}, {**counters(), "paused_pets": True}, {**counters(), "email": "synthetic"}):
            with patch("Pet_Finder.dashboard.request_domain", AsyncMock(return_value=bad)):
                with self.assertRaises(XanoServiceUnavailable):
                    await fetch_ngo_dashboard("synthetic")

    async def test_valid_real_response_is_preserved(self):
        with patch("Pet_Finder.dashboard.request_domain", AsyncMock(return_value=counters())):
            self.assertEqual(await fetch_ngo_dashboard("synthetic"), counters())

    async def test_adopter_does_not_request_ngo_metrics(self):
        state = DashboardState(_reflex_internal_init=True)
        user = LoginState(_reflex_internal_init=True)
        user._auth_token, user._user_id, user._account_type = "synthetic", 1, "ADOTANTE"
        user._expires_at, user._home_verified = time.time() + 60, True
        with patch.object(DashboardState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_DASHBOARD_ENABLED="1"), patch("Pet_Finder.dashboard.fetch_ngo_dashboard", AsyncMock()) as request:
            _ = [event async for event in state.load()]
            request.assert_not_called()

    async def test_session_change_discards_metrics(self):
        state = DashboardState(_reflex_internal_init=True)
        user = LoginState(_reflex_internal_init=True)
        user._auth_token, user._user_id, user._account_type = "synthetic", 1, "ONG"
        user._expires_at, user._home_verified = time.time() + 60, True
        async def changed(*args):
            user._auth_token = "new-synthetic"
            return counters()
        with patch.object(DashboardState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_DASHBOARD_ENABLED="1"), patch("Pet_Finder.dashboard.fetch_ngo_dashboard", changed):
            _ = [event async for event in state.load()]
        self.assertEqual(state.counters, {})
