"""Back up and selectively block unverified adoption completion."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
from scripts.inspect_batch_bc import client, get
from scripts.publish_profile_batch_a import canonical_source

ROOT = Path(__file__).resolve().parents[1]
PATH = "workspace/151970/apigroup/441757/api/4140871"


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def candidate(source):
    marker = '    db.get user {'
    if source.count(marker) != 1 or 'query "requests/{request_id}" verb=PATCH' not in source:
        raise ValueError("UNEXPECTED_SOURCE")
    guard = '''    precondition ($input.target !== "CONCLUIDA") {
      error_type = "accessdenied"
      error = "Conclusao temporariamente indisponivel."
    }

'''
    return source.replace(marker, guard + marker)


def target(connection):
    value = get(connection, PATH)
    if value.get("id") != 4140871 or value.get("verb") != "PATCH" or value.get("draft_updated_at"):
        raise ValueError("TARGET_MISMATCH")
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--snapshot")
    args = parser.parse_args()
    with client() as connection:
        if not args.publish:
            before = target(connection)
            source = before["xanoscript"]["value"]
            proposed = candidate(source)
            folder = ROOT / "backups/xano-definitions" / (dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-adoption-completion-block")
            folder.mkdir()
            (folder / "before.json").write_text(json.dumps(before, ensure_ascii=False, indent=2), encoding="utf-8")
            (folder / "before.xs").write_text(source, encoding="utf-8")
            (folder / "candidate.xs").write_text(proposed, encoding="utf-8")
            (folder / "manifest.json").write_text(json.dumps({"before": digest(source), "candidate": digest(proposed), "attempted": False}, indent=2), encoding="utf-8")
            print("PREFLIGHT", folder.relative_to(ROOT))
            return
        folder = Path(args.snapshot).resolve()
        if not folder.is_relative_to((ROOT / "backups/xano-definitions").resolve()):
            raise ValueError("INVALID_SNAPSHOT")
        manifest_path = folder / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        before = (folder / "before.xs").read_text(encoding="utf-8")
        proposed = (folder / "candidate.xs").read_text(encoding="utf-8")
        if manifest["attempted"] or digest(before) != manifest["before"] or digest(proposed) != manifest["candidate"] or candidate(before) != proposed or digest(target(connection)["xanoscript"]["value"]) != digest(before):
            raise ValueError("DRIFT_OR_INVALID_SNAPSHOT")
        manifest["attempted"] = True
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        response = connection.put(PATH, params={"branch": "v1", "publish": "true", "include_xanoscript": "true"}, content=proposed.encode("utf-8"), headers={"Content-Type": "text/x-xanoscript"})
        print("UPDATE HTTP", response.status_code)
        response.raise_for_status()
        actual = target(connection)
        (folder / "after.json").write_text(json.dumps(actual, ensure_ascii=False, indent=2), encoding="utf-8")
        (folder / "after.xs").write_text(actual["xanoscript"]["value"], encoding="utf-8")
        if canonical_source(actual["xanoscript"]["value"]) != canonical_source(proposed):
            raise ValueError("READBACK_MISMATCH_NO_RETRY")
        manifest["published"] = True
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print("READBACK_OK")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("STOP", type(error).__name__)
        raise SystemExit(1)
