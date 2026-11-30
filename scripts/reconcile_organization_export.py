"""Local-only reconciliation of a known ID's verified schema export, no HTTP."""
import json
from inspect_batch_bc import ROOT
from publish_quiz_batch_c import sha, write_manifest
from publish_catalog_batch_b_read import comparable


def main():
    folder = ROOT / "backups/xano-definitions/20261126T181121Z-batch-b-organizations-read"
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    definition = json.loads((folder / "table-definition.json").read_text(encoding="utf-8"))
    if manifest["created"] != [{"kind": "table", "name": "ngo_public_revision", "id": 918440}]:
        raise RuntimeError("ESTADO_INESPERADO_NAO_REPETIR")
    field = next(field for field in definition["schema"] if field["name"] == "published")
    if field["type"] != "bool" or field["nullable"] or field["required"] or field["default"] != "":
        raise RuntimeError("SCHEMA_DIVERGENTE")
    original = (folder / "ngo_public_revision.xs").read_text(encoding="utf-8")
    candidate = (ROOT / "staging/xano-organizations/table/ngo_public_revision.xs").read_text(encoding="utf-8")
    actual = definition["xanoscript"]["value"]
    if comparable(candidate, "table") != comparable(actual, "table"):
        raise RuntimeError("FONTE_DIVERGENTE")
    # No semantic default is relied on: public queries require == true; the only
    # candidate writer requires a bool input and writes it explicitly (not published).
    (folder / "ngo_public_revision.initial.xs").write_text(original, encoding="utf-8")
    (folder / "ngo_public_revision.xs").write_text(candidate, encoding="utf-8")
    entry = next(item for item in manifest["intended"] if item["kind"] == "table")
    entry["initial_sha256"], entry["sha256"] = sha(original), sha(candidate)
    manifest["export_reconciliation"] = "Known table 918440: exported bool is optional, non-null, default unspecified. Local contract aligned without remote schema changes. No implicit publication default relied on; only explicit true is public. Initial source preserved. Resume must read and verify known ID before creating remaining resources."
    write_manifest(folder, manifest)
    print("Reconciliacao local preservada; nenhuma chamada HTTP ou alteracao remota.")


if __name__ == "__main__":
    main()
