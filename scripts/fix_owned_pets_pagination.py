"""Selective repair of GET ngo/pets; no pet records are modified."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.inspect_batch_bc import client, get
from scripts.publish_profile_batch_a import canonical_source

ROOT = Path(__file__).resolve().parents[1]
BACKUPS = ROOT / "backups/xano-definitions"


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def target(connection, catalog=False):
    resource_id, name = (4138884, "pets") if catalog else (4138904, "ngo/pets")
    resource = get(connection, f"workspace/151970/apigroup/441640/api/{resource_id}")
    if (resource.get("id") != resource_id or resource.get("name") != name
            or resource.get("verb") != "GET" or resource.get("draft_updated_at")):
        raise RuntimeError("TARGET_MISMATCH")
    return resource


def candidate(source, catalog=False):
    pattern = r'(?ms)^([ \t]*)output = \[\s*(.*?)\s*\]'
    matches = [m for m in re.finditer(pattern, source) if '"owner_id"' in m.group(2)]
    if len(matches) != 1:
        raise RuntimeError("UNEXPECTED_PROJECTION")
    match = matches[0]
    fields = re.findall(r'"([a-z_]+)"', match.group(2))
    expected = {"id", "owner_id", "created_at", "updated_at", "age_months", "age_range", "breed", "city", "color", "compatible_animals", "compatible_children", "description", "dewormed", "energy_level", "name", "neutered", "personality", "sex", "size", "special_needs", "special_needs_description", "species", "status", "suitable_home_types", "uf", "vaccinated", "weight_kg"}
    if set(fields) != expected or len(fields) != len(expected):
        raise RuntimeError("UNEXPECTED_FIELDS")
    indent = match.group(1)
    replacement = indent + 'output = ["curPage", "nextPage", "itemsTotal", ' + ", ".join('"items.' + field + '"' for field in fields) + "]"
    changed = source[:match.start()] + replacement + source[match.end():]
    old = 'response = {data: $pets}'
    new = 'response = {data: {items: $pets.items, curPage: $pets.curPage, nextPage: $pets.nextPage, itemsTotal: $pets.itemsTotal}}'
    guard = '$db.pet.status == "DISPONIVEL"' if catalog else '$db.pet.owner_id == $auth.id'
    if changed.count(old) != 1 or guard not in changed:
        raise RuntimeError("UNEXPECTED_SOURCE")
    return changed.replace(old, new)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--snapshot")
    parser.add_argument("--catalog", action="store_true")
    args = parser.parse_args()
    with client() as connection:
        if not args.publish:
            current = target(connection, args.catalog)
            source = current["xanoscript"]["value"]
            result = candidate(source, args.catalog)
            folder = BACKUPS / (dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ("-catalog-pagination" if args.catalog else "-owned-pets-pagination"))
            folder.mkdir()
            (folder / "before.json").write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
            (folder / "before.xs").write_text(source, encoding="utf-8")
            (folder / "candidate.xs").write_text(result, encoding="utf-8")
            (folder / "manifest.json").write_text(json.dumps({"before_sha256": digest(source), "candidate_sha256": digest(result), "catalog": args.catalog, "update_attempted": False}, indent=2), encoding="utf-8")
            print("PREFLIGHT", folder.relative_to(ROOT))
            return
        if not args.snapshot:
            raise RuntimeError("SNAPSHOT_REQUIRED")
        folder = Path(args.snapshot).resolve()
        if not folder.is_relative_to(BACKUPS.resolve()):
            raise RuntimeError("INVALID_SNAPSHOT")
        manifest_path = folder / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        before = (folder / "before.xs").read_text(encoding="utf-8")
        proposed = (folder / "candidate.xs").read_text(encoding="utf-8")
        if manifest["update_attempted"] or manifest.get("catalog", False) != args.catalog or digest(before) != manifest["before_sha256"] or digest(proposed) != manifest["candidate_sha256"] or candidate(before, args.catalog) != proposed:
            raise RuntimeError("SNAPSHOT_MISMATCH")
        if digest(target(connection, args.catalog)["xanoscript"]["value"]) != digest(before):
            raise RuntimeError("PUBLISHED_SOURCE_CHANGED")
        manifest["update_attempted"] = True
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        resource_id = 4138884 if args.catalog else 4138904
        response = connection.put(f"workspace/151970/apigroup/441640/api/{resource_id}", params={"branch": "v1", "publish": "true", "include_xanoscript": "true"}, content=proposed.encode("utf-8"), headers={"Content-Type": "text/x-xanoscript"})
        print("UPDATE_HTTP", response.status_code)
        response.raise_for_status()
        actual = target(connection, args.catalog)
        published = actual["xanoscript"]["value"]
        (folder / "after.json").write_text(json.dumps(actual, ensure_ascii=False, indent=2), encoding="utf-8")
        (folder / "after.xs").write_text(published, encoding="utf-8")
        if canonical_source(published) != canonical_source(proposed):
            raise RuntimeError("READBACK_MISMATCH_NO_RETRY")
        manifest.update(published=True, readback_sha256=digest(published))
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print("READBACK_OK")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("STOP", type(error).__name__, str(error) if isinstance(error, RuntimeError) else "")
        raise SystemExit(1)
