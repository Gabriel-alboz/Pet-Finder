"""Run the local synthetic photo probe without publishing or touching records."""
from pathlib import Path
from scripts.inspect_batch_bc import client


def main():
    path = Path(__file__).resolve().parents[1] / "staging/photo-upload/photo_runtime_probe.xs"
    source = path.read_text(encoding="utf-8")
    if any(term in source for term in ("db.", "storage.create_image", "storage.create_attachment", "$env.", "api.request")):
        raise ValueError("Unsafe probe")
    with client() as connection:
        response = connection.post("workspace/151970/multidoc/debug", params={"entry_obj_type": "function", "entry_obj_name": "photo_runtime_probe", "input": "{}"}, content=source.encode("utf-8"), headers={"Content-Type": "text/x-xanoscript"})
    print("Debug HTTP:", response.status_code)
    if response.status_code == 200:
        body = response.json()
        print("Tipo retornado:", type(body).__name__)
        print("Chaves:", sorted(body) if isinstance(body, dict) else [])
        if isinstance(body, dict):
            print("Status:", body.get("status"))
            print("Exceção presente:", bool(body.get("exception")))
            failure = body.get("exception")
            if isinstance(failure, dict):
                print("Campos técnicos da exceção:", sorted(failure))
                allowed_types = {"accessdenied", "access_denied", "permission", "fatal", "ERROR_CODE_ACCESS_DENIED", "ERROR_FATAL"}
                error_type = failure.get("error_type")
                print("Tipo técnico:", error_type if error_type in allowed_types else "não classificado")
                for key in ("message", "name", "code"):
                    if isinstance(failure.get(key), str):
                        text = failure[key].lower()
                        print("Categoria", key + ":", ",".join(word for word in ("input", "unknown", "not found", "missing", "permission", "name", "invalid", "file", "unsupported", "access", "access denied", "syntax", "function", "resource", "debug", "plan", "license", "scope", "forbidden", "feature", "available", "disabled") if word in text) or "outra")
            warning = body.get("warning")
            if isinstance(warning, str):
                warning = warning.lower()
                print("Categoria do aviso:", ",".join(word for word in ("access", "permission", "plan", "license", "scope", "feature", "available", "disabled", "debug", "limit") if word in warning) or "outra")
            debug_id = body.get("debug_id")
            if isinstance(debug_id, str) and debug_id.isalnum():
                print("Identificador disponível para leitura de resultado:", True)
                with client() as connection:
                    detail = connection.get(f"workspace/151970/multidoc/debug/{debug_id}")
                print("Leitura do resultado HTTP:", detail.status_code)
                if detail.status_code == 200:
                    value = detail.json()
                    print("Chaves do resultado:", sorted(value) if isinstance(value, dict) else [])
                    print("Status do resultado:", value.get("status") if isinstance(value, dict) else "outro")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("Sondagem interrompida:", type(error).__name__)
