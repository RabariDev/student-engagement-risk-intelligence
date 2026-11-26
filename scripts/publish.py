"""Create an empty target only when absent, then push without force.

Uses Git Credential Manager through Git's standard credential protocol.
Never prints or persists credentials. Run without flags first; --publish requires
all validation and a clean committed tree to have been completed by the caller.
"""
import argparse
import base64
import json
import os
import subprocess
import urllib.error
import urllib.request

OWNER = "RabariDev"
NAME = "student-engagement-risk-intelligence"
URL = f"https://github.com/{OWNER}/{NAME}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
    credential = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n\n",
                                capture_output=True, text=True, env=env)
    fields = dict(line.split("=", 1) for line in credential.stdout.splitlines() if "=" in line)
    token = fields.get("password")
    if not token:
        raise SystemExit("No noninteractive GitHub credential available through Git Credential Manager. No repository created or pushed.")

    def api(path, payload=None):
        request = urllib.request.Request("https://api.github.com" + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                     "User-Agent": "student-engagement-local-publication", "Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)

    profile = api("/user")
    if profile["login"].lower() != OWNER.lower():
        raise SystemExit("Git credential account differs from requested owner. No publication performed.")
    print("Authenticated Git account:", profile["login"])
    exists = True
    try:
        repository = api(f"/repos/{OWNER}/{NAME}")
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise SystemExit(f"Repository lookup failed with HTTP {exc.code}; no changes made.")
        exists = False
    print("Target exists:", exists)
    if not args.publish:
        return
    if subprocess.check_output(["git", "status", "--porcelain"], text=True).strip():
        raise SystemExit("Commit the reviewed project before publication.")
    if exists:
        raise SystemExit("Target already exists; refusing to overwrite or push into it automatically.")
    try:
        repository = api("/user/repos", {"name": NAME, "private": False,
            "description": "Local student risk ML platform: admission-time modelling, calibration, MLflow, responsible AI and FastAPI. Adapted from The Dropout Signal.",
            "auto_init": False})
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"Repository creation failed with HTTP {exc.code}. No push attempted.")
    if repository.get("full_name", "").lower() != f"{OWNER}/{NAME}".lower():
        raise SystemExit("Unexpected repository creation result; no push attempted.")
    remotes = subprocess.check_output(["git", "remote"], text=True).splitlines()
    if "origin" in remotes:
        actual = subprocess.check_output(["git", "remote", "get-url", "origin"], text=True).strip()
        if actual.removesuffix(".git") != URL:
            raise SystemExit("Existing origin differs; left unchanged.")
    else:
        subprocess.run(["git", "remote", "add", "origin", URL + ".git"], check=True)
    subprocess.run(["git", "push", "-u", "origin", "main"], check=True, env=env)
    print("Published:", repository["html_url"])


if __name__ == "__main__":
    main()
