#!/usr/bin/env python3
"""
Agent Runner (Actions-friendly)
- Creates a short-lived JWT signed by SERVICE_JWT_PRIVATE_KEY identifying AGENT_ID
- Calls repository_dispatch with payload: { jwt, directive }
- The bridge_inbox/process_inbox.js (in repo) should validate the jwt using SERVICE_JWT_PUBLIC_KEY
Notes:
- Requires secrets.SERVICE_JWT_PRIVATE_KEY to be set (PEM, newlines preserved).
- This script is safe for Actions; GITHUB_TOKEN (provided by Actions env) is used implicitly by `gh api` or curl Authorization header.
"""
import json
import os
import sys
import time

import jwt
import requests

REPO = os.environ.get("REPO")
AGENT_ID = os.environ.get("AGENT_ID", "AutonomousCodeImprover")
SERVICE_JWT_PRIVATE_KEY = os.environ.get("SERVICE_JWT_PRIVATE_KEY")
AUD = os.environ.get("SERVICE_JWT_AUD", "aican-bridge")
GITHUB_API = "https://api.github.com"

if not REPO or not SERVICE_JWT_PRIVATE_KEY:
    print(
        "ERROR: REPO and SERVICE_JWT_PRIVATE_KEY environment variables must be set", file=sys.stderr
    )
    sys.exit(2)

# Build a short-lived JWT
now = int(time.time())
payload = {"iat": now - 30, "exp": now + 120, "aud": AUD, "sub": AGENT_ID}

# SERVICE_JWT_PRIVATE_KEY may be stored with literal \n; normalize
pem = SERVICE_JWT_PRIVATE_KEY.replace("\\n", "\n")

token = jwt.encode(payload, pem, algorithm="RS256")
directive = {
    "correlation_id": f"{AGENT_ID}-{int(time.time())}",
    "agentId": AGENT_ID,
    "summary": "agent-exec: scheduled task",
    "meta": {"confidence": 0.99, "source": "agent_executor_workflow"},
}

client_payload = {"jwt": token, "directive": directive}
dispatch_url = f"{GITHUB_API}/repos/{REPO}/dispatches"

# Use the GITHUB_TOKEN if present in environment; otherwise expect gh auth for local run
gh_token = os.environ.get("GITHUB_TOKEN")
headers = {
    "Accept": "application/vnd.github+json",
}
if gh_token:
    headers["Authorization"] = f"token {gh_token}"

resp = requests.post(
    dispatch_url,
    headers=headers,
    json={"event_type": "agent_directive", "client_payload": client_payload},
)
if resp.status_code in (204, 201, 202):
    print("dispatch ok:", resp.status_code)
else:
    print("dispatch failed:", resp.status_code, resp.text)
    sys.exit(3)
