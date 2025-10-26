#!/usr/bin/env python3
# scripts/agent_direct_post.py
"""
Server-side agent → Bridge direct posting (JWT lane)
Use this in SERVER-SIDE agents only (not browser). 
It calls your bridge with RS256 JWT; bridge enforces allowlist & expiry.

ENV:
  BRIDGE_URL: e.g. https://bridge.example.com/agent (or http://localhost:3000/agent)
  AGENT_ID: Agent identifier (must be in AGENT_ALLOWLIST)
  SERVICE_JWT_PRIVATE_KEY_PATH: Path to service JWT private key
"""
import os, time, json, sys
import jwt
import requests

BRIDGE_URL = os.environ.get("BRIDGE_URL", "http://localhost:3000/agent")
AGENT_ID = os.environ.get("AGENT_ID", "AutonomousCodeImprover")
PRIVATE_KEY_PATH = os.environ.get("SERVICE_JWT_PRIVATE_KEY_PATH", "/Users/nguythe/DevAge/.secrets/service_jwt_private.pem")

def mint_jwt(agent_id: str) -> str:
    """Mint JWT for server-side agent authentication."""
    try:
        with open(PRIVATE_KEY_PATH, 'r') as f:
            private_key = f.read()
    except FileNotFoundError:
        print(f"❌ Private key not found: {PRIVATE_KEY_PATH}")
        sys.exit(1)
    
    now = int(time.time())
    payload = {
        "iss": "AiCan-Service",
        "sub": agent_id,
        "aud": "AiCan-Bridge",
        "agent_id": agent_id,  # For allowlist check
        "iat": now - 10,
        "exp": now + 300  # 5 minutes
    }
    return jwt.encode(payload, private_key, algorithm="RS256")

def post_directive(directive: dict) -> dict:
    """Post directive to bridge via JWT lane."""
    token = mint_jwt(AGENT_ID)
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    print(f"📤 Posting directive to {BRIDGE_URL}...")
    print(f"   Agent: {AGENT_ID}")
    print(f"   Action: {directive.get('action')}")
    
    try:
        r = requests.post(BRIDGE_URL, headers=headers, json=directive, timeout=15)
        r.raise_for_status()
        result = r.json()
        print(f"✅ Success: {result}")
        return result
    except requests.exceptions.HTTPError as e:
        print(f"❌ HTTP Error: {e}")
        print(f"   Response: {e.response.text}")
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise

if __name__ == "__main__":
    # Example: Create a PR via JWT lane
    directive = {
        "action": "create_pr",
        "repo": "teano-uTTu-9788/AiCan_2.0",
        "branch": f"feat/jwt-lane-test-{int(time.time())}",
        "files": {
            "docs/CHANGELOG.md": f"# Changelog\n\n## {time.strftime('%Y-%m-%d')}\n\n- chore: autonomous update via JWT lane\n- Posted by: {AGENT_ID}\n"
        },
        "title": f"[{AGENT_ID}] Test: JWT Lane Direct Communication",
        "body": f"This PR was created via JWT lane (no user relay).\n\n**Agent**: {AGENT_ID}\n**Timestamp**: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n**Lane**: JWT (server-side)",
        "installation_id": int(os.environ.get("INSTALLATION_ID", "0"))
    }
    
    print("🧪 Testing JWT lane with sample directive...")
    print(json.dumps(directive, indent=2))
    print("")
    
    result = post_directive(directive)
    print("")
    print(f"🎉 Result: {json.dumps(result, indent=2)}")

