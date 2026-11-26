"""Compare bundled CSV with official UCI archive; never replace the input."""
import hashlib
import csv
import io
import json
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = "https://archive.ics.uci.edu/static/public/697/predict+students+dropout+and+academic+success.zip"


def main():
    local = (ROOT / "data/raw/uci_dropout.csv").read_bytes()
    with urllib.request.urlopen(URL, timeout=60) as response:
        archive = response.read()
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        name = next(n for n in z.namelist() if n.endswith("data.csv"))
        official = z.read(name)
    def records(content):
        return list(csv.reader(io.StringIO(content.decode("utf-8-sig"), newline=""), delimiter=";"))
    parsed_equal = records(local) == records(official)
    result = {"source": URL, "checked_at": datetime.now(timezone.utc).isoformat(),
              "archive_sha256": hashlib.sha256(archive).hexdigest(),
              "local_csv_sha256": hashlib.sha256(local).hexdigest(),
              "official_csv_sha256": hashlib.sha256(official).hexdigest(),
              "byte_identical": local == official, "csv_records_identical": parsed_equal,
              "records_including_header": len(records(local)),
              "newline_normalized_identical": local.replace(b"\r\n", b"\n") == official.replace(b"\r\n", b"\n")}
    (ROOT / "reports/data_provenance.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not parsed_equal:
        raise SystemExit("Source mismatch: review provenance before making equivalence claims")


if __name__ == "__main__":
    main()
