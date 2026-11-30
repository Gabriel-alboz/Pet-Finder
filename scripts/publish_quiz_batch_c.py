"""Selective batch C creation only; --publish required. Never writes quiz records."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys

from inspect_batch_bc import ROOT, client, get, inventory
from publish_profile_batch_a import canonical_source

RESOURCES = (
    ("table", "quiz_response", "xano/table/quiz_response.xs"),
    ("apigroup", "Quiz", "xano/api/quiz/quiz.xs"),
    ("api", "quiz:GET", "xano/api/quiz/quiz_GET.xs"),
    ("api", "quiz:PUT", "xano/api/quiz/quiz_PUT.xs"),
)


def sha(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def quiz_source(value):
    # Native exporter uses an identifier for this exact literal route name.
    normalized = canonical_source(value.replace('query "quiz" verb=', 'query quiz verb='))
    # The exporter moves the city checks into the per-UF predicate; they are
    # independent of $$ and therefore equivalent for this fixed nonempty array.
    return normalized.replace('($ufs|some:$$===$input.uf)&&', '$ufs|some:$$===$input.uf&&')


def write_manifest(folder, manifest):
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def resume_endpoints(c, folder, publish):
    folder = folder.resolve()
    if not folder.is_relative_to((ROOT / "backups/xano-definitions").resolve()):
        raise RuntimeError("SNAPSHOT_INVALIDO")
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    before = json.loads((folder / "before.json").read_text(encoding="utf-8"))
    created = manifest["created"]
    table_id = next(r["id"] for r in created if r["kind"] == "table")
    group_id = next(r["id"] for r in created if r["kind"] == "apigroup")
    table = get(c, f"workspace/151970/table/{table_id}")
    if canonical_source(table["xanoscript"]["value"]) != canonical_source((folder / "quiz_response.xs").read_text(encoding="utf-8")):
        raise RuntimeError("SCHEMA_DIVERGENTE")
    group = get(c, f"workspace/151970/apigroup/{group_id}")
    group_source = group["xanoscript"]["value"]
    import re
    stripped = re.sub(r'(?m)^\s*(canonical = "[A-Za-z0-9_-]+"|swagger = \{active: false\})\s*$', '', group_source)
    if canonical_source(stripped) != canonical_source((folder / "quiz.xs").read_text(encoding="utf-8")):
        raise RuntimeError("GRUPO_DIVERGENTE")
    def protect(state):
        if ([t for t in state["tables"] if t["id"] != table_id] != before["tables"] or
                [g for g in state["groups"] if g["id"] != group_id] != before["groups"] or
                any(state["apis"][key] != value for key, value in before["apis"].items())):
            raise RuntimeError("DRIFT_PREEXISTENTE")
    expected = inventory(c)
    protect(expected)
    known = {r["id"] for r in created if r["kind"] == "api"}
    if {r["id"] for r in expected["apis"][str(group_id)]} != known:
        raise RuntimeError("API_NAO_REGISTRADA_NAO_REPETIR")
    manifest["group_export_defaults"] = "generated canonical; swagger inactive"
    manifest["source_verification"] = "GROUP_NATIVE_DEFAULTS_RECONCILED_READ_ONLY"
    write_manifest(folder, manifest)
    for kind, name, path in RESOURCES[2:]:
        if any(r["name"] == name and r["kind"] == "api" for r in created):
            entry = next(r for r in created if r["name"] == name and r["kind"] == "api")
            actual = get(c, f'workspace/151970/apigroup/{group_id}/api/{entry["id"]}')
            source = (folder / Path(path).name).read_text(encoding="utf-8")
            if (quiz_source(actual["xanoscript"]["value"]) != quiz_source(source) or actual.get("name") != "quiz" or
                    actual.get("verb") != name.split(":")[1] or actual.get("auth") != 897554 or actual.get("draft_updated_at") or actual.get("cache", {}).get("active")):
                raise RuntimeError("ENDPOINT_EXISTENTE_DIVERGENTE")
            entry["verified_sha256"] = sha(actual["xanoscript"]["value"])
            manifest["query_export_normalization"] = "exact literal quiz to native identifier quiz"
            write_manifest(folder, manifest)
            continue
        if not publish:
            continue
        source = (folder / Path(path).name).read_text(encoding="utf-8")
        if source != (ROOT / path).read_text(encoding="utf-8") or inventory(c) != expected:
            raise RuntimeError("DRIFT_ANTES_API")
        endpoint = f"workspace/151970/apigroup/{group_id}/api"
        manifest["attempting"] = {"kind": kind, "name": name}
        write_manifest(folder, manifest)
        r = c.post(endpoint, params={"branch": "v1", "publish": "true", "include_xanoscript": "true"},
                   content=source.encode("utf-8"), headers={"Content-Type": "text/x-xanoscript"})
        manifest["last_http"] = r.status_code
        write_manifest(folder, manifest)
        r.raise_for_status()
        resource_id = r.json()["id"]
        created.append({"kind": kind, "name": name, "id": resource_id})
        write_manifest(folder, manifest)
        actual = get(c, endpoint + "/" + str(resource_id))
        actual_source = actual["xanoscript"]["value"]
        (folder / (Path(path).stem + ".published.xs")).write_text(actual_source, encoding="utf-8")
        if quiz_source(actual_source) != quiz_source(source) or actual.get("auth") != 897554 or actual.get("draft_updated_at") or actual.get("cache", {}).get("active"):
            raise RuntimeError("ENDPOINT_DIVERGENTE")
        expected = inventory(c)
        protect(expected)
        created[-1]["verified_sha256"] = sha(actual_source)
        manifest["attempting"] = None
        manifest["previous_resources_unchanged"] = True
        write_manifest(folder, manifest)
        print("Criado e conferido:", name, resource_id)
    manifest["published"] = all(any(r["kind"] == kind and r["name"] == name and (kind == "apigroup" or r.get("verified_sha256")) for r in created) for kind, name, _ in RESOURCES)
    manifest["attempting"] = None
    manifest["uf_export_normalization"] = "membership predicate city checks independent of UF item"
    write_manifest(folder, manifest)
    print("Lote C concluido, sem chamadas funcionais.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--resume-snapshot", type=Path)
    args = parser.parse_args()
    with client() as c:
        if args.resume_snapshot:
            resume_endpoints(c, args.resume_snapshot, args.publish)
            return
        before = inventory(c)
        if any(t["name"] == "quiz_response" for t in before["tables"]) or any(g["name"].casefold() == "quiz" for g in before["groups"]):
            raise RuntimeError("COLISAO_OU_CRIACAO_ANTERIOR_NAO_REPETIR")
        if not any(t["id"] == 897554 and t["name"] == "user" for t in before["tables"]):
            raise RuntimeError("WORKSPACE_INCOMPATIVEL")
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        folder = ROOT / "backups/xano-definitions" / (stamp + "-batch-c-quiz")
        folder.mkdir()
        (folder / "before.json").write_text(json.dumps(before, ensure_ascii=False, indent=2), encoding="utf-8")
        sources = {path: (ROOT / path).read_text(encoding="utf-8") for _, _, path in RESOURCES}
        manifest = {"workspace_id": 151970, "branch": "v1", "batch": "C", "records_touched": False,
                    "created": [], "intended": [{"kind": kind, "name": name, "path": path, "sha256": sha(sources[path])} for kind, name, path in RESOURCES],
                    "baseline_sha256": sha(json.dumps(before, sort_keys=True)), "published": False}
        for _, _, path in RESOURCES:
            (folder / Path(path).name).write_text(sources[path], encoding="utf-8")
        (folder / "rollback.md").write_text("Desabilitar flags frontend. Mediante autorizacao seletiva, substituir apenas novos endpoints por precondition(false), mantendo auth user/history=0. Preservar tabela/respostas; nao excluir ou restaurar dados. Nenhuma reversao executada.\n", encoding="utf-8")
        write_manifest(folder, manifest)
        print("Snapshot:", folder.relative_to(ROOT))
        if not args.publish:
            return
        expected = before
        group_id = None
        for kind, name, path in RESOURCES:
            if inventory(c) != expected or (ROOT / path).read_text(encoding="utf-8") != sources[path]:
                raise RuntimeError("DRIFT_ANTES_DA_ESCRITA")
            endpoint = "workspace/151970/" + (f"apigroup/{group_id}/api" if kind == "api" else kind)
            manifest["attempting"] = {"kind": kind, "name": name}
            write_manifest(folder, manifest)  # Persist before POST, including ambiguous failure.
            r = c.post(endpoint, params={"branch": "v1", "publish": "true", "include_xanoscript": "true"},
                       content=sources[path].encode("utf-8"), headers={"Content-Type": "text/x-xanoscript"})
            manifest["last_http"] = r.status_code
            write_manifest(folder, manifest)
            r.raise_for_status()
            created = r.json()
            resource_id = created["id"]
            manifest["created"].append({"kind": kind, "name": name, "id": resource_id})
            write_manifest(folder, manifest)
            if kind == "apigroup":
                group_id = resource_id
            actual = get(c, endpoint + "/" + str(resource_id))
            source = actual["xanoscript"]["value"]
            (folder / (Path(path).stem + ".published.xs")).write_text(source, encoding="utf-8")
            if canonical_source(source) != canonical_source(sources[path]):
                manifest["source_verification"] = "DIVERGENT_STOP_NO_RETRY"
                write_manifest(folder, manifest)
                raise RuntimeError("EXPORT_DIVERGENTE")
            if kind == "api":
                if actual.get("auth") != 897554 or actual.get("draft_updated_at") or actual.get("cache", {}).get("active"):
                    raise RuntimeError("CONFIG_API_DIVERGENTE")
            expected = inventory(c)
            old_table_ids = {t["id"] for t in before["tables"]}
            old_group_ids = {g["id"] for g in before["groups"]}
            if ([t for t in expected["tables"] if t["id"] in old_table_ids] != before["tables"] or
                    [g for g in expected["groups"] if g["id"] in old_group_ids] != before["groups"] or
                    any(expected["apis"][key] != value for key, value in before["apis"].items())):
                raise RuntimeError("RECURSO_ANTERIOR_MUDOU")
            manifest["attempting"] = None
            manifest["created"][-1]["verified_sha256"] = sha(source)
            manifest["previous_resources_unchanged"] = True
            write_manifest(folder, manifest)
            print("Criado e conferido:", kind, name, resource_id)
        manifest["published"] = True
        write_manifest(folder, manifest)
        print("Lote C publicado. Nenhuma chamada funcional; flag continua desativada.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("INTERROMPIDO:", type(error).__name__, "; nao repetir criacao; consultar manifesto.")
        sys.exit(1)
