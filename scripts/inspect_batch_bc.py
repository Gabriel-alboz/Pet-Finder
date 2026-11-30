"""Read-only administrative snapshot and native creation contract, never records."""
import datetime as dt
import json
from pathlib import Path
import re
import time
from urllib.parse import urlsplit
import httpx

ROOT = Path(__file__).resolve().parents[1]


def client():
    raw = (Path.home() / ".xano/credentials.yaml").read_text(encoding="utf-8")
    values = {k: v.strip().strip('"').strip("'") for k, v in re.findall(r"^\s*(instance_origin|access_token):\s*(.+)$", raw, re.M)}
    origin = urlsplit(values["instance_origin"])
    if (origin.scheme != "https" or not origin.hostname or origin.username or origin.password or origin.query or origin.fragment or origin.path not in ("", "/") or not values["access_token"]):
        raise RuntimeError("CONFIGURACAO_ADMIN_INVALIDA")
    last = [0.0]
    def pace_admin(request):
        time.sleep(max(0, 3 - (time.monotonic() - last[0])))
        last[0] = time.monotonic()
    return httpx.Client(base_url=values["instance_origin"].rstrip("/") + "/api:meta/", timeout=40,
                        event_hooks={"request": [pace_admin]},
                        headers={"Authorization": "Bearer " + values["access_token"], "X-Branch": "v1"})


def get(c, path):
    r = c.get(path, params={"branch": "v1", "include_xanoscript": "true", "per_page": 100})
    r.raise_for_status()
    return r.json()


def rows(body):
    if isinstance(body, list):
        return body
    if body.get("nextPage"):
        raise RuntimeError("PAGINACAO_NAO_PREVISTA")
    return body["items"]


def inventory(c):
    tables = rows(get(c, "workspace/151970/table"))
    groups = rows(get(c, "workspace/151970/apigroup"))
    apis = {str(group["id"]): rows(get(c, f'workspace/151970/apigroup/{group["id"]}/api')) for group in groups}
    return {"tables": tables, "groups": groups, "apis": apis}


def main():
    with client() as c:
        state = inventory(c)
        r = c.get(c.base_url.copy_with(path="/apispec:meta"), params={"type": "json"})
        r.raise_for_status()
        spec = r.json()
    folder = ROOT / "backups/xano-definitions" / (dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-bc-preflight")
    folder.mkdir()
    (folder / "definitions.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    contracts = {p: {"post": data["post"]} for p, data in spec["paths"].items() if p in
                 {"/workspace/{workspace_id}/table", "/workspace/{workspace_id}/apigroup", "/workspace/{workspace_id}/apigroup/{apigroup_id}/api"}}
    (folder / "creation-contract.json").write_text(json.dumps({"paths": contracts, "components": spec.get("components", {})}, indent=2), encoding="utf-8")
    print("Snapshot:", folder.relative_to(ROOT))
    print("Tables:", [(t["id"], t["name"]) for t in state["tables"]])
    print("Groups:", [(g["id"], g["name"]) for g in state["groups"]])
    for p, data in contracts.items():
        print(p, json.dumps(data["post"].get("requestBody", {}))[:6000])


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("Auditoria interrompida:", type(error).__name__)
        raise SystemExit(1)
