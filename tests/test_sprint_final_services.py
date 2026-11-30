import os
import unittest
from unittest.mock import AsyncMock, patch

from Pet_Finder.services import adoptions


class ConventionalAdoptionServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_conventional_request_has_no_expected_revision(self):
        result = {"id": "00000000-0000-0000-0000-000000000001", "pet_id": 1, "revision": 0}
        with patch.dict(os.environ, PETFINDER_CONVENTIONAL_DATA_MODEL="1"), patch.object(
                adoptions, "request_domain", AsyncMock(return_value=result)) as request:
            await adoptions.create_request("synthetic", 1, -1, "Quero conhecer o animal.")
            self.assertNotIn("expected_revision", request.call_args.kwargs["payload"])

    async def test_conventional_transition_has_no_expected_revision(self):
        result = {"id": "00000000-0000-0000-0000-000000000001", "pet_id": 1, "revision": 0}
        with patch.dict(os.environ, PETFINDER_CONVENTIONAL_DATA_MODEL="1"), patch.object(
                adoptions, "request_domain", AsyncMock(return_value=result)) as request:
            await adoptions.transition_request("synthetic", result["id"], 1, -1, "APROVADA")
            self.assertNotIn("expected_revision", request.call_args.kwargs["payload"])

    async def test_completion_is_blocked_before_network(self):
        with patch.object(adoptions, "request_domain", AsyncMock()) as request:
            with self.assertRaises(ValueError):
                await adoptions.transition_request("synthetic", "00000000-0000-0000-0000-000000000001", 1, 0, "CONCLUIDA")
            request.assert_not_called()

    async def test_invalid_or_duplicate_sensitive_inputs_make_no_request(self):
        with patch.dict(os.environ, PETFINDER_CONVENTIONAL_DATA_MODEL="1"), patch.object(
                adoptions, "request_domain", AsyncMock()) as request:
            with self.assertRaises(ValueError):
                await adoptions.create_request("synthetic", 1, -1, "")
            with self.assertRaises(ValueError):
                await adoptions.transition_request("synthetic", "invalid", 1, -1, "CONCLUIDA")
            request.assert_not_called()


if __name__ == "__main__":
    unittest.main()
