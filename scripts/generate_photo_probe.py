"""Generate a tiny synthetic JPEG probe, with no user data or external calls."""
import base64
import hashlib
from io import BytesIO
from pathlib import Path
from PIL import Image


def main():
    buffer = BytesIO()
    with Image.new("RGB", (2, 2), "red") as image:
        image.save(buffer, format="JPEG", quality=75)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    checksum = hashlib.sha256(encoded.encode("ascii")).hexdigest()
    source = f'''// Synthetic 2x2 JPEG, no records, credentials or external data.
function photo_runtime_probe {{
  input {{}}
  stack {{
    var $encoded {{ value = "{encoded}" }}
    storage.create_file_resource {{
      filename = "synthetic-probe.jpg"
      filedata = ($encoded|base64_decode)
    }} as $resource
    storage.read_file_resource {{
      value = $resource
    }} as $readback
  }}
  response = {{readback_matches: ($readback|base64_encode) === $encoded, digest_matches: ($encoded|sha256) === "{checksum}"}}
}}
'''
    path = Path(__file__).resolve().parents[1] / "staging/photo-upload/photo_runtime_probe.xs"
    path.write_text(source, encoding="utf-8")
    print("Sondagem JPEG sintética preparada.")


if __name__ == "__main__":
    main()
