"""
Mint a short-lived GitHub App installation token and export into GITHUB_ENV as INSTALLATION_TOKEN.
Inputs (env):
  - ORCHESTRATOR_APP_ID
  - ORCHESTRATOR_PRIVATE_KEY  (PEM string)
  - TARGET_REPO               (owner/repo)
"""

import os
import time

import jwt
import requests

app_id = int(os.environ["ORCHESTRATOR_APP_ID"])
private_key = os.environ["ORCHESTRATOR_PRIVATE_KEY"]
repo = os.environ["TARGET_REPO"]

now = int(time.time())
jwt_token = jwt.encode(
    {"iat": now - 60, "exp": now + 9 * 60, "iss": app_id}, private_key, algorithm="RS256"
)
headers = {"Authorization": f"Bearer {jwt_token}", "Accept": "application/vnd.github+json"}

# discover installation id for repo
inst = requests.get(
    f"https://api.github.com/repos/{repo}/installation", headers=headers, timeout=20
).json()
inst_id = inst.get("id")
if not inst_id:
    raise SystemExit(f"Installation not found for {repo}: {inst}")

tok = requests.post(
    f"https://api.github.com/app/installations/{inst_id}/access_tokens",
    headers=headers,
    json={},
    timeout=20,
).json()
token = tok.get("token")
if not token:
    raise SystemExit(f"Failed to mint installation token: {tok}")

gh_env = os.environ.get("GITHUB_ENV")
if gh_env:
    with open(gh_env, "a", encoding="utf-8") as f:
        f.write(f"INSTALLATION_TOKEN={token}\n")
print("OK: minted installation token")
