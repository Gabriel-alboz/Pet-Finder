"""Offline export equivalence; never implies that published endpoints were run."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def module(name):
    with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
        spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        return loaded


class BatchSourceTests(unittest.TestCase):
    def test_institutional_exports_match_their_preserved_candidates(self):
        tool = module("publish_catalog_batch_b_read")
        folder = ROOT / "backups/xano-definitions/20261126T181121Z-batch-b-organizations-read"
        for kind, _, path in tool.ORGANIZATION_RESOURCES:
            name = Path(path)
            self.assertEqual(tool.comparable((folder / name.name).read_text(encoding="utf-8"), kind),
                             tool.comparable((folder / (name.stem + ".published.xs")).read_text(encoding="utf-8"), kind))

    def test_hardened_get_exports_match_closed_projection_candidates(self):
        tool = module("publish_catalog_batch_b_read")
        folder = ROOT / "backups/xano-definitions/20261126T180530Z-batch-b-projections"
        for name in ("pets_GET", "pet_GET", "ngo_pets_GET"):
            self.assertEqual(tool.comparable((folder / (name + ".candidate.xs")).read_text(encoding="utf-8"), "api"),
                             tool.comparable((folder / (name + ".published.xs")).read_text(encoding="utf-8"), "api"))

    def test_quiz_export_matches_preserved_candidate(self):
        tool = module("publish_quiz_batch_c")
        folder = ROOT / "backups/xano-definitions/20261126T153802Z-batch-c-quiz"
        for filename in ("quiz_GET", "quiz_PUT"):
            self.assertEqual(tool.quiz_source((folder / (filename + ".xs")).read_text(encoding="utf-8")),
                             tool.quiz_source((folder / (filename + ".published.xs")).read_text(encoding="utf-8")))

    def test_pet_export_matches_preserved_candidate(self):
        tool = module("publish_catalog_batch_b_read")
        folder = ROOT / "backups/xano-definitions/20261126T155742Z-batch-b-read"
        for kind, _, path in tool.RESOURCES:
            name = Path(path)
            self.assertEqual(tool.comparable((folder / name.name).read_text(encoding="utf-8"), kind),
                             tool.comparable((folder / (name.stem + ".published.xs")).read_text(encoding="utf-8"), kind))

    def test_normalization_does_not_hide_literal_or_predicate_changes(self):
        tool = module("publish_catalog_batch_b_read")
        self.assertNotEqual(tool.comparable('enum status?="PAUSADO"', "table"), tool.comparable('enum status?="DISPONIVEL"', "table"))
        c = module("publish_quiz_batch_c")
        self.assertNotEqual(c.quiz_source('($ufs|some:$$===$input.uf)&&($input.city|strlen)>0'), c.quiz_source('$ufs|some:$$===$input.uf&&($input.city|strlen)>1'))
        folder = ROOT / "backups/xano-definitions/20261126T181121Z-batch-b-organizations-read"
        candidate = (folder / "organizations_GET.xs").read_text(encoding="utf-8")
        exported = (folder / "organizations_GET.published.xs").read_text(encoding="utf-8")
        self.assertEqual(tool.comparable(candidate, "api"), tool.comparable(exported, "api"))
        for modified in (candidate.replace('cursor?=0', 'cursor?=5'), candidate.replace('available_only?=false', 'available_only?=true'),
                         candidate.replace('totals: false', 'totals: true'), candidate.replace('$available > 0', '$available >= 0')):
            self.assertNotEqual(tool.comparable(modified, "api"), tool.comparable(exported, "api"))
        candidate = (folder / "organization_GET.xs").read_text(encoding="utf-8")
        exported = (folder / "organization_GET.published.xs").read_text(encoding="utf-8")
        self.assertEqual(tool.comparable(candidate, "api"), tool.comparable(exported, "api"))
        self.assertNotEqual(tool.comparable(candidate.replace('$row.published == true', '$row.published == false'), "api"), tool.comparable(exported, "api"))
