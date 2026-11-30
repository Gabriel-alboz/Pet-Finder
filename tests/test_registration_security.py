import unittest
from unittest.mock import AsyncMock, patch
import httpx
import os

from Pet_Finder.register import RegistrationState, registration_page
from Pet_Finder.services.xano import create_account, XanoSignupError


def checksum(prefix):
    if len(prefix) == 9:
        for length in (9, 10):
            digit = (sum(int(prefix[i]) * (length + 1 - i) for i in range(length)) * 10) % 11
            prefix += str(0 if digit == 10 else digit)
    else:
        for weights in ((5,4,3,2,9,8,7,6,5,4,3,2), (6,5,4,3,2,9,8,7,6,5,4,3,2)):
            rem = sum(int(v) * w for v, w in zip(prefix, weights)) % 11
            prefix += str(0 if rem < 2 else 11-rem)
    return prefix


class RegistrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_ascii_policy_matches_backend_before_sending(self):
        for kind in ("ADOTANTE", "ONG"):
            for password in (chr(233) * 7 + "1", "fixture" + chr(0x0661)):
                s = self.prepare(kind)
                prefix = "adopter" if kind == "ADOTANTE" else "ngo"
                getattr(s, "set_" + prefix + "_password")(password)
                getattr(s, "set_" + prefix + "_password_confirmation")(password)
                with patch("Pet_Finder.register.create_account", new=AsyncMock()) as create:
                    await s.submit()
                create.assert_not_awaited()
                self.assertTrue(s.error_message)
    def prepare(self, kind):
        s = RegistrationState(_reflex_internal_init=True)
        s.account_type = kind
        prefix = "adopter" if kind == "ADOTANTE" else "ngo"
        for field, value in dict(name="Fixture", email="fixture@example.invalid", phone="11987654321",
                                 address="Rua fixture", city="Cidade", uf="SP").items():
            setattr(s, prefix + "_" + field, value)
        getattr(s, "set_" + prefix + "_password")("PRIVATE_FIXTURE_1")
        getattr(s, "set_" + prefix + "_password_confirmation")("PRIVATE_FIXTURE_1")
        if kind == "ADOTANTE":
            s.adopter_cpf = checksum("123456789")
            s.adopter_birth_date = "01/01/2000"
        else:
            s.ngo_cnpj = checksum("112223330001")
            s.ngo_description = "Organização fixture"
        return s

    async def test_both_signup_paths_private_credentials_and_no_auto_login(self):
        for kind in ("ADOTANTE", "ONG"):
            s = self.prepare(kind)
            self.assertNotIn("PRIVATE_FIXTURE", str(s.dict()))
            with patch("Pet_Finder.register.create_account", new=AsyncMock()) as create:
                await s.submit()
            create.assert_awaited_once()
            payload = create.call_args.args[0]
            self.assertEqual(payload["account_type"], kind)
            self.assertEqual(payload["password"], "PRIVATE_FIXTURE_1")
            self.assertTrue(s.success_message)
            self.assertEqual(s._adopter_password, "")
            self.assertEqual(s._ngo_password, "")

    async def test_invalid_document_phone_uf_and_confirmation_send_nothing(self):
        for kind in ("ADOTANTE", "ONG"):
            prefix = "adopter" if kind == "ADOTANTE" else "ngo"
            for field, value in ((prefix + "_phone", "123"), (prefix + "_uf", "ZZ"),
                                  (prefix + ("_cpf" if kind == "ADOTANTE" else "_cnpj"), "0" * 14),
                                  ("_" + prefix + "_password_confirmation", "different")):
                s = self.prepare(kind)
                setattr(s, field, value)
                with patch("Pet_Finder.register.create_account", new=AsyncMock()) as create:
                    await s.submit()
                create.assert_not_awaited()
                self.assertTrue(s.error_message)

    async def test_signup_failure_preserves_non_secret_fields_and_clears_password(self):
        s = self.prepare("ONG")
        with patch("Pet_Finder.register.create_account", new=AsyncMock(side_effect=XanoSignupError("Falha segura"))):
            await s.submit()
        self.assertEqual(s.ngo_name, "Fixture")
        self.assertEqual(s._ngo_password, "")
        self.assertEqual(s.error_message, "Falha segura")

    async def test_signup_rejects_insecure_configuration_before_network(self):
        for url in ("", "http://example.test", "https://user:secret@example.test", "https://example.test/?x=1"):
            with patch.dict(os.environ, XANO_API_BASE_URL=url), patch("httpx.AsyncClient") as client:
                with self.assertRaises(XanoSignupError):
                    await create_account({"password": "PRIVATE"})
                client.assert_not_called()

    def test_password_controls_are_not_server_echoed(self):
        with patch("httpx.AsyncClient", side_effect=AssertionError("No network")):
            serialized = str(registration_page())
        self.assertNotIn("adopter_password_rx_state_", serialized)
        self.assertNotIn("ngo_password_rx_state_", serialized)
        for name in ("adopter_password", "adopter_password_confirmation", "ngo_password", "ngo_password_confirmation"):
            self.assertNotIn(name, RegistrationState.base_vars)
