import os
import time
import unittest
from unittest.mock import AsyncMock, patch

from Pet_Finder.auth import LoginState
from Pet_Finder.services.organizations import organizations, get_organization, organization_pets, save_public_settings
from Pet_Finder.services.xano import XanoServiceUnavailable
from Pet_Finder.organizations import OrganizationState


def organization():
    return dict(id=2, name="ONG sintetica", description="Apresentacao publica sintetica", city="Cidade", uf="SP", public_phone="11987654321", public_email="fixture@example.test", available_pets=0)


class OrganizationTests(unittest.IsolatedAsyncioTestCase):
    async def test_owner_detail_does_not_leave_previous_directory_visible(self):
        state = OrganizationState(_reflex_internal_init=True)
        auth = LoginState(_reflex_internal_init=True)
        auth._auth_token, auth._user_id, auth._account_type = "synthetic", 1, "ADOTANTE"
        auth._expires_at, auth._home_verified = time.time() + 60, True
        from Pet_Finder.organizations import card
        state.items = [card({**organization(), "id": 3, "name": "Outra ONG"})]
        with patch.object(OrganizationState, "get_state", AsyncMock(return_value=auth)), patch.dict(os.environ, PETFINDER_ORGANIZATIONS_ENABLED="1", PETFINDER_DISCOVERY_ADVANCED_ENABLED="1"), patch("Pet_Finder.organizations.get_organization", AsyncMock(return_value=organization())):
            _ = [event async for event in state.load(1, 2)]
        self.assertEqual(state.items, [])
        self.assertEqual(state.detail[0].ngo_id, 2)
    async def test_changed_session_discards_directory_response(self):
        state = OrganizationState(_reflex_internal_init=True)
        auth = LoginState(_reflex_internal_init=True)
        auth._auth_token, auth._user_id, auth._account_type = "synthetic", 1, "ADOTANTE"
        auth._expires_at, auth._home_verified = time.time() + 60, True
        async def changed(*args, **kwargs):
            auth._auth_token, auth._user_id = "other-synthetic", 3
            return dict(items=[organization()], has_more=False, next_cursor=None)
        with patch.object(OrganizationState, "get_state", AsyncMock(return_value=auth)), patch.dict(os.environ, PETFINDER_ORGANIZATIONS_ENABLED="1"), patch("Pet_Finder.organizations.organizations", changed):
            _ = [event async for event in state.load()]
        self.assertEqual(state.items, [])
        self.assertEqual(state.detail, [])

    async def test_related_pets_are_available_and_belong_to_the_organization(self):
        from test_pet_service import item
        pet = {**item(), "owner_id": 2}
        data = dict(items=[pet], curPage=1, nextPage=None, itemsTotal=1)
        with patch("Pet_Finder.services.organizations.request_domain", AsyncMock(return_value=data)):
            self.assertEqual((await organization_pets("synthetic", 2))["items"][0]["owner_id"], 2)
        for pet in ({**pet, "owner_id": 3}, {**pet, "status": "PAUSADO"}):
            with patch("Pet_Finder.services.organizations.request_domain", AsyncMock(return_value={**data, "items": [pet]})):
                with self.assertRaises(XanoServiceUnavailable):
                    await organization_pets("synthetic", 2)

    async def test_combined_filters_preserve_public_projection(self):
        data = dict(items=[organization()], has_more=False, next_cursor=None)
        with patch("Pet_Finder.services.organizations.request_domain", AsyncMock(return_value=data)) as call:
            self.assertEqual(await organizations("synthetic", filters={"city": "Cidade", "uf": "SP"}), data)
            self.assertEqual(call.call_args.kwargs["params"], {"cursor": 0, "city": "Cidade", "uf": "SP"})

    async def test_private_fields_or_wrong_identity_are_rejected(self):
        for value in ({**organization(), "cnpj": "synthetic"}, {**organization(), "id": 4}, {**organization(), "available_pets": True},
                      {**organization(), "description": "Documento sintético 12345678901"},
                      {**organization(), "public_email": "invalid"}):
            with patch("Pet_Finder.services.organizations.request_domain", AsyncMock(return_value=value)):
                with self.assertRaises(XanoServiceUnavailable):
                    await get_organization("synthetic", 2)

    async def test_empty_filtered_block_can_advance_without_loading_all_records(self):
        data = dict(items=[], has_more=True, next_cursor=21)
        with patch("Pet_Finder.services.organizations.request_domain", AsyncMock(return_value=data)) as call:
            self.assertEqual(await organizations("synthetic", 50, {"available_only": True}), data)
            self.assertEqual(call.call_args.kwargs["params"], {"cursor": 50, "available_only": "true"})

    async def test_nonprogressing_cursor_and_unavailable_results_are_rejected(self):
        for data in (dict(items=[], has_more=True, next_cursor=50),
                     dict(items=[organization()], has_more=False, next_cursor=1),
                     dict(items=[organization()], has_more=False, next_cursor=None)):
            with patch("Pet_Finder.services.organizations.request_domain", AsyncMock(return_value=data)):
                with self.assertRaises(XanoServiceUnavailable):
                    await organizations("synthetic", 50, {"available_only": True})

    async def test_disabled_directory_makes_no_request(self):
        state = OrganizationState(_reflex_internal_init=True)
        auth = LoginState(_reflex_internal_init=True)
        auth._auth_token, auth._user_id, auth._account_type = "synthetic", 1, "ADOTANTE"
        auth._expires_at, auth._home_verified = time.time() + 60, True
        with patch.object(OrganizationState, "get_state", AsyncMock(return_value=auth)), patch.dict(os.environ, PETFINDER_ORGANIZATIONS_ENABLED="0"), patch("Pet_Finder.organizations.organizations", AsyncMock()) as call:
            _ = [event async for event in state.load()]
            call.assert_not_called()

    async def test_save_public_settings_rejects_invalid_data(self):
        fields = {key: organization()[key] for key in ("name", "description", "city", "uf", "public_phone", "public_email")}
        for changes in ({}, {**fields, "public_phone": "12345"}, {**fields, "public_email": "invalid"}, {**fields, "uf": "NC"}, {**fields, "owner_id": 99}):
            with patch.dict(os.environ, PETFINDER_INSTITUTIONAL_PROFILE_ENABLED="1"):
                with self.assertRaises(ValueError):
                    await save_public_settings("synthetic", changes, True)

    async def test_save_public_settings_accepts_valid_data(self):
        fields = {key: organization()[key] for key in ("name", "description", "city", "uf", "public_phone", "public_email")}
        with patch.dict(os.environ, PETFINDER_INSTITUTIONAL_PROFILE_ENABLED="1"), patch(
                "Pet_Finder.services.organizations.request_domain", AsyncMock(return_value={"saved": True, "id": 2})) as request:
            await save_public_settings("synthetic", fields, True)
            payload = request.call_args.kwargs["payload"]
            self.assertEqual(payload["name"], "ONG sintetica")
            self.assertEqual(payload["published"], True)
            self.assertNotIn("owner_id", payload)

    async def test_conventional_public_profile_save_excludes_identity_and_revision(self):
        fields = {key: organization()[key] for key in ("name", "description", "city", "uf", "public_phone", "public_email")}
        with patch.dict(os.environ, PETFINDER_INSTITUTIONAL_PROFILE_ENABLED="1"), patch(
                "Pet_Finder.services.organizations.request_domain", AsyncMock(return_value={"saved": True, "id": 2})) as request:
            await save_public_settings("synthetic", fields, True)
            payload = request.call_args.kwargs["payload"]
            self.assertNotIn("owner_id", payload)
            self.assertNotIn("expected_revision", payload)
            self.assertEqual(request.call_args.args[3], "ngo/public-profile")

    def test_institutional_profile_has_an_independent_flag(self):
        from Pet_Finder.features import institutional_profile_enabled
        with patch.dict(os.environ, PETFINDER_CONVENTIONAL_DATA_MODEL="1", PETFINDER_INSTITUTIONAL_PROFILE_ENABLED="0"):
            self.assertFalse(institutional_profile_enabled())
        with patch.dict(os.environ, PETFINDER_CONVENTIONAL_DATA_MODEL="0", PETFINDER_INSTITUTIONAL_PROFILE_ENABLED="1"):
            self.assertTrue(institutional_profile_enabled())
