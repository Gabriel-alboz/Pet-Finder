"""Selective new GET ngo/dashboard only; no records or existing endpoint edits."""
import argparse
import datetime as dt
import json
import sys
from inspect_batch_bc import ROOT, client, get, inventory
from publish_profile_batch_a import canonical_source
from publish_quiz_batch_c import sha, write_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    source_path = ROOT / "staging/xano-dashboard/api/pets/ngo_dashboard_GET.xs"
    source = source_path.read_text(encoding="utf-8")
    with client() as c:
        before = inventory(c)
        group = next(g for g in before["groups"] if g["id"] == 441640 and g["name"] == "Pets")
        if any(r["name"].strip("/") == "ngo/dashboard" and r["verb"] == "GET" for r in before["apis"]["441640"]):
            raise RuntimeError("EXISTENTE_NAO_REPETIR")
        folder = ROOT / "backups/xano-definitions" / (dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-batch-b-dashboard")
        folder.mkdir()
        (folder / "before.json").write_text(json.dumps(before, ensure_ascii=False, indent=2), encoding="utf-8")
        (folder / "ngo_dashboard.candidate.xs").write_text(source, encoding="utf-8")
        rollback = 'query "ngo/dashboard" verb=GET {\n  api_group = "Pets"\n  auth = "user"\n  input {}\n  stack {\n    precondition (false) {\n      error_type = "accessdenied"\n      error = "Indisponivel."\n    }\n  }\n  response = null\n  history = 0\n}\n'
        (folder / "ngo_dashboard.rollback.xs").write_text(rollback, encoding="utf-8")
        manifest = {"workspace_id": 151970, "branch": "v1", "batch": "B-dashboard-read", "intended": "GET ngo/dashboard", "group_id": 441640,
                    "source_sha256": sha(source), "records_touched": False, "published": False, "attempted": False}
        write_manifest(folder, manifest)
        print("Snapshot:", folder.relative_to(ROOT))
        if not args.publish:
            return
        if inventory(c) != before or source_path.read_text(encoding="utf-8") != source:
            raise RuntimeError("DRIFT")
        manifest["attempted"] = True
        write_manifest(folder, manifest)
        endpoint = "workspace/151970/apigroup/441640/api"
        r = c.post(endpoint, params={"branch": "v1", "include_xanoscript": "true"}, content=source.encode("utf-8"), headers={"Content-Type": "text/x-xanoscript"})
        manifest["http"] = r.status_code
        write_manifest(folder, manifest)
        r.raise_for_status()
        resource_id = r.json()["id"]
        manifest["endpoint_id"] = resource_id
        write_manifest(folder, manifest)
        actual = get(c, endpoint + "/" + str(resource_id))
        actual_source = actual["xanoscript"]["value"]
        (folder / "ngo_dashboard.published.xs").write_text(actual_source, encoding="utf-8")
        if canonical_source(actual_source) != canonical_source(source) or actual.get("auth") != 897554 or actual.get("name") != "ngo/dashboard" or actual.get("verb") != "GET" or actual.get("draft_updated_at") or actual.get("cache", {}).get("active"):
            raise RuntimeError("DEFINICAO_DIVERGENTE")
        after = inventory(c)
        old_apis = {key: [item for item in items if item["id"] != resource_id] for key, items in after["apis"].items()}
        if old_apis != before["apis"] or after["tables"] != before["tables"]:
            raise RuntimeError("DRIFT_DE_RECURSOS")
        for item in after["groups"]:
            original = next(g for g in before["groups"] if g["id"] == item["id"])
            if item["xanoscript"]["value"] != original["xanoscript"]["value"]:
                raise RuntimeError("GRUPO_MUDOU")
        manifest.update(published=True, verified_sha256=sha(actual_source), previous_resources_unchanged=True)
        write_manifest(folder, manifest)
        print("GET ngo/dashboard publicado e conferido:", resource_id)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("STOP:", type(error).__name__, "; nao repetir criacao, conferir manifesto.")
        sys.exit(1)
