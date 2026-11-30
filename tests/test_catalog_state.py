import os
import time
import unittest
from unittest.mock import AsyncMock, patch
from Pet_Finder.auth import LoginState
from Pet_Finder.catalog import CatalogState, _card
from Pet_Finder.services.xano import XanoSessionExpired
from test_pet_service import item


class CatalogStateTests(unittest.IsolatedAsyncioTestCase):
    def test_match_uses_attributes_and_reports_missing_data_and_blockers(self):
        matched = _card(item(), {"species": ["CAO"], "sizes": ["PEQUENO"]})
        self.assertIn("100% de compatibilidade", matched.match_label)
        self.assertIn("35% de cobertura", matched.match_label)
        missing = _card(item(), {})
        self.assertIn("insuficientes", missing.match_label)
        blocked = _card({**item(), "compatible_children": False}, {"has_children": True})
        self.assertIn("Não recomendado", blocked.match_label)
        self.assertTrue(blocked.match_reasons)

    def pair(self):
        auth = LoginState(_reflex_internal_init=True)
        auth._auth_token, auth._user_id, auth._account_type = "synthetic", 1, "ADOTANTE"
        auth._expires_at, auth._home_verified = time.time() + 60, True
        state = CatalogState(_reflex_internal_init=True)
        return state, auth

    async def run_search(self, state, auth):
        with patch.object(CatalogState, "get_state", AsyncMock(return_value=auth)):
            return [event async for event in state.search()]

    async def test_disabled_catalog_never_calls_backend(self):
        state, auth = self.pair()
        with patch.dict(os.environ, PETFINDER_CATALOG_ENABLED="0"), patch("Pet_Finder.catalog.list_pets", AsyncMock()) as request:
            await self.run_search(state, auth)
            request.assert_not_awaited()
        self.assertEqual(state.items, [])

    async def test_session_changed_during_request_discards_response(self):
        state, auth = self.pair()
        async def changed(*args, **kwargs):
            auth._auth_token = "other-synthetic"
            return dict(items=[item()], curPage=1, nextPage=None, itemsTotal=1)
        with patch.dict(os.environ, PETFINDER_CATALOG_ENABLED="1"), patch("Pet_Finder.catalog.list_pets", changed):
            await self.run_search(state, auth)
        self.assertEqual(state.items, [])

    async def test_photo_is_attached_to_matching_pet_and_stale_session_is_rejected(self):
        state, auth = self.pair()
        result = dict(items=[item()], curPage=1, nextPage=None, itemsTotal=1)
        with patch.dict(os.environ, PETFINDER_CATALOG_ENABLED="1", PETFINDER_PET_PHOTOS_ENABLED="1"), patch("Pet_Finder.catalog.list_pets", AsyncMock(return_value=result)), patch("Pet_Finder.catalog.get_pet_photos", AsyncMock(return_value={1: "https://example.test/vault/photo.jpg"})):
            await self.run_search(state, auth)
        self.assertEqual(state.items[0].photo_url, "https://example.test/vault/photo.jpg")
        async def changed(*args, **kwargs):
            auth._auth_token = "other-synthetic"
            return {1: "https://example.test/vault/photo.jpg"}
        with patch.dict(os.environ, PETFINDER_CATALOG_ENABLED="1", PETFINDER_PET_PHOTOS_ENABLED="1"), patch("Pet_Finder.catalog.list_pets", AsyncMock(return_value=result)), patch("Pet_Finder.catalog.get_pet_photos", changed):
            await self.run_search(state, auth)
        self.assertEqual(state.items, [])

    async def test_expiry_clears_state_and_redirects(self):
        state, auth = self.pair()
        with patch.dict(os.environ, PETFINDER_CATALOG_ENABLED="1"), patch("Pet_Finder.catalog.list_pets", AsyncMock(side_effect=XanoSessionExpired())):
            events = await self.run_search(state, auth)
        self.assertEqual(auth._auth_token, "")
        self.assertEqual(state.items, [])
        self.assertIn("/login", str(events))

    async def test_result_and_safe_error(self):
        state, auth = self.pair()
        with patch.dict(os.environ, PETFINDER_CATALOG_ENABLED="1"), patch("Pet_Finder.catalog.list_pets", AsyncMock(return_value=dict(items=[item()], curPage=1, nextPage=None, itemsTotal=1))):
            await self.run_search(state, auth)
        self.assertEqual(state.items[0].pet_id, 1)
        with patch.dict(os.environ, PETFINDER_CATALOG_ENABLED="1"), patch("Pet_Finder.catalog.list_pets", AsyncMock(side_effect=RuntimeError("PRIVATE_RESPONSE"))):
            await self.run_search(state, auth)
        self.assertEqual(state.items, [])
        self.assertNotIn("PRIVATE_RESPONSE", state.error)
        self.assertFalse(state.loading)
