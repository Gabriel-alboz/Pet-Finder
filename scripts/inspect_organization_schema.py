"""Read only the definition of the newly created opt-in table, never records."""
import json
from inspect_batch_bc import client, get, ROOT


def main():
    with client() as c:
        definition = get(c, "workspace/151970/table/918440")
        endpoint = get(c, "workspace/151970/apigroup/441647/api/4139043")
    # Administrative definition contains schema, not table content or credentials.
    folder = ROOT / "backups/xano-definitions/20261126T181121Z-batch-b-organizations-read"
    (folder / "table-definition.json").write_text(json.dumps(definition, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "list-api-definition.json").write_text(json.dumps(endpoint, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Chaves de definicao da API:", sorted(endpoint))
    for key in ("input", "inputs"):
        if key in endpoint:
            print("Schema de entrada:", json.dumps(endpoint[key], ensure_ascii=True))
    print("Schema preservado. Chaves de metadados:", sorted(definition))
    for field in definition.get("schema", []):
        if isinstance(field, dict) and field.get("name") == "published":
            print("Definicao do campo booleano:", json.dumps(field, ensure_ascii=True))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("LEITURA_INTERROMPIDA:", type(error).__name__)
        raise SystemExit(1)
