import importlib.util
from pathlib import Path
import unittest
import copy
import hashlib
import json
import tempfile
import contextlib
import io
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("profile_publisher", ROOT / "scripts/publish_profile_batch_a.py")
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)


class PublicationComparisonTests(unittest.TestCase):
    def test_strict_candidate_only_adds_raw_guard_and_keeps_published_optional_contract(self):
        baseline=(ROOT/"backups/xano-definitions/20261127T130426Z-profile-optionals/profile_PATCH.published.xs").read_text(encoding="utf-8")
        candidate=publisher.strict_profile_fix(baseline)
        start=candidate.index("    // Raw request body;")
        end=candidate.index("    db.get user {")
        self.assertEqual(candidate[:start]+candidate[end:],baseline)
        self.assertEqual(publisher.optional_source_signature(candidate),publisher.optional_source_signature((ROOT/"staging/xano-profile-strict/account/profile_PATCH.xs").read_text(encoding="utf-8")))

    def test_strict_builder_refuses_concurrent_business_or_identity_changes(self):
        baseline=(ROOT/"backups/xano-definitions/20261127T130426Z-profile-optionals/profile_PATCH.published.xs").read_text(encoding="utf-8")
        for changed in (baseline.replace("field_value = $auth.id","field_value = 0"),publisher.strict_profile_fix(baseline)):
            with self.assertRaises(RuntimeError):
                publisher.strict_profile_fix(changed)

    @contextlib.contextmanager
    def publication_folder(self):
        # Default system temp avoids Windows sandbox ACL issues with mode 0700
        # under the repository; the production containment check remains active.
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            folder=root/"backups/xano-definitions/correction"
            folder.mkdir(parents=True)
            with patch.object(publisher,"ROOT",root):
                yield folder

    def test_null_export_normalization_is_limited_to_three_declarations(self):
        candidate = publisher.SOURCE.read_text(encoding="utf-8")
        exported = candidate
        for _, declaration in publisher.OPTIONAL_FIXES:
            exported = exported.replace(declaration,declaration.replace("=null",""))
        self.assertEqual(publisher.optional_source_signature(candidate),publisher.optional_source_signature(exported))
        self.assertNotEqual(publisher.optional_source_signature(candidate),publisher.optional_source_signature(exported.replace('field_value = $auth.id','field_value = 0')))
        self.assertNotEqual(publisher.optional_source_signature('text? other?=null'),publisher.optional_source_signature('text? other?'))

    def test_native_schema_must_confirm_null_default_despite_matching_export(self):
        with self.publication_folder() as folder:
            _,current,_,_,_=self.correction_snapshot(folder)
            next(v for v in current["input"] if v["name"]=="about_me")["default"]=""
            client=Mock()
            with patch.object(publisher,"correction_resource",return_value=current):
                with self.assertRaisesRegex(RuntimeError,"PUBLISHED_INPUT_SCHEMA_DIVERGED"):
                    publisher.correct_optionals(client,snapshot=folder)
            client.put.assert_not_called()

    def correction_snapshot(self, folder, validated=True):
        baseline = json.loads((ROOT / "backups/local-validation/20261127T123717Z-profile-nullable-preflight/4138794.json").read_text(encoding="utf-8"))
        candidate = publisher.optional_declaration_fix(publisher.source_of(baseline))
        current = copy.deepcopy(baseline)
        current["xanoscript"]["value"] = candidate
        for value in current["input"]:
            if value["name"] in ("about_me", "description", "adoption_preferences"):
                value.update(nullable=True, default=None)
        before = {"434180":[baseline,{"id":4113519,"name":"account/profile","verb":"GET"}]}
        after = {"434180":[current,{"id":4113519,"name":"account/profile","verb":"GET"}]}
        files = {"profile_PATCH.before.json":json.dumps(baseline), "profile_PATCH.candidate.xs":candidate,
                 "endpoints.before.json":json.dumps(before)}
        for name, value in files.items():
            (folder/name).write_text(value,encoding="utf-8")
        manifest = {"workspace":151970,"branch":"v1","group":434180,"endpoint":4138794,
                    "file_hashes":{name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in files},
                    "syntax_validated":validated,"operator_reconciliation_confirmed":True,"update_attempted":False}
        (folder/"manifest.json").write_text(json.dumps(manifest),encoding="utf-8")
        return baseline,current,before,after,candidate

    def test_optional_fix_is_exact_and_refuses_already_changed_input(self):
        source = publisher.SOURCE.read_text(encoding="utf-8")
        with self.assertRaises(RuntimeError):
            publisher.optional_declaration_fix(source)
        old = source
        for before,after in publisher.OPTIONAL_FIXES:
            old = old.replace(after,before)
        self.assertEqual(publisher.optional_declaration_fix(old),source)

    def test_correction_only_puts_target_once_and_confirms_other_endpoints(self):
        with self.publication_folder() as folder:
            baseline,current,before,after,candidate=self.correction_snapshot(folder)
            client=Mock()
            client.put.return_value.status_code=200
            with patch.object(publisher,"correction_resource",side_effect=[baseline,current]), patch.object(publisher,"all_endpoint_definitions",side_effect=[before,after]), contextlib.redirect_stdout(io.StringIO()):
                publisher.correct_optionals(client,publish=True,snapshot=folder)
            client.put.assert_called_once()
            self.assertEqual(client.put.call_args.args[0],publisher.ENDPOINTS+"/4138794")
            self.assertEqual(client.put.call_args.kwargs["content"],candidate.encode("utf-8"))
            client.post.assert_not_called()
            client.delete.assert_not_called()
            manifest=json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
            self.assertTrue(manifest["published"])
            self.assertTrue(manifest["get_4113519_unchanged"])

    def test_correction_requires_validation_and_detects_concurrent_changes(self):
        for validated in (False,True):
            with self.publication_folder() as folder:
                baseline,*_=self.correction_snapshot(folder,validated)
                client=Mock()
                with patch.object(publisher,"correction_resource",return_value={**baseline,"name":"changed"}):
                    with self.assertRaises(RuntimeError):
                        publisher.correct_optionals(client,publish=True,snapshot=folder)
                client.put.assert_not_called()

    def test_correction_timeout_marks_attempt_and_never_retries(self):
        with self.publication_folder() as folder:
            baseline,_,before,_,_=self.correction_snapshot(folder)
            client=Mock()
            client.put.side_effect=TimeoutError("synthetic")
            with patch.object(publisher,"correction_resource",return_value=baseline),patch.object(publisher,"all_endpoint_definitions",return_value=before):
                with self.assertRaises(TimeoutError):
                    publisher.correct_optionals(client,publish=True,snapshot=folder)
                with self.assertRaises(RuntimeError):
                    publisher.correct_optionals(client,publish=True,snapshot=folder)
            client.put.assert_called_once()
            self.assertTrue(json.loads((folder/"manifest.json").read_text(encoding="utf-8"))["update_attempted"])

    def test_preserved_candidate_and_export_match(self):
        folder = ROOT / "backups/xano-definitions/20261126T142933Z-batch-a-profile"
        before = (folder / "profile_PATCH.candidate.xs").read_text(encoding="utf-8")
        after = (folder / "profile_PATCH.published.xs").read_text(encoding="utf-8")
        self.assertEqual(publisher.canonical_source(before), publisher.canonical_source(after))

    def test_literal_changes_are_not_hidden_by_formatting_normalization(self):
        for first, second in [('"private, no-store"', '"privateno-store"'),
                              ('"a b"', '"ab"'), ('"https://example.test"', '"https:example.test"')]:
            self.assertNotEqual(publisher.canonical_source(first), publisher.canonical_source(second))
        self.assertNotEqual(publisher.canonical_source("(a||b)&&c"), publisher.canonical_source("a||(b&&c)"))
