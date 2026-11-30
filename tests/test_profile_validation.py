"""Synthetic regressions; no production records or HTTP requests."""

import contextlib
import copy
import importlib.util
import io
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

from scripts.profile_validation import phone_valid, validate_profile


def fixture(kind):
    data = dict(id=1, name="Fixture", email=None, account_type=kind,
                phone="11987654321", address="", city="", uf="",
                adopter_profile=None, ngo_profile=None)
    if kind == "ONG":
        data["ngo_profile"] = dict(cnpj_masked="**.***.***/****-00", description="")
    else:
        data["adopter_profile"] = dict(
            cpf_masked="***.***.***-00", about_me="",
            adoption_preferences=dict(species=[], sizes=[], age_ranges=[],
                                      preferred_sex=None, preferred_city="", preferred_uf="", description=""),
            consents=dict(discoverable_by_ngos=False, allow_ngo_contact=False))
    return {"data": data}


class ProfileValidationTests(unittest.TestCase):
    def test_both_profiles_with_ten_eleven_and_empty_phone(self):
        for kind in ("ADOTANTE", "ONG"):
            for phone in ("1134567890", "11987654321", ""):
                with self.subTest(kind=kind, phone_length=len(phone)):
                    body = fixture(kind)
                    body["data"]["phone"] = phone
                    self.assertEqual(validate_profile(body, kind), [])

    def test_invalid_phone_formats_are_not_silently_exempted(self):
        for phone in (None, 123, "1" * 9, "1" * 12, "1" * 14,
                      "(11) 98765-4321", " 11987654321", "１" * 11,
                      "123.456.789-00", "11987654321 texto"):
            body = fixture("ONG")
            body["data"]["phone"] = phone
            self.assertFalse(phone_valid(phone))
            self.assertIn(("TELEFONE", "$.data.phone"), validate_profile(body, "ONG"))
        body["data"]["phone"] = "1" * 14
        self.assertIn(("PADROES_DOCUMENTAIS", "$.data.phone"), validate_profile(body, "ONG"))

    def test_raw_documents_in_free_text_both_profiles(self):
        # Deliberately synthetic patterns; detection does not rely on valid checksums.
        for kind in ("ADOTANTE", "ONG"):
            for document in ("1" * 11, "2" * 14, "123.456.789-00", "12.345.678/0001-00"):
                body = fixture(kind)
                active = "ngo_profile" if kind == "ONG" else "adopter_profile"
                key = "description" if kind == "ONG" else "about_me"
                body["data"][active][key] = "Fixture " + document
                self.assertIn(("PADROES_DOCUMENTAIS", "$.data." + active + "." + key),
                              validate_profile(body, kind))

    def test_no_exception_for_phone_named_key_in_free_text_object(self):
        body = fixture("ONG")
        body["data"]["ngo_profile"]["phone"] = "1" * 11
        findings = validate_profile(body, "ONG")
        target = "$.data.ngo_profile.<campo_nao_permitido>"
        self.assertIn(("ALLOWLIST", target), findings)
        self.assertIn(("PADROES_DOCUMENTAIS", target), findings)

    def test_preferences_lists_and_description_are_scanned(self):
        for key, value, suffix in (("description", "1" * 11, ""),
                                   ("species", ["2" * 14], "[]")):
            body = fixture("ADOTANTE")
            body["data"]["adopter_profile"]["adoption_preferences"][key] = value
            self.assertIn(("PADROES_DOCUMENTAIS",
                           "$.data.adopter_profile.adoption_preferences." + key + suffix),
                          validate_profile(body, "ADOTANTE"))

    def test_masks_valid_null_and_invalid(self):
        for kind, active, key in (("ONG", "ngo_profile", "cnpj_masked"),
                                   ("ADOTANTE", "adopter_profile", "cpf_masked")):
            body = fixture(kind)
            self.assertEqual(validate_profile(body, kind), [])
            body["data"][active][key] = None
            self.assertEqual(validate_profile(body, kind), [])
            for mask in ("", "***-000", "1" * 11, "2" * 14, 10, "***.***.***-００"):
                body["data"][active][key] = mask
                self.assertIn(("MASCARAS", "$.data." + active + "." + key),
                              validate_profile(body, kind))

    def test_extra_fields_hidden_at_every_object_level(self):
        body = fixture("ADOTANTE")
        objects = [body, body["data"], body["data"]["adopter_profile"],
                   body["data"]["adopter_profile"]["adoption_preferences"],
                   body["data"]["adopter_profile"]["consents"]]
        for obj in objects:
            obj["PRIVATE_MARKER"] = "PRIVATE_VALUE"
        findings = validate_profile(body, "ADOTANTE")
        self.assertEqual(sum(c == "ALLOWLIST" for c, _ in findings), 5)
        self.assertNotIn("PRIVATE_MARKER", repr(findings))
        self.assertNotIn("PRIVATE_VALUE", repr(findings))

    def test_structure_does_not_raise_on_malformed_json(self):
        for body in (None, [], "text", {}, {"data": []}, {"data": {}}):
            self.assertTrue(any(c == "ESTRUTURA_JSON" for c, _ in validate_profile(body, "ONG")))

    def test_opposite_profile_and_missing_keys(self):
        body = fixture("ONG")
        body["data"]["adopter_profile"] = {}
        del body["data"]["ngo_profile"]["cnpj_masked"]
        findings = validate_profile(body, "ONG")
        self.assertIn(("ESTRUTURA_JSON", "$.data.adopter_profile"), findings)
        self.assertIn(("ALLOWLIST", "$.data.ngo_profile"), findings)

    def test_checks_do_not_mutate_or_print_response(self):
        body = fixture("ONG")
        original = copy.deepcopy(body)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            validate_profile(body, "ONG")
        self.assertEqual(output.getvalue(), "")
        self.assertEqual(body, original)

    def test_old_heuristic_false_positive_is_preserved_as_reference(self):
        path = Path(__file__).resolve().parents[1] / "backups/local-validation/23327/profile_check_before.py"
        reference = runpy.run_path(str(path), run_name="reference_only")
        body = fixture("ONG")
        self.assertFalse(reference["no_sensitive"](body))
        self.assertEqual(validate_profile(body, "ONG"), [])

    def test_manual_runner_import_is_inert_and_errors_are_sanitized(self):
        import sys
        scripts = str(Path(__file__).resolve().parents[1] / "scripts")
        with patch.object(sys, "path", [scripts] + sys.path):
            spec = importlib.util.spec_from_file_location("manual_profile_check", Path(scripts) / "profile_check.py")
            runner = importlib.util.module_from_spec(spec)
            with patch("getpass.getpass", side_effect=AssertionError("must not prompt on import")):
                spec.loader.exec_module(runner)
            with patch.object(runner.getpass, "getpass", side_effect=["PRIVATE_EMAIL", "PRIVATE_PASSWORD"]):
                client = unittest.mock.Mock()
                client.post.side_effect = RuntimeError("PRIVATE_RESPONSE PRIVATE_TOKEN")
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    runner.account(client, "ONG")
                report = repr(runner.rows) + output.getvalue()
                self.assertNotIn("PRIVATE_", report)
                client.get.assert_not_called()

    def test_manual_runner_success_with_two_mocked_accounts(self):
        import sys
        scripts = str(Path(__file__).resolve().parents[1] / "scripts")
        with patch.object(sys, "path", [scripts] + sys.path):
            spec = importlib.util.spec_from_file_location("manual_mock_check", Path(scripts) / "profile_check.py")
            runner = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(runner)
        for uid, kind in enumerate(("ADOTANTE", "ONG"), 1):
            body = fixture(kind)
            body["data"]["id"] = uid
            body["data"]["email"] = "fixture@example.invalid"
            client = unittest.mock.Mock()
            client.post.return_value.status_code = 200
            client.post.return_value.json.return_value = {"authToken": "PRIVATE_TOKEN", "user_id": uid}
            client.get.return_value.status_code = 200
            client.get.return_value.json.return_value = body
            client.get.return_value.headers = {"cache-control": "private, no-store", "vary": "Authorization"}
            with patch.object(runner.getpass, "getpass", side_effect=["fixture@example.invalid", "PRIVATE_PASSWORD"]):
                result = runner.account(client, kind)
            self.assertEqual(result, (uid, uid, True))
            self.assertEqual(client.post.call_count, 1)
            self.assertEqual(client.get.call_count, 1)
            self.assertEqual(client.post.call_args.args, ("auth/login",))
            self.assertEqual(client.get.call_args.args, ("account/profile",))
        self.assertTrue(all(row[2].startswith("APROVADO") for row in runner.rows))
        self.assertNotIn("PRIVATE_", repr(runner.rows))
        self.assertNotIn("example.invalid", repr(runner.rows))


if __name__ == "__main__":
    unittest.main()
