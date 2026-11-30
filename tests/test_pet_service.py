import copy
import unittest
from unittest.mock import AsyncMock, patch

from Pet_Finder.services import pets
from Pet_Finder.services.xano import XanoServiceUnavailable
from test_pet_quiz_contracts import pet_fixture


def item():
    return {**pet_fixture(), "status": "DISPONIVEL", "id": 1, "owner_id": 10, "revision": 0}


class PetServiceTests(unittest.IsolatedAsyncioTestCase):
    def test_pagination_diagnostic_identifies_field_without_leaking_values(self):
        good = dict(items=[], curPage=1, nextPage=None, itemsTotal=0)
        for changes, diagnostic in [({"curPage": "PRIVATE"}, "curPage tipo str"),
                                    ({"itemsTotal": None}, "itemsTotal tipo NoneType"),
                                    ({"items": "PRIVATE"}, "items tipo str"),
                                    ({"nextPage": 0}, "nextPage tipo ou valor inválido"),
                                    ({"PRIVATE": "PRIVATE"}, "chaves adicionais")]:
            with self.subTest(changes=changes), self.assertRaises(XanoServiceUnavailable) as error:
                pets.pet_page({**good, **changes}, 1, owned=True)
            self.assertIn(diagnostic, str(error.exception))
            self.assertNotIn("PRIVATE", str(error.exception))

    def test_non_object_data_diagnostic_is_sanitized(self):
        for value, kind in [(None, "null"), ("PRIVATE", "texto")]:
            with self.subTest(kind=kind), self.assertRaises(XanoServiceUnavailable) as error:
                pets.pet_page(value, 1, owned=True)
            self.assertIn("data tipo " + kind, str(error.exception))
            self.assertNotIn("PRIVATE", str(error.exception))

    async def test_list_envelope_preserves_metadata_and_validates_pets(self):
        paused = {**item(), "status": "PAUSADO"}
        archived = {**item(), "id": 2, "status": "ARQUIVADO"}
        for values in ([paused, archived], []):
            body = {"data": values, "curPage": 1, "nextPage": None, "itemsTotal": len(values), "perPage": 20}
            with patch.dict("os.environ", {"XANO_PETS_API_BASE_URL": "https://example.org"}), patch.object(pets, "_auth_json", AsyncMock(return_value=body)):
                result = await pets.list_pets("synthetic", owned=True)
            self.assertEqual(result, {"items": values, "curPage": 1, "nextPage": None, "itemsTotal": len(values)})

    async def test_list_without_metadata_does_not_invent_pagination(self):
        for values in ([{**item(), "status": "PAUSADO"}], []):
            with patch.object(pets, "_request", AsyncMock(return_value=values)):
                result = await pets.list_pets("synthetic", owned=True)
            self.assertEqual(result["items"], values)
            self.assertIsNone(result["itemsTotal"])
            self.assertIsNone(result["nextPage"])
            self.assertTrue(result["paginationUnknown"])

    async def test_array_does_not_bypass_validation(self):
        for values, owned in [([{**item(), "email": "private"}], True), ([{**item(), "status": "PAUSADO"}], False), ([item(), item()], True)]:
            with patch.object(pets, "_request", AsyncMock(return_value=values)), self.assertRaises(XanoServiceUnavailable):
                await pets.list_pets("synthetic", owned=owned)

    async def test_native_xano_pagination_and_paused_owned_pet(self):
        pet = {**item(), "status": "PAUSADO"}
        data = dict(items=[pet], itemsReceived=1, curPage=1, nextPage=None,
                    prevPage=None, offset=0, perPage=20, itemsTotal=1, pageTotal=1)
        with patch.object(pets, "_request", AsyncMock(return_value=data)):
            result = await pets.list_pets("synthetic", owned=True)
        self.assertEqual(result, dict(items=[pet], curPage=1, nextPage=None, itemsTotal=1))

    async def test_combined_filters_bounded_page(self):
        data = dict(items=[item()], curPage=2, nextPage=3, itemsTotal=45)
        with patch.object(pets, "_request", AsyncMock(return_value=data)) as request:
            result = await pets.list_pets("synthetic", page=2, filters={"species": "CAO", "compatible_children": False})
            self.assertEqual(result, data)
            self.assertEqual(request.call_args.kwargs["params"],
                             {"page": 2, "per_page": 20, "species": "CAO", "compatible_children": "false"})

    async def test_private_extra_unavailable_duplicate_and_bad_page_rejected(self):
        good = dict(items=[item()], curPage=1, nextPage=None, itemsTotal=1)
        bad = []
        for fields in ({"email": "synthetic"}, {"status": "ADOTADO"}, {"id": True}):
            bad.append({**good, "items": [{**item(), **fields}]})
        bad += [{**good, "nextPage": 1}, {**good, "items": [item(), item()]}, {**good, "curPage": True}]
        for data in bad:
            with patch.object(pets, "_request", AsyncMock(return_value=data)):
                with self.assertRaises(XanoServiceUnavailable):
                    await pets.list_pets("synthetic")

    async def test_detail_must_match_requested_identity(self):
        with patch.object(pets, "_request", AsyncMock(return_value=item())):
            with self.assertRaises(XanoServiceUnavailable):
                await pets.get_pet("synthetic", 2)

    async def test_save_carries_revision_and_no_owner_input(self):
        with patch.object(pets, "_request", AsyncMock(return_value={"id": 1, "revision": 5})) as request:
            await pets.save_pet("synthetic", pet_fixture(), pet_id=1, expected_revision=4)
            self.assertEqual(request.call_args.kwargs["payload"]["expected_revision"], 4)
            self.assertNotIn("owner_id", request.call_args.kwargs["payload"])
        with patch.object(pets, "_request", AsyncMock(return_value={"id": 1, "revision": 4})):
            with self.assertRaises(XanoServiceUnavailable):
                await pets.save_pet("synthetic", pet_fixture(), pet_id=1, expected_revision=4)

    async def test_invalid_inputs_do_not_make_request(self):
        with patch.object(pets, "_request", AsyncMock()) as request:
            for filters in ({"owner_id": 10}, {"compatible_children": "false"}):
                with self.assertRaises(ValueError):
                    await pets.list_pets("synthetic", filters=filters)
            with self.assertRaises(ValueError):
                await pets.save_pet("synthetic", pet_fixture(), pet_id=1)
            request.assert_not_called()

    async def test_unconfigured_backend_fails_closed_without_http(self):
        with patch.dict("os.environ", {"XANO_PETS_API_BASE_URL": ""}), patch.object(pets.httpx, "AsyncClient") as client:
            with self.assertRaises(XanoServiceUnavailable):
                await pets.list_pets("synthetic")
            client.assert_not_called()

    async def test_conventional_save_excludes_critical_and_identity_fields(self):
        with patch.dict("os.environ", {"PETFINDER_CONVENTIONAL_DATA_MODEL": "1"}), patch.object(
                pets, "_request", AsyncMock(return_value={"id": 1})) as request:
            await pets.save_pet("synthetic", pet_fixture(), pet_id=1)
            payload = request.call_args.kwargs["payload"]
            self.assertNotIn("status", payload)
            self.assertNotIn("owner_id", payload)
            self.assertNotIn("expected_revision", payload)
            self.assertEqual(request.call_args.args[1:3], ("PATCH", "ngo/pets/1/details"))

    async def test_conventional_availability_is_isolated_and_allowlisted(self):
        with patch.object(pets, "_request", AsyncMock(return_value={"id": 1, "status": "PAUSADO"})) as request:
            await pets.set_pet_availability("synthetic", 1, "PAUSADO")
            self.assertEqual(request.call_args.kwargs["payload"], {"status": "PAUSADO"})
        with patch.object(pets, "_request", AsyncMock()) as request:
            with self.assertRaises(ValueError):
                await pets.set_pet_availability("synthetic", 1, "ADOTADO")
            request.assert_not_called()
