"""Bootstrap npm under .tools after checking registry package integrity."""
import base64
import hashlib
import io
import json
import tarfile
import urllib.request
from pathlib import Path

target = Path(__file__).resolve().parents[1] / ".tools"
target.mkdir(exist_ok=True)
with urllib.request.urlopen("https://registry.npmjs.org/npm/11.6.2", timeout=30) as response:
    metadata = json.load(response)
with urllib.request.urlopen(metadata["dist"]["tarball"], timeout=60) as response:
    content = response.read()
actual = "sha512-" + base64.b64encode(hashlib.sha512(content).digest()).decode()
if actual != metadata["dist"]["integrity"]:
    raise SystemExit("npm package integrity mismatch")
with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as archive:
    archive.extractall(target, filter="data")
print("Installed npm 11.6.2 under", target / "package")
