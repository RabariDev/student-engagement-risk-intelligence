"""Inventory project files and scan staged text without revealing secret values."""
import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".git", ".venv", ".tools", "node_modules", "dist", "__pycache__", ".pytest_cache",
            "models", "mlruns", "mlflow_store", "tmp", "logs", "delta", "local_run"}
PATTERNS = [
    re.compile(r"gh[pousr]_" + r"[A-Za-z0-9]{30,}"),
    re.compile(r"github_pat_" + r"[A-Za-z0-9_]{40,}"),
    re.compile(r"AKIA" + r"[A-Z0-9]{16}"),
    re.compile(r"dapi" + r"[0-9a-f]{32}"),
    re.compile(r"sk-" + r"(?:proj-)?[A-Za-z0-9_-]{40,}"),
    re.compile(r"-----BEGIN " + r"(?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?i)(?:api_key|access_token|client_secret|password)\s*[=:]\s*['\"][A-Za-z0-9+/=_-]{20,}['\"]"),
]


def main():
    inventory = []
    for path in sorted(ROOT.rglob("*")):
        relative = path.relative_to(ROOT)
        if not path.is_file() or set(relative.parts) & EXCLUDED or path.suffix in {".log", ".tsbuildinfo"}:
            continue
        if relative.as_posix() in {"reports/source_inventory.json", "reports/secret_scan.json"}:
            continue
        content = path.read_bytes()
        item = {"path": relative.as_posix(), "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
        if path.suffix == ".py":
            tree = ast.parse(content.decode("utf-8-sig"))
            item["functions"] = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        inventory.append(item)
    (ROOT / "reports/source_inventory.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    staged = subprocess.check_output(["git", "diff", "--cached", "--name-only", "-z"], cwd=ROOT).decode().split("\0")
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    scan_names = sorted(set(filter(None, staged + tracked)))
    findings = []
    for name in scan_names:
        if not (ROOT / name).exists():
            continue
        content = (ROOT / name).read_bytes()
        if b"\0" in content:
            continue
        text = content.decode("utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), 1):
            if any(pattern.search(line) for pattern in PATTERNS):
                findings.append({"file": name, "line": number})
        if set(Path(name).parts) & EXCLUDED or Path(name).name == ".env":
            findings.append({"file": name, "reason": "excluded generated/private path staged"})
    report = {"scope": "all tracked and staged text files + excluded path check; heuristic, not a guarantee", "scanned_files": len(scan_names), "staged_files": len(list(filter(None, staged))), "findings": findings}
    (ROOT / "reports/secret_scan.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"inventory_files": len(inventory), **report}, indent=2))
    if findings:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
