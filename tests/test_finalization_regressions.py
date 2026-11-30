"""Synthetic regression evidence only. No network, credentials or Xano writes."""
import os
import time
import unittest
from unittest.mock import AsyncMock, patch

from Pet_Finder.auth import LoginState
from Pet_Finder.catalog import CatalogState
from Pet_Finder.domain.matching import rank_page
from Pet_Finder.domain.revisions import initial_state, public_pet
from Pet_Finder.domain.pets import EDITABLE
from Pet_Finder.services.organizations import public_fields, save_public_settings
from Pet_Finder.services.xano import XanoServiceUnavailable
from test_pet_quiz_contracts import pet_fixture
from test_pet_service import item


def public_fixture():
    return dict(name="ONG sintética", description="Descrição institucional sintética",
                city="Cidade", uf="SP", public_phone="11987654321", public_email="fixture@example.test")


class FinalizationRegressionTests(unittest.IsolatedAsyncioTestCase):
    def test_public_pet_is_a_closed_projection_even_for_extra_stored_fields(self):
        state = initial_state(1, 10, pet_fixture())
        state["fields"]["private_note"] = "synthetic private marker"
        result = public_pet(state)
        self.assertEqual(set(result), EDITABLE | {"id", "owner_id", "revision"})
        self.assertNotIn("private_note", result)
        self.assertNotIn("requests", result)
        result["suitable_home_types"].append("SYNTHETIC")
        self.assertNotIn("SYNTHETIC", state["fields"]["suitable_home_types"])

    def test_public_phone_context_does_not_disable_free_text_document_detection(self):
        for phone in ("1134567890", "11987654321"):
            self.assertEqual(public_fields({**public_fixture(), "public_phone": phone}, True)["public_phone"], phone)
        for document in ("12345678901", "12345678000190", "123.456.789-01", "12.345.678/0001-90"):
            for field in ("name", "description", "city"):
                with self.subTest(field=field), self.assertRaises(ValueError):
                    public_fields({**public_fixture(), field: "Texto " + document}, True)

    def test_publication_requires_complete_explicit_projection(self):
        self.assertEqual(public_fields({key: "" for key in public_fixture()}, False)["name"], "")
        with self.assertRaises(ValueError):
            public_fields({key: "" for key in public_fixture()}, True)
        with self.assertRaises(ValueError):
            public_fields({**public_fixture(), "cnpj": "synthetic"}, True)
        with self.assertRaises(ValueError):
            public_fields({**public_fixture(), "public_phone": "123"}, True)

    async def test_save_requires_boolean_ack_and_exact_revision(self):
        for ack in ({"saved": 1, "revision": 1}, {"saved": True, "revision": 3}):
            with patch("Pet_Finder.services.organizations.request_domain", AsyncMock(return_value=ack)):
                with self.assertRaises(XanoServiceUnavailable):
                    await save_public_settings("synthetic", public_fixture(), True, 0)

    def test_ranking_is_deterministic_and_places_welfare_blockers_last(self):
        first = {**item(), "id": 2}
        second = {**item(), "id": 1}
        blocked = {**item(), "id": 3, "compatible_children": False}
        values = [blocked, first, second]
        self.assertEqual([row["id"] for row in rank_page({"species": ["CAO"], "has_children": True}, values)], [1, 2, 3])
        self.assertEqual(values[0]["id"], 3)

    async def test_direct_catalog_search_does_not_require_quiz_and_preserves_boolean_filters(self):
        auth = LoginState(_reflex_internal_init=True)
        auth._auth_token, auth._user_id, auth._account_type = "synthetic", 1, "ADOTANTE"
        auth._home_verified, auth._expires_at = True, time.time() + 60
        state = CatalogState(_reflex_internal_init=True)
        state.filters = {"compatible_children": "false", "compatible_animals": "true", "city": "Cidade"}
        state.show_match = True
        response = dict(items=[item()], curPage=1, nextPage=None, itemsTotal=1)
        with patch.object(CatalogState, "get_state", AsyncMock(return_value=auth)), patch.dict(os.environ, PETFINDER_CATALOG_ENABLED="1", PETFINDER_DISCOVERY_ADVANCED_ENABLED="1"), patch("Pet_Finder.catalog.list_pets", AsyncMock(return_value=response)) as request:
            _ = [event async for event in state.search(1, False)]
        self.assertEqual(request.call_args.kwargs["filters"], {"compatible_children": False, "compatible_animals": True, "city": "Cidade"})
        self.assertEqual(state.items[0].pet_id, 1)
