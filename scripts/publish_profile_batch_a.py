"""Selective authorized batch A only; default is a read-only preflight.

Never executes functional auth/profile APIs or reads database records.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import sys

import httpx

ROOT = Path(__file__).resolve().parents[1]
GROUP = "workspace/151970/apigroup/434180"
ENDPOINTS = GROUP + "/api"
PARAMS = {"branch": "v1", "include_xanoscript": "true", "include_draft": "false"}
SOURCE = ROOT / "xano/api/authentication/account/profile_PATCH.xs"
OPTIONAL_FIXES = (
    ("text about_me? filters=trim", "text? about_me?=null filters=trim"),
    ("text description? filters=trim", "text? description?=null filters=trim"),
    ("json adoption_preferences?", "json? adoption_preferences?=null"),
)


def optional_declaration_fix(source):
    for before, after in OPTIONAL_FIXES:
        if source.count(before) != 1:
            raise RuntimeError("OPTIONAL_BASELINE_DIVERGED")
        source = source.replace(before, after, 1)
    return source


def optional_source_signature(source):
    # Native export omits explicit null defaults on these nullable optional
    # declarations. Callers must verify the native input schema independently.
    for type_name, name, tail in (("text","about_me",r"(?=\s+filters=trim[ \t]*$)"),
                                  ("text","description",r"(?=\s+filters=trim[ \t]*$)"),
                                  ("json","adoption_preferences",r"[ \t]*$")):
        pattern = rf"(?m)^(\s*{type_name}\?\s+{name}\?)\s*=\s*null{tail}"
        source = re.sub(pattern, r"\1", source)
    return canonical_source(source)


def strict_profile_fix(source):
    strict = (ROOT / "staging/xano-profile-strict/account/profile_PATCH.xs").read_text(encoding="utf-8")
    start, end = strict.index("    // Raw request body;"), strict.index("    db.get user {")
    guard = strict[start:end]
    base = (ROOT / "backups/xano-definitions/20261127T130426Z-profile-optionals/profile_PATCH.candidate.xs").read_text(encoding="utf-8")
    if (optional_source_signature(strict[:start] + strict[end:]) != optional_source_signature(base) or source.count("    db.get user {") != 1
            or "util.get_raw_input" in source
            or optional_source_signature(source) != optional_source_signature(base)):
        raise RuntimeError("STRICT_CANDIDATE_OUTSIDE_AUTHORIZED_GUARD")
    return source.replace("    db.get user {", guard + "    db.get user {", 1)


def table_definitions(client):
    response = client.get("workspace/151970/table", params={**PARAMS, "per_page":100})
    response.raise_for_status()
    body = response.json()
    if isinstance(body,dict) and body.get("nextPage"):
        raise RuntimeError("UNEXPECTED_TABLE_PAGINATION")
    return body if isinstance(body,list) else body["items"]


def table_signatures(tables):
    return {str(table["id"]):digest(source_of(table)) for table in tables}


def all_endpoint_definitions(client):
    def read(path):
        response = client.get(path, params={**PARAMS, "per_page": 100})
        response.raise_for_status()
        body = response.json()
        if isinstance(body, dict) and body.get("nextPage"):
            raise RuntimeError("UNEXPECTED_PAGINATION")
        return body if isinstance(body, list) else body["items"]
    groups = read("workspace/151970/apigroup")
    return {str(group["id"]): read(f'workspace/151970/apigroup/{group["id"]}/api')
            for group in groups}


def correction_resource(client):
    response = client.get(ENDPOINTS + "/4138794", params=PARAMS)
    response.raise_for_status()
    resource = response.json()
    if (resource.get("id") != 4138794 or resource.get("verb") != "PATCH"
            or resource.get("name") != "account/profile" or resource.get("auth") != 897554
            or resource.get("draft_updated_at") or resource.get("cache", {}).get("active") is not False):
        raise RuntimeError("TARGET_IDENTITY_OR_SETTINGS_DIVERGED")
    return resource


def correct_optionals(client, *, publish=False, snapshot=None, kind="optionals"):
    """Only PUT 4138794. Never retries a mutation or executes a functional API."""
    if kind not in ("optionals", "strict"):
        raise RuntimeError("UNKNOWN_CORRECTION_KIND")
    build = optional_declaration_fix if kind == "optionals" else strict_profile_fix
    if snapshot is None:
        if publish:
            raise RuntimeError("VALIDATED_SNAPSHOT_REQUIRED")
        previous = ROOT / ("backups/local-validation/20261127T123717Z-profile-nullable-preflight" if kind == "optionals"
                           else "backups/xano-definitions/20261127T130426Z-profile-optionals")
        old_manifest = json.loads((previous / "manifest.json").read_text(encoding="utf-8"))
        hashes = old_manifest["definition_files"] if kind == "optionals" else {**old_manifest["file_hashes"], **old_manifest["verification_file_hashes"]}
        for name, expected_hash in hashes.items():
            if hashlib.sha256((previous / name).read_bytes()).hexdigest() != expected_hash:
                raise RuntimeError("PREVIOUS_BACKUP_HASH_MISMATCH")
        if kind == "optionals" and hashlib.sha256(SOURCE.read_bytes()).hexdigest() != old_manifest["candidate_sha256"]:
            raise RuntimeError("LOCAL_CANDIDATE_HASH_MISMATCH")
        baseline = correction_resource(client)
        old = json.loads((previous / ("4138794.json" if kind == "optionals" else "profile_PATCH.published.json")).read_text(encoding="utf-8"))
        if baseline != old:
            raise RuntimeError("PUBLISHED_DEFINITION_CHANGED_SINCE_RECONCILIATION")
        candidate = build(source_of(baseline))
        expected = SOURCE if kind == "optionals" else ROOT / "staging/xano-profile-strict/account/profile_PATCH.xs"
        if optional_source_signature(candidate) != optional_source_signature(expected.read_text(encoding="utf-8")):
            raise RuntimeError("CANDIDATE_OUTSIDE_THREE_DECLARATIONS")
        spec = client.get(client.base_url.copy_with(path="/apispec:meta"), params={"type": "json"})
        spec.raise_for_status()
        contract = spec.json()["paths"]["/workspace/{workspace_id}/apigroup/{apigroup_id}/api/{api_id}"]["put"]
        if "text/x-xanoscript" not in contract.get("requestBody", {}).get("content", {}):
            raise RuntimeError("SELECTIVE_XANOSCRIPT_PUT_NOT_SUPPORTED")
        endpoints = all_endpoint_definitions(client)
        tables = table_definitions(client) if kind == "strict" else None
        snapshot = ROOT / "backups/xano-definitions" / (dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-profile-" + kind)
        snapshot.mkdir(exist_ok=False)
        files = {"profile_PATCH.before.json": json.dumps(baseline, ensure_ascii=False, indent=2),
                 "endpoints.before.json": json.dumps(endpoints, ensure_ascii=False, indent=2),
                 "profile_PATCH.candidate.xs": candidate,
                 "profile_PATCH.rollback.xs": source_of(baseline)}
        if tables is not None:
            files["tables.before.json"] = json.dumps(tables,ensure_ascii=False,indent=2)
        for name, value in files.items():
            (snapshot / name).write_text(value, encoding="utf-8")
        hashes = {name: hashlib.sha256((snapshot / name).read_bytes()).hexdigest() for name in files}
        manifest = {"workspace":151970, "branch":"v1", "group":434180, "endpoint":4138794,
                    "operator_reconciliation_confirmed":True, "kind":kind,
                    "scope":"three optional declarations only" if kind == "optionals" else "raw JSON root allowlist guard before database only",
                    "file_hashes":hashes, "syntax_validated":False, "update_attempted":False,
                    "published":False, "records_accessed":False, "functional_writes_executed":False}
        (snapshot / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print("CORRECTION_PREFLIGHT_OK", snapshot.relative_to(ROOT))
        return snapshot
    snapshot = snapshot.resolve()
    if not snapshot.is_relative_to((ROOT / "backups/xano-definitions").resolve()):
        raise RuntimeError("SNAPSHOT_OUTSIDE_BACKUPS")
    path = snapshot / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("kind", "optionals") != kind:
        raise RuntimeError("SNAPSHOT_KIND_MISMATCH")
    if (manifest.get("workspace"),manifest.get("branch"),manifest.get("group"),manifest.get("endpoint")) != (151970,"v1",434180,4138794):
        raise RuntimeError("SNAPSHOT_TARGET_MISMATCH")
    for name, expected_hash in manifest["file_hashes"].items():
        if Path(name).name != name or hashlib.sha256((snapshot / name).read_bytes()).hexdigest() != expected_hash:
            raise RuntimeError("SNAPSHOT_HASH_MISMATCH")
    baseline = json.loads((snapshot / "profile_PATCH.before.json").read_text(encoding="utf-8"))
    endpoints = json.loads((snapshot / "endpoints.before.json").read_text(encoding="utf-8"))
    candidate = (snapshot / "profile_PATCH.candidate.xs").read_text(encoding="utf-8")
    if candidate != build(source_of(baseline)):
        raise RuntimeError("UNAUTHORIZED_CANDIDATE_DIFF")
    if publish:
        if manifest.get("update_attempted") or not manifest.get("syntax_validated") or not manifest.get("operator_reconciliation_confirmed"):
            raise RuntimeError("UPDATE_ALREADY_ATTEMPTED_OR_NOT_VALIDATED")
        if correction_resource(client) != baseline or all_endpoint_definitions(client) != endpoints:
            raise RuntimeError("CONCURRENT_ENDPOINT_CHANGE")
        if kind == "strict" and table_signatures(table_definitions(client)) != table_signatures(json.loads((snapshot/"tables.before.json").read_text(encoding="utf-8"))):
            raise RuntimeError("CONCURRENT_TABLE_CHANGE")
        manifest["update_attempted"] = True
        path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        # The only mutation. Never retry on timeout, rejection, or ambiguous result.
        response = client.put(ENDPOINTS + "/4138794", params={"publish":"true", "branch":"v1"},
                              content=candidate.encode("utf-8"), headers={"Content-Type":"text/x-xanoscript"})
        manifest["update_http"] = response.status_code
        path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        response.raise_for_status()
    current = correction_resource(client)
    old_input = {v["name"]:v for v in baseline["input"]}
    new_input = {v["name"]:v for v in current["input"]}
    expected_input = json.loads(json.dumps(old_input))
    for name in ("about_me","description","adoption_preferences"):
        expected_input[name].update(nullable=True, default=None)
    if new_input != expected_input:
        raise RuntimeError("PUBLISHED_INPUT_SCHEMA_DIVERGED")
    if optional_source_signature(source_of(current)) != optional_source_signature(candidate):
        raise RuntimeError("PUBLISHED_SOURCE_NOT_CONFIRMED_NO_RETRY")
    excluded = {"input","xanoscript","updated_at"}
    if {k:v for k,v in current.items() if k not in excluded} != {k:v for k,v in baseline.items() if k not in excluded}:
        raise RuntimeError("OTHER_TARGET_SETTINGS_CHANGED")
    after = all_endpoint_definitions(client)
    without_target = lambda data: {group: [api for api in rows if api["id"] != 4138794] for group,rows in data.items()}
    if without_target(after) != without_target(endpoints):
        raise RuntimeError("OTHER_ENDPOINT_CHANGED")
    if kind == "strict":
        after_tables = table_definitions(client)
        if table_signatures(after_tables) != table_signatures(json.loads((snapshot/"tables.before.json").read_text(encoding="utf-8"))):
            raise RuntimeError("TABLE_DEFINITION_CHANGED")
        (snapshot/"tables.after.json").write_text(json.dumps(after_tables,ensure_ascii=False,indent=2),encoding="utf-8")
        manifest["table_definitions_unchanged"] = True
    (snapshot / "profile_PATCH.published.json").write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
    (snapshot / "endpoints.after.json").write_text(json.dumps(after, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest.update(published=True, other_endpoints_unchanged=True, get_4113519_unchanged=True,
                    authentication_authorization_unchanged=True, nullable_defaults_verified=True,
                    export_normalization="explicit null defaults omitted on the three nullable optional declarations; native input schema checked",
                    published_sha256=digest(source_of(current)), verified_at=dt.datetime.now(dt.timezone.utc).isoformat())
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("CORRECTION_PUBLISHED_VERIFIED",4138794,"OTHER_ENDPOINTS_UNCHANGED")
    return snapshot


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def source_of(resource):
    return resource["xanoscript"]["value"]


def inventory(client):
    response = client.get(ENDPOINTS, params={**PARAMS, "per_page": 100})
    response.raise_for_status()
    data = response.json()
    if isinstance(data, dict) and data.get("nextPage"):
        raise RuntimeError("Paginação inesperada; publicação interrompida.")
    return data if isinstance(data, list) else data["items"]


def signature(rows):
    return {str(r["id"]): digest(json.dumps(r, sort_keys=True)) for r in rows}


def canonical_source(source):
    # Formatting outside literals may change in the native exporter. Whitespace
    # and commas INSIDE a quoted value must remain significant.
    source = re.sub(r"(?m)^\s*(guid\s*=.*|tags\s*=.*)$", "", source)
    parts, index = [], 0
    while index < len(source):
        if source.startswith("//", index):
            end = source.find("\n", index)
            index = len(source) if end < 0 else end + 1
        elif source.startswith("```", index):
            index += 3
        elif source[index] in ('"', "'"):
            quote, start = source[index], index
            index += 1
            while index < len(source):
                if source[index] == "\\":
                    index += 2
                elif source[index] == quote:
                    index += 1
                    break
                else:
                    index += 1
            parts.append(source[start:index])
        else:
            if not source[index].isspace() and source[index] != ",":
                parts.append(source[index])
            index += 1
    value = "".join(parts)
    # The native exporter removes exactly this redundant grouping. Do not strip
    # arbitrary parentheses, which could hide a meaningful expression change.
    return value.replace('$normalized_uf===""||($ufs|some:$$===$normalized_uf)',
                         '$normalized_uf===""||$ufs|some:$$===$normalized_uf')


def verify_created(client, folder):
    folder = folder.resolve()
    if not folder.is_relative_to((ROOT / "backups/xano-definitions").resolve()):
        raise RuntimeError("Snapshot fora do diretório autorizado.")
    path = folder / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    endpoint_id = manifest["endpoint_id"]
    assert type(endpoint_id) is int and endpoint_id != 4113519
    response = client.get(ENDPOINTS + "/" + str(endpoint_id), params=PARAMS)
    response.raise_for_status()
    published = response.json()
    actual = source_of(published)
    candidate = (folder / "profile_PATCH.candidate.xs").read_text(encoding="utf-8")
    assert digest(candidate) == manifest["candidate_sha256"]
    assert canonical_source(actual) == canonical_source(candidate), "Divergência de código."
    assert published["auth"] == 897554 and published["verb"] == "PATCH" and published["name"] == "account/profile"
    assert published.get("draft_updated_at") is None and published["cache"]["active"] is False
    rows = inventory(client)
    assert signature([r for r in rows if r["id"] != endpoint_id]) == manifest["baseline_endpoints"]
    schema = client.get("workspace/151970/table/897554", params={"include_xanoscript": "true", "branch": "v1"})
    schema.raise_for_status()
    assert digest(source_of(schema.json())) == manifest["user_sha256"]
    manifest.update(published=True, published_sha256=digest(actual), cache_active=False,
                    other_endpoints_unchanged=True, user_schema_unchanged=True,
                    export_difference="redundant parentheses around preferred UF membership",
                    verified_at=dt.datetime.now(dt.timezone.utc).isoformat())
    (folder / "profile_PATCH.published.xs").write_text(actual, encoding="utf-8")
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("Publicação conferida por GET administrativo. PATCH ID:", endpoint_id)
    print("GET 4113519, outros endpoints e schema user preservados; cache inativo.")


def preflight(client):
    spec = client.get(client.base_url.copy_with(path="/apispec:meta"), params={"type": "json"})
    spec.raise_for_status()
    contract = spec.json()["paths"]["/workspace/{workspace_id}/apigroup/{apigroup_id}/api"]["post"]
    if "text/x-xanoscript" not in contract.get("requestBody", {}).get("content", {}):
        raise RuntimeError("Criação seletiva por XanoScript não comprovada.")
    rows = inventory(client)
    if any(r["name"].strip("/") == "account/profile" and r["verb"] == "PATCH" for r in rows):
        raise RuntimeError("PATCH já existe; não criar duplicata ou sobrescrever recurso.")
    profile = next(r for r in rows if r["id"] == 4113519)
    expected = (ROOT / "backups/xano-definitions/20261110-account-profile-header-fix/profile_GET.after.xs").read_text(encoding="utf-8")
    if source_of(profile) != expected or profile.get("auth") != 897554 or profile.get("draft_updated_at"):
        raise RuntimeError("GET existente mudou ou possui draft; revisar antes da publicação.")
    response = client.get("workspace/151970/table/897554", params={"include_xanoscript": "true", "branch": "v1"})
    response.raise_for_status()
    table = response.json()
    # Schema only: no content/records endpoints are used.
    normalized = lambda s: re.sub(r"\s+|,", "", re.sub(r"(?m)^\s*(//[^\n]*|guid\s*=.*|tags\s*=.*)$", "", s))
    if normalized(source_of(table)) != normalized((ROOT / "xano/table/user.xs").read_text(encoding="utf-8")):
        raise RuntimeError("Schema user divergiu do contrato local.")
    return rows, profile, table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--verify-snapshot", type=Path)
    parser.add_argument("--correct-optionals", action="store_true")
    parser.add_argument("--strict-profile", action="store_true")
    parser.add_argument("--correction-snapshot", type=Path)
    args = parser.parse_args()
    if args.correct_optionals and args.strict_profile:
        raise RuntimeError("CONFLICTING_CORRECTIONS")
    if args.correct_optionals or args.strict_profile:
        from inspect_batch_bc import client as paced_client
        with paced_client() as client:
            correct_optionals(client, publish=args.publish, snapshot=args.correction_snapshot,
                              kind="strict" if args.strict_profile else "optionals")
        return
    raw = (Path.home() / ".xano/credentials.yaml").read_text(encoding="utf-8")
    values = {k: v.strip().strip('"').strip("'") for k, v in re.findall(r"^\s*(instance_origin|access_token):\s*(.+)$", raw, re.M)}
    # Do not print credentials, HTTP error objects, request/response bodies.
    origin = values["instance_origin"].rstrip("/")
    with httpx.Client(base_url=origin + "/api:meta/", timeout=40,
                      headers={"Authorization": "Bearer " + values["access_token"], "X-Branch": "v1"}) as client:
        if args.verify_snapshot:
            verify_created(client, args.verify_snapshot)
            return
        rows, profile, table = preflight(client)
        candidate = SOURCE.read_text(encoding="utf-8")
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        folder = ROOT / "backups/xano-definitions" / (stamp + "-batch-a-profile")
        folder.mkdir(exist_ok=False)
        (folder / "profile_GET.before.xs").write_text(source_of(profile), encoding="utf-8")
        (folder / "user.before.xs").write_text(source_of(table), encoding="utf-8")
        (folder / "profile_PATCH.candidate.xs").write_text(candidate, encoding="utf-8")
        rollback = '''// Emergency write-disable candidate; requires selective rollback authorization.
query "account/profile" verb=PATCH {
  api_group = "Authentication"
  auth = "user"
  input {}
  stack {
    util.set_header {
      value = "Cache-Control: private, no-store"
      duplicates = "replace"
    }
    precondition (false) {
      error_type = "accessdenied"
      error = "Atualizacao temporariamente indisponivel."
    }
  }
  response = null
  history = 0
}
'''
        (folder / "profile_PATCH.rollback.xs").write_text(rollback, encoding="utf-8")
        manifest = {"workspace_id": 151970, "branch": "v1", "apigroup_id": 434180,
                    "candidate_sha256": digest(candidate), "get_sha256": digest(source_of(profile)),
                    "user_sha256": digest(source_of(table)), "baseline_endpoints": signature(rows),
                    "records_included": False, "credentials_included": False,
                    "published": False, "functional_write_tests_executed": False}
        manifest_path = folder / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print("Preflight aprovado. Snapshot:", folder.relative_to(ROOT))
        print("Método seletivo: POST de um único endpoint; GET/schema preservados.")
        if not args.publish:
            return
        # Recheck immediately before the only remote mutation. Never retry a POST.
        latest, _, _ = preflight(client)
        if signature(latest) != signature(rows) or SOURCE.read_text(encoding="utf-8") != candidate:
            raise RuntimeError("Concorrência detectada; publicação interrompida.")
        response = client.post(ENDPOINTS, params={"publish": "true", "include_xanoscript": "true", "branch": "v1"},
                               content=candidate.encode("utf-8"), headers={"Content-Type": "text/x-xanoscript"})
        manifest["creation_http"] = response.status_code
        manifest["creation_attempted"] = True
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        response.raise_for_status()
        created = response.json()
        endpoint_id = created["id"]
        manifest["endpoint_id"] = endpoint_id
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        response = client.get(ENDPOINTS + "/" + str(endpoint_id), params=PARAMS)
        response.raise_for_status()
        published = response.json()
        actual = source_of(published)
        (folder / "profile_PATCH.published.xs").write_text(actual, encoding="utf-8")
        after = inventory(client)
        previous = [r for r in after if r["id"] != endpoint_id]
        assert signature(previous) == signature(rows), "Outro endpoint mudou; não repetir criação."
        assert published["name"] == "account/profile" and published["verb"] == "PATCH"
        assert published["auth"] == 897554 and not published.get("draft_updated_at")
        assert published.get("cache", {}).get("active") is False
        # Export formatting can change; compare tokens without comments/whitespace.
        assert canonical_source(actual) == canonical_source(candidate), "Código publicado diverge; investigar sem repetir POST."
        schema = client.get("workspace/151970/table/897554", params={"include_xanoscript": "true", "branch": "v1"})
        schema.raise_for_status()
        assert source_of(schema.json()) == source_of(table), "Schema mudou durante a operação."
        manifest.update(published=True, published_sha256=digest(actual), cache_active=False,
                        other_endpoints_unchanged=True, user_schema_unchanged=True,
                        verified_at=dt.datetime.now(dt.timezone.utc).isoformat())
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print("PATCH publicado e conferido. Endpoint ID:", endpoint_id)
        print("GET, demais endpoints e schema user preservados. Nenhum teste de escrita executado.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        if isinstance(error, httpx.HTTPStatusError):
            print("META_HTTP:", error.response.status_code)
        print("Categoria:", type(error).__name__)
        print("Operação interrompida. Detalhes pessoais/HTTP suprimidos; conferir manifesto antes de qualquer repetição.")
        sys.exit(1)
