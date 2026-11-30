"""Publish only B schemas and read endpoints. No pet mutation endpoints or records."""
import argparse
import datetime as dt
import json
from pathlib import Path
import re
import sys
from inspect_batch_bc import ROOT, client, get, inventory
from publish_profile_batch_a import canonical_source
from publish_quiz_batch_c import sha, write_manifest

RESOURCES = [
    ("table", "pet", "xano/table/pet.xs"),
    ("table", "pet_revision", "xano/table/pet_revision.xs"),
    ("apigroup", "Pets", "staging/xano-revisions/api/pets/pets.xs"),
    ("api", "pets:GET", "staging/xano-revisions/api/pets/pets_GET.xs"),
    ("api", "pets/{pet_id}:GET", "staging/xano-revisions/api/pets/pet_GET.xs"),
    ("api", "ngo/pets:GET", "staging/xano-revisions/api/pets/ngo_pets_GET.xs"),
]
ORGANIZATION_RESOURCES = [
    ("table", "ngo_public_revision", "staging/xano-organizations/table/ngo_public_revision.xs"),
    ("apigroup", "Organizations", "staging/xano-organizations/api/organizations/organizations.xs"),
    *[("api", route + ":GET", "staging/xano-organizations/api/organizations/" + filename + ".xs")
      for route, filename in [("organizations", "organizations_GET"),
                              ("organizations/{ngo_id}", "organization_GET"),
                              ("ngo/public-profile", "public_profile_GET"),
                              ("organizations/{ngo_id}/pets", "organization_pets_GET")]],
]


def comparable(value, kind):
    if kind == "apigroup":
        value = re.sub(r'(?m)^\s*(canonical = "[A-Za-z0-9_-]+"|swagger = \{active: false\})\s*$', '', value)
        value = value.replace('api_group "Pets"', 'api_group Pets')
        value = value.replace('api_group "Organizations"', 'api_group Organizations')
    value = value.replace('query "organizations" verb=', 'query organizations verb=')
    normalized = canonical_source(value.replace('query "pets" verb=', 'query pets verb='))
    if 'api_group="Organizations"' in normalized:
        # published is a non-null boolean in the verified schema. The exporter
        # simplifies only this known boolean predicate; false must stay distinct.
        normalized = normalized.replace('precondition($row!=null&&$row.published==true)',
                                        'precondition($row!=null&&$row.published)')
    # Verified native list-api-definition.json: cursor has default "0"; bool
    # false and paging totals:false are omitted by the exporter. Scope these
    # equivalences to the exact institutional list input/paging declarations.
    if normalized.startswith('queryorganizationsverb=GET{api_group="Organizations"'):
        normalized = normalized.replace('input{intcursor?=0filters=min:0boolavailable_only?=false',
                                        'input{intcursor?filters=min:0boolavailable_only?')
        normalized = normalized.replace('paging:{page:1per_page:21totals:false}', 'paging:{page:1per_page:21}')
    normalized = normalized.replace('enumstatus?="PAUSADO"', 'enumstatus?=PAUSADO')
    expression = '$current.fields|set:"id":$input.pet_id|set:"owner_id":$root.owner_id|set:"revision":$current.revision'
    return normalized.replace('data:(' + expression + ')', 'data:' + expression)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--organizations", action="store_true", help="Only new opt-in NGO schema and four GETs, never PUT.")
    args = parser.parse_args()
    resources = ORGANIZATION_RESOURCES if args.organizations else RESOURCES
    with client() as c:
        if args.snapshot:
            folder = args.snapshot.resolve()
            if not folder.is_relative_to((ROOT / "backups/xano-definitions").resolve()):
                raise RuntimeError("SNAPSHOT_INVALIDO")
            manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
            before = json.loads((folder / "before.json").read_text(encoding="utf-8"))
        else:
            before = inventory(c)
            if any(t["name"] in {name for kind, name, _ in resources if kind == "table"} for t in before["tables"]) or any(g["name"].casefold() in {name.casefold() for kind, name, _ in resources if kind == "apigroup"} for g in before["groups"]):
                raise RuntimeError("COLISAO_NAO_REPETIR")
            folder = ROOT / "backups/xano-definitions" / (dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ("-batch-b-organizations-read" if args.organizations else "-batch-b-read"))
            folder.mkdir()
            (folder / "before.json").write_text(json.dumps(before, ensure_ascii=False, indent=2), encoding="utf-8")
            manifest = {"workspace_id": 151970, "branch": "v1", "batch": "B-organizations-read" if args.organizations else "B-read-only", "created": [], "intended": [], "published": False, "records_touched": False}
            for kind, name, path in resources:
                source = (ROOT / path).read_text(encoding="utf-8")
                (folder / Path(path).name).write_text(source, encoding="utf-8")
                manifest["intended"].append({"kind": kind, "name": name, "sha256": sha(source)})
            (folder / "rollback.md").write_text("Disable catalogue/organization flags. With explicit approval, deny access only to the new endpoints identified in manifest.json using selective PUT. Preserve schemas/data; no deletes. Pet POST/PATCH/upload and public-profile PUT are NOT part of this publication. No private user values are copied to the public projection.\n", encoding="utf-8")
            write_manifest(folder, manifest)
        print("Snapshot:", folder.relative_to(ROOT))
        expected = inventory(c)
        def protect(state):
            ids = {r["id"] for r in manifest["created"] if r["kind"] == "table"}
            groups = {r["id"] for r in manifest["created"] if r["kind"] == "apigroup"}
            if ([t for t in state["tables"] if t["id"] not in ids] != before["tables"] or
                    [g for g in state["groups"] if g["id"] not in groups] != before["groups"] or
                    any(state["apis"][key] != value for key, value in before["apis"].items())):
                raise RuntimeError("DRIFT_NAO_REPETIR")
        protect(expected)
        group_id = next((r["id"] for r in manifest["created"] if r["kind"] == "apigroup"), None)
        for kind, name, path in resources:
            source = (folder / Path(path).name).read_text(encoding="utf-8")
            if source != (ROOT / path).read_text(encoding="utf-8"):
                raise RuntimeError("CANDIDATA_MUDOU")
            endpoint = "workspace/151970/" + (f"apigroup/{group_id}/api" if kind == "api" else kind)
            entry = next((r for r in manifest["created"] if r["kind"] == kind and r["name"] == name), None)
            if entry is None:
                if not args.publish:
                    continue
                if inventory(c) != expected:
                    raise RuntimeError("DRIFT_ANTES_POST")
                if manifest.get("attempting"):
                    raise RuntimeError("TENTATIVA_ANTERIOR_INCONCLUSIVA")
                manifest["attempting"] = {"kind": kind, "name": name}
                write_manifest(folder, manifest)
                r = c.post(endpoint, params={"branch": "v1", "publish": "true", "include_xanoscript": "true"}, content=source.encode("utf-8"), headers={"Content-Type": "text/x-xanoscript"})
                manifest["last_http"] = r.status_code
                write_manifest(folder, manifest)
                r.raise_for_status()
                entry = {"kind": kind, "name": name, "id": r.json()["id"]}
                manifest["created"].append(entry)
                write_manifest(folder, manifest)
            if kind == "apigroup":
                group_id = entry["id"]
            actual = get(c, endpoint + "/" + str(entry["id"]))
            actual_source = actual["xanoscript"]["value"]
            (folder / (Path(path).stem + ".published.xs")).write_text(actual_source, encoding="utf-8")
            if comparable(actual_source, kind) != comparable(source, kind):
                raise RuntimeError("FONTE_DIVERGENTE")
            if kind == "api" and (actual.get("auth") != 897554 or actual.get("verb") != "GET" or actual.get("draft_updated_at") or actual.get("cache", {}).get("active")):
                raise RuntimeError("AUTH_DRAFT_CACHE_DIVERGENTE")
            entry["verified_sha256"] = sha(actual_source)
            manifest["attempting"] = None
            expected = inventory(c)
            protect(expected)
            manifest["previous_resources_unchanged"] = True
            write_manifest(folder, manifest)
            print("Conferido:", kind, name, entry["id"])
        manifest["published"] = len(manifest["created"]) == len(resources) and all(r.get("verified_sha256") for r in manifest["created"])
        write_manifest(folder, manifest)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        import httpx
        if isinstance(error, httpx.HTTPStatusError):
            print("META_HTTP:", error.response.status_code, "recurso:", error.request.url.path)
        print("INTERROMPIDO:", type(error).__name__, "; conferir manifesto, sem repetir criacao.")
        sys.exit(1)
