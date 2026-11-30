import os
import time
import unittest
from unittest.mock import AsyncMock, patch
from Pet_Finder.auth import LoginState
from Pet_Finder.pet_management import PetManagementState, PetFormError, decode_form, encode_fields
from Pet_Finder.domain.pets import COMMON_EDITABLE
from test_pet_quiz_contracts import pet_fixture


class PetEditorTests(unittest.IsolatedAsyncioTestCase):
    def test_nullable_values_and_newborn_age_roundtrip(self):
        value = {**pet_fixture(), "age_months": 0, "suitable_home_types": ["CASA"], "vaccinated": False}
        value_common = {key: value[key] for key in COMMON_EDITABLE}
        encoded = encode_fields(value)
        self.assertEqual(encoded["age_months"], "0")
        self.assertEqual(decode_form(encoded), value_common)

    def test_form_rejects_identity_injection_and_invalid_numbers(self):
        value = encode_fields(pet_fixture())
        for changes in ({"owner_id": "1"}, {"weight_kg": "nan"}, {"age_months": "1.5"}, {"status": "ADOTADO"}):
            with self.assertRaises((ValueError, KeyError)):
                decode_form({**value, **changes})

    def test_form_reports_each_invalid_field_and_accepts_empty_optional_values(self):
        values = encode_fields(pet_fixture())
        self.assertEqual(decode_form({**values, "weight_kg": "", "age_months": "", "vaccinated": ""})["vaccinated"], None)
        with self.assertRaises(PetFormError) as caught:
            decode_form({**values, "name": " ", "city": "", "uf": "ZZ", "weight_kg": "0", "species": "invalid"})
        self.assertEqual(set(caught.exception.errors), {"name", "city", "uf", "weight_kg", "species"})

    def test_photo_upload_is_not_a_child_of_the_pet_form(self):
        import reflex as rx
        from reflex_components_radix.primitives.form import Form
        from Pet_Finder.pet_management import pet_management_view
        with patch.dict(os.environ, PETFINDER_PET_PHOTOS_ENABLED="1"):
            root = pet_management_view(lambda title, description: rx.text(title))
        def walk(component):
            yield component
            for child in getattr(component, "children", []):
                yield from walk(child)
        forms = [component for component in walk(root) if isinstance(component, Form)]
        self.assertEqual(len(forms), 1)
        self.assertNotIn("pet-photo", str(forms[0]))

    async def test_validation_errors_preserve_values_and_never_save(self):
        state, user = self.pair()
        state.editing = True
        entered = {**encode_fields(pet_fixture()), "name": "", "weight_kg": "0"}
        with patch.object(PetManagementState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_PET_MANAGEMENT_ENABLED="1"), patch("Pet_Finder.pet_management.save_pet", AsyncMock()) as save:
            _ = [event async for event in state.submit(entered)]
        self.assertEqual(set(state.field_errors), {"name", "weight_kg"})
        self.assertTrue(state.editing)
        self.assertEqual(entered["weight_kg"], "0")
        self.assertEqual(state.fields["weight_kg"], "0")
        self.assertEqual(state.fields["city"], entered["city"])
        save.assert_not_awaited()

    async def test_valid_create_does_not_require_photo_when_photo_feature_is_enabled(self):
        for photos_enabled in ("0", "1"):
            state, user = self.pair()
            state.editing = True
            with self.subTest(photos_enabled=photos_enabled), patch.object(PetManagementState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_PET_MANAGEMENT_ENABLED="1", PETFINDER_CONVENTIONAL_DATA_MODEL="1", PETFINDER_PET_PHOTOS_ENABLED=photos_enabled), patch("Pet_Finder.pet_management.save_pet", AsyncMock(return_value={"id": 5})) as save:
                _ = [event async for event in state.submit(encode_fields(pet_fixture()))]
                save.assert_awaited_once()
                self.assertNotIn("pet_photo", save.call_args.args[1])
                self.assertEqual(state.notice, "Animal salvo.")
                self.assertEqual(state.editing_existing, photos_enabled == "1")

    def pair(self, kind="ONG"):
        user = LoginState(_reflex_internal_init=True)
        user._auth_token, user._user_id, user._account_type = "synthetic", 10, kind
        user._expires_at, user._home_verified = time.time() + 60, True
        state = PetManagementState(_reflex_internal_init=True)
        state._token, state._owner = user._auth_token, user._user_id
        return state, user

    async def test_adopter_cannot_submit_pet(self):
        state, user = self.pair("ADOTANTE")
        state.editing = True
        with patch.object(PetManagementState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_PET_MANAGEMENT_ENABLED="1"), patch("Pet_Finder.pet_management.save_pet", AsyncMock()) as write:
            _ = [event async for event in state.submit(encode_fields(pet_fixture()))]
            write.assert_not_called()

    async def test_other_ngo_pet_is_not_loaded_into_editor(self):
        state, user = self.pair()
        other = {**pet_fixture(), "owner_id": 20, "id": 1, "revision": 0}
        with patch.object(PetManagementState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_PET_MANAGEMENT_ENABLED="1"), patch("Pet_Finder.pet_management.get_pet", AsyncMock(return_value=other)):
            _ = [event async for event in state.edit_pet(1)]
        self.assertFalse(state.editing)
        self.assertEqual(state.fields, {})

    async def test_other_ngo_pet_is_not_exposed_or_used_for_photo_lookup(self):
        from test_pet_service import item
        state, user = self.pair()
        result = dict(items=[{**item(), "owner_id": 20}], curPage=1, nextPage=None, itemsTotal=1)
        with patch.object(PetManagementState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_PET_MANAGEMENT_ENABLED="1", PETFINDER_PET_PHOTOS_ENABLED="1"), patch("Pet_Finder.pet_management.list_pets", AsyncMock(return_value=result)), patch("Pet_Finder.pet_management.get_pet_photos", AsyncMock()) as photos:
            _ = [event async for event in state.load(1)]
        self.assertEqual(state.items, [])
        photos.assert_not_awaited()

    async def test_photo_not_uploaded_after_session_changes_during_validation(self):
        state, user = self.pair()
        state.editing, state._pet_id = True, 4
        async def stale_upload(_):
            user._auth_token, user._user_id = "new-session", 20
            return object()
        with patch.object(PetManagementState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_PET_MANAGEMENT_ENABLED="1", PETFINDER_PET_PHOTOS_ENABLED="1"), patch("Pet_Finder.pet_management.read_pet_upload", stale_upload), patch("Pet_Finder.pet_management.upload_pet_photo", AsyncMock()) as upload:
            _ = [event async for event in state.upload_photo([object()])]
        upload.assert_not_awaited()

    async def test_editor_error_keeps_values_and_sends_expected_revision(self):
        state, user = self.pair()
        state.editing, state._pet_id, state._revision = True, 3, 8
        state.fields = encode_fields(pet_fixture())
        with patch.object(PetManagementState, "get_state", AsyncMock(return_value=user)), patch.dict(os.environ, PETFINDER_PET_MANAGEMENT_ENABLED="1"), patch("Pet_Finder.pet_management.save_pet", AsyncMock(side_effect=TimeoutError("PRIVATE_BODY"))) as write:
            _ = [event async for event in state.submit(state.fields)]
            self.assertEqual(write.call_args.kwargs, {"pet_id": 3, "expected_revision": 8})
        self.assertEqual(state.fields, encode_fields(pet_fixture()))
        self.assertNotIn("PRIVATE_BODY", state.error)
