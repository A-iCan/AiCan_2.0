#!/usr/bin/env python3
"""
Mint a short-lived service JWT for an agent.
Usage:
  export SERVICE_JWT_PRIVATE_KEY="$(cat /path/to/key.pem)"
  python3 scripts/mint_service_jwt.py --agent-id code-improver --exp-seconds 300

This is an example helper for local/dev testing or for integration with Vault/CI.
Do NOT embed private keys in repo; use Secret Manager / Vault in production.
"""
import argparse
import os
import time
import uuid

import jwt

parser = argparse.ArgumentParser()
parser.add_argument("--agent-id", required=True, help="Agent identifier (subject)")
parser.add_argument("--exp-seconds", type=int, default=300, help="JWT lifetime seconds")
args = parser.parse_args()

pk = os.environ.get("SERVICE_JWT_PRIVATE_KEY")
if not pk:
    print("Missing SERVICE_JWT_PRIVATE_KEY env var (PEM)")
    raise SystemExit(2)

now = int(time.time())
payload = {
    "iss": args.agent_id,
    "sub": args.agent_id,
    "aud": os.environ.get("SERVICE_JWT_AUD", "aican-bridge"),
    "iat": now,
    "exp": now + args.exp_seconds,
    "jti": str(uuid.uuid4()),
}

token = jwt.encode(payload, pk, algorithm="RS256")
if isinstance(token, bytes):
    token = token.decode("utf-8")
print(token)
