"""Selective closed projections for the three B GETs created in this session.

Never touches Authentication, user schema or business records. No automatic retry.
Run only after candidate XanoScript validation. Backups contain definitions only.
"""
import argparse
import datetime as dt
import json
from pathlib import Path
import sys
from inspect_batch_bc import ROOT, client, get, inventory
from publish_catalog_batch_b_read import comparable
from publish_quiz_batch_c import sha, write_manifest

TARGETS = {4138884: "pets_GET", 4138886: "pet_GET", 4138904: "ngo_pets_GET"}
BASELINE = ROOT / "backups/xano-definitions/20261126T155742Z-batch-b-read"


def without_targets(state):
    return {**state, "apis": {key: [item for item in values if item["id"] not in TARGETS]
                              for key, values in state["apis"].items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    with client() as c:
        before = inventory(c)
        candidates = {}
        originals = {}
        for resource_id, name in TARGETS.items():
            original = get(c, f"workspace/151970/apigroup/441640/api/{resource_id}")
            if (original.get("auth") != 897554 or original.get("verb") != "GET" or
                    original.get("draft_updated_at") or original.get("cache", {}).get("active")):
                raise RuntimeError("AUTH_DRAFT_CACHE_DRIFT")
            source = original["xanoscript"]["value"]
            if comparable(source, "api") != comparable((BASELINE / (name + ".published.xs")).read_text(encoding="utf-8"), "api"):
                raise RuntimeError("DEFINICAO_ALTERADA_NAO_REPETIR")
            originals[resource_id] = source
            candidates[resource_id] = (ROOT / "staging/xano-revisions/api/pets" / (name + ".xs")).read_text(encoding="utf-8")
        if inventory(c) != before:
            raise RuntimeError("DRIFT_DURANTE_LEITURA")
        folder = ROOT / "backups/xano-definitions" / (dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-batch-b-projections")
        folder.mkdir()
        (folder / "before.json").write_text(json.dumps(before, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest = {"workspace_id": 151970, "branch": "v1", "batch": "B-closed-projections",
                    "records_touched": False, "attempting": None, "verified": [], "published": False,
                    "targets": {str(key): {"name": TARGETS[key], "before_sha256": sha(originals[key]),
                                            "candidate_sha256": sha(candidates[key])} for key in TARGETS}}
        for key, name in TARGETS.items():
            (folder / (name + ".before.xs")).write_text(originals[key], encoding="utf-8")
            (folder / (name + ".candidate.xs")).write_text(candidates[key], encoding="utf-8")
        (folder / "rollback.md").write_text("Disable B flags. With explicit approval, restore each .before.xs using selective PUT for its recorded endpoint ID, branch v1, publish=true. Compare current definitions first. No deletion, schema or record changes. Partial publication: inspect manifest and each GET before further action; never retry automatically.\n", encoding="utf-8")
        write_manifest(folder, manifest)
        print("Snapshot:", folder.relative_to(ROOT))
        if not args.publish:
            return
        expected = before
        for key, name in TARGETS.items():
            if inventory(c) != expected:
                raise RuntimeError("DRIFT_ANTES_PUT")
            if (ROOT / "staging/xano-revisions/api/pets" / (name + ".xs")).read_text(encoding="utf-8") != candidates[key]:
                raise RuntimeError("CANDIDATA_MUDOU")
            manifest["attempting"] = key
            write_manifest(folder, manifest)
            path = f"workspace/151970/apigroup/441640/api/{key}"
            response = c.put(path, params={"branch": "v1", "publish": "true", "include_xanoscript": "true"},
                             content=candidates[key].encode("utf-8"), headers={"Content-Type": "text/x-xanoscript"})
            manifest["last_http"] = response.status_code
            write_manifest(folder, manifest)
            response.raise_for_status()
            actual = get(c, path)
            source = actual["xanoscript"]["value"]
            (folder / (name + ".published.xs")).write_text(source, encoding="utf-8")
            if (comparable(source, "api") != comparable(candidates[key], "api") or actual.get("auth") != 897554 or
                    actual.get("verb") != "GET" or actual.get("draft_updated_at") or actual.get("cache", {}).get("active")):
                raise RuntimeError("CONFERENCIA_DIVERGENTE")
            after = inventory(c)
            if without_targets(after) != without_targets(before):
                raise RuntimeError("RECURSOS_FORA_DO_ESCOPO_ALTERADOS")
            for previous in manifest["verified"]:
                again = get(c, f"workspace/151970/apigroup/441640/api/{previous}")
                if comparable(again["xanoscript"]["value"], "api") != comparable(candidates[previous], "api"):
                    raise RuntimeError("DRIFT_ENTRE_PUBLICACOES")
            manifest["verified"].append(key)
            manifest["targets"][str(key)]["verified_sha256"] = sha(source)
            manifest["attempting"] = None
            expected = after
            write_manifest(folder, manifest)
            print("GET B conferido:", key)
        manifest.update(published=True, other_resources_unchanged=True)
        write_manifest(folder, manifest)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("INTERROMPIDO:", type(error).__name__, "; conferir manifesto. Sem repeticao automatica.")
        sys.exit(1)
