"""Read-only native Meta API contract inspection. No function execution."""
import json
from inspect_batch_bc import ROOT, client


def main():
    with client() as c:
        response = c.get(c.base_url.copy_with(path="/apispec:meta"), params={"type": "json"})
        response.raise_for_status()
        spec = response.json()
    paths = {path: operations for path, operations in spec["paths"].items()
             if any(word in path for word in ("debug", "draft", "run", "test")) or path.endswith("/apigroup/{apigroup_id}/api/{api_id}")}
    folder = ROOT / "backups/local-validation"
    folder.mkdir(exist_ok=True)
    (folder / "xano-debug-contract.json").write_text(json.dumps({"paths": paths}, indent=2), encoding="utf-8")
    for path, operations in paths.items():
        for method, data in operations.items():
            if not isinstance(data, dict):
                continue
            props = {mime: list(body.get("schema", {}).get("properties", {})) for mime, body in data.get("requestBody", {}).get("content", {}).items()}
            print(method, path, "parameters", [p["name"] for p in data.get("parameters", [])], "body", props)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("Contract inspection stopped:", type(error).__name__)
        raise SystemExit(1)
