"""Run both real-data workflows, API integration and the existing dashboard build.

Run from repository root: .venv/Scripts/python.exe scripts/smoke.py
"""
import os
import argparse
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-training", action="store_true", help="verify existing real-data artifacts without refitting")
    args = parser.parse_args()
    for port in ([5173] if args.skip_training else [5173, 8000]):
        try:
            connection = socket.create_connection(("127.0.0.1", port), timeout=0.5)
        except OSError:
            continue
        connection.close()
        raise SystemExit(f"Stop the local service on port {port} before this smoke run to avoid Windows file locks or concurrent artifact reads.")
    env = {**os.environ, "PYTHONUTF8": "1", "ML_JOBS": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    prefix = [npm] if npm else [shutil.which("node") or "node", str(ROOT / ".tools/package/bin/npm-cli.js")]
    frontend = ROOT / "dashboard/frontend"
    subprocess.run([*prefix, "ci"], cwd=frontend, env=env, check=True)
    subprocess.run([*prefix, "run", "build"], cwd=frontend, env=env, check=True)
    commands = [] if args.skip_training else [[sys.executable, "run_pipeline.py"], [sys.executable, "-m", "src.admission"]]
    commands.append([sys.executable, "-m", "pytest", "-q"])
    for command in commands:
        subprocess.run(command, cwd=ROOT, env=env, check=True)
    print("PASS: API tests and dashboard build with existing trained artifacts" if args.skip_training
          else "PASS: real-data pipelines, API tests and dashboard build")


if __name__ == "__main__":
    main()
