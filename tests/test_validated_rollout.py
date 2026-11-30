import os
import time
import unittest
from unittest.mock import AsyncMock, patch

from Pet_Finder.auth import LoginState
from Pet_Finder.catalog import CatalogState, _card
from Pet_Finder.organizations import PublicOrganizationState
from Pet_Finder.pet_management import PetManagementState, encode_fields
from Pet_Finder.services.pets import save_pet
from Pet_Finder.services.xano import XanoServiceUnavailable, XanoSessionExpired
from test_pet_service import item
from test_pet_quiz_contracts import pet_fixture


def auth(kind="ONG"):
    user = LoginState(_reflex_internal_init=True)
    user._auth_token, user._user_id, user._account_type = "synthetic", 10, kind
    user._expires_at, user._home_verified = time.time() + 60, True
    return user


class RolloutTests(unittest.IsolatedAsyncioTestCase):
    async def test_advanced_catalog_events_never_call_backend_when_not_accepted(self):
        state, user = CatalogState(_reflex_internal_init=True), auth("ADOTANTE")
        with patch.object(CatalogState, "get_state", AsyncMock(return_value=user)), patch.dict(
                os.environ, PETFINDER_CATALOG_ENABLED="1", PETFINDER_DISCOVERY_ADVANCED_ENABLED="0"), patch(
                "Pet_Finder.catalog.list_pets", AsyncMock()) as listing, patch(
                "Pet_Finder.catalog.get_pet", AsyncMock()) as detail:
            _ = [e async for e in state.search(page=2)]
            _ = [e async for e in state.search(compare=True)]
            _ = [e async for e in state.open_detail(1)]
        listing.assert_not_awaited()
        detail.assert_not_awaited()

    async def test_read_only_institution_cannot_submit_even_by_direct_event(self):
        state = PublicOrganizationState(_reflex_internal_init=True)
        with patch.object(PublicOrganizationState, "get_state", AsyncMock(return_value=auth())), patch.dict(
                os.environ, PETFINDER_ORGANIZATION_READ_ENABLED="1", PETFINDER_ORGANIZATION_WRITE_ENABLED="0"), patch(
                "Pet_Finder.organizations.save_public_settings", AsyncMock()) as write:
            _ = [e async for e in state.submit({})]
        write.assert_not_awaited()

    async def test_read_only_pet_management_cannot_open_new_editor(self):
        state = PetManagementState(_reflex_internal_init=True)
        with patch.object(PetManagementState, "get_state", AsyncMock(return_value=auth())), patch.dict(
                os.environ, PETFINDER_PET_MANAGEMENT_READ_ENABLED="1", PETFINDER_PET_MANAGEMENT_ENABLED="0"):
            await state.new_pet()
        self.assertFalse(state.editing)

    async def test_pet_timeout_preserves_intent_and_blocks_second_create(self):
        state, user = PetManagementState(_reflex_internal_init=True), auth()
        state._token, state._owner, state.editing = user._auth_token, user._user_id, True
        fields = encode_fields(pet_fixture())
        with patch.object(PetManagementState, "get_state", AsyncMock(return_value=user)), patch.dict(
                os.environ, PETFINDER_PET_MANAGEMENT_ENABLED="1"), patch(
                "Pet_Finder.pet_management.save_pet", AsyncMock(side_effect=TimeoutError("PRIVATE"))) as write:
            _ = [e async for e in state.submit(fields)]
            _ = [e async for e in state.submit(fields)]
            await state.new_pet()
        self.assertEqual(write.await_count, 1)
        self.assertTrue(state.outcome_uncertain)
        self.assertEqual(state.fields, fields)
        self.assertEqual(state._pending_fields, pet_fixture())
        self.assertNotIn("PRIVATE", state.error)

    async def test_reconciliation_requires_owned_listed_pet_and_exact_pending_fields(self):
        state, user = PetManagementState(_reflex_internal_init=True), auth()
        value = item()
        state._token, state._owner = user._auth_token, user._user_id
        state.outcome_uncertain, state._pending_fields = True, {k: value[k] for k in pet_fixture()}
        state.items = [_card(value)]
        with patch.object(PetManagementState, "get_state", AsyncMock(return_value=user)), patch.dict(
                os.environ, PETFINDER_PET_MANAGEMENT_READ_ENABLED="1"), patch(
                "Pet_Finder.pet_management.get_pet", AsyncMock(return_value={**value, "owner_id": 99})):
            _ = [e async for e in state.reconcile_existing_pet(1)]
        self.assertTrue(state.outcome_uncertain)
        with patch.object(PetManagementState, "get_state", AsyncMock(return_value=user)), patch.dict(
                os.environ, PETFINDER_PET_MANAGEMENT_READ_ENABLED="1"), patch(
                "Pet_Finder.pet_management.get_pet", AsyncMock(return_value=value)), patch(
                "Pet_Finder.pet_management.save_pet", AsyncMock()) as write:
            _ = [e async for e in state.reconcile_existing_pet(1)]
        self.assertFalse(state.outcome_uncertain)
        self.assertFalse(state.editing)
        write.assert_not_awaited()

    async def test_create_ack_must_confirm_initial_revision(self):
        with patch("Pet_Finder.services.pets._request", AsyncMock(return_value={"id": 1, "revision": 3})):
            with self.assertRaises(XanoServiceUnavailable):
                await save_pet("synthetic", pet_fixture())

    async def test_profile_read_cannot_replace_form_during_save(self):
        state = auth()
        state.profile_saving, state.account_fields = True, {"name": "Fixture"}
        with patch.dict(os.environ, PETFINDER_PROFILE_READ_ENABLED="1"), patch(
                "Pet_Finder.services.profile.get_account_profile", AsyncMock()) as read:
            _ = [e async for e in state.load_account_profile()]
        read.assert_not_awaited()
        self.assertEqual(state.account_fields, {"name": "Fixture"})

    async def test_stale_profile_save_cannot_expire_new_generation_with_same_token(self):
        state = auth()
        async def stale(*args):
            state._profile_request_id += 1
            state.profile_error = "Current generation"
            raise XanoSessionExpired()
        with patch.dict(os.environ, PETFINDER_PROFILE_WRITE_ENABLED="1", PETFINDER_PROFILE_READ_ENABLED="1"), patch(
                "Pet_Finder.services.profile.update_account_profile", stale):
            _ = [e async for e in state.save_account_profile({"name": "Fixture"})]
        self.assertEqual(state._auth_token, "synthetic")
        self.assertEqual(state.profile_error, "Current generation")

    async def test_profile_ack_queues_read_after_releasing_save_lock(self):
        state = auth()
        with patch.dict(os.environ, PETFINDER_PROFILE_WRITE_ENABLED="1", PETFINDER_PROFILE_READ_ENABLED="1"), patch(
                "Pet_Finder.services.profile.update_account_profile", AsyncMock()):
            events = [e async for e in state.save_account_profile({"name": "Fixture"})]
        self.assertFalse(state.profile_saving)
        self.assertIn("load_account_profile", str(events))
