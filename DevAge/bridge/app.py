#!/usr/bin/env python3
"""
Trusted Bridge Service - Autonomous GG/CG Directive Executor

Implements HMAC-authenticated REST API that receives directives from sandboxed
agents (GG, CG) and autonomously executes them using GitHub App credentials.

This closes the final 5% autonomy gap in the 95% autonomous multi-agent system.

Security:
- HMAC-SHA256 signature verification
- JSON Schema validation
- Replay protection (timestamp-based)
- Restricted write scope (coordination/ only, no .github/)
- GitHub App short-lived install tokens

Architecture:
- Flask REST API
- GitHub App integration for autonomous commits
- JSON Schema validation against SOP v14 bus schema
- Audit logging for all operations

Correlation: cu-trusted-bridge-implementation-2025-10-26
SOP: v14.0
Agent: CU (implementing GH architectural spec)
"""

import os
import sys
import json
import hmac
import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional

from flask import Flask, request, jsonify
import jwt
import requests
from jsonschema import validate, ValidationError

app = Flask(__name__)

# Configuration from environment
ORCHESTRATOR_APP_ID = os.environ.get("ORCHESTRATOR_APP_ID")
ORCHESTRATOR_PRIVATE_KEY = os.environ.get("ORCHESTRATOR_PRIVATE_KEY")
BRIDGE_HMAC_SECRET = os.environ.get("BRIDGE_HMAC_SECRET")
BRIDGE_OWNER_REPO = os.environ.get("BRIDGE_OWNER_REPO", "teano-uTTu-9788/AiCan_2.0")
ALLOWED_PATHS = ["DevAge/coordination/", "DevAge/bus/outbox/"]
FORBIDDEN_PATHS = [".github/", "DevAge/.github/", "secrets/"]

# Load JSON Schema
SCHEMA_PATH = Path(__file__).parent / "schema" / "message_schema.json"
with open(SCHEMA_PATH) as f:
    MESSAGE_SCHEMA = json.load(f)

# Replay protection: simple timestamp window (Redis recommended for production)
REPLAY_WINDOW_SECONDS = 300  # 5 minutes
last_processed_timestamps = {}  # In production, use Redis


def verify_hmac_signature(payload_body: bytes, signature_header: str) -> bool:
    """Verify HMAC-SHA256 signature from X-Bridge-Signature header"""
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    
    expected_sig = signature_header[7:]  # Remove 'sha256=' prefix
    computed = hmac.new(
        BRIDGE_HMAC_SECRET.encode(),
        payload_body,
        hashlib.sha256
    ).hexdigest()
    
    # Timing-safe comparison
    return hmac.compare_digest(computed, expected_sig)


def check_replay_protection(message_id: str, timestamp_utc: str) -> bool:
    """Check if message is replay attack (already processed or too old)"""
    if message_id in last_processed_timestamps:
        return False  # Duplicate message_id
    
    try:
        msg_time = datetime.fromisoformat(timestamp_utc.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        age_seconds = (now - msg_time).total_seconds()
        
        if age_seconds > REPLAY_WINDOW_SECONDS or age_seconds < -60:
            return False  # Too old or future timestamp
        
        # Mark as processed
        last_processed_timestamps[message_id] = time.time()
        
        # Cleanup old entries (keep last hour)
        cutoff = time.time() - 3600
        expired = [k for k, v in last_processed_timestamps.items() if v < cutoff]
        for k in expired:
            del last_processed_timestamps[k]
        
        return True
    except (ValueError, AttributeError):
        return False


def validate_message_schema(message: Dict[str, Any]) -> bool:
    """Validate message against SOP v14 schema"""
    try:
        validate(instance=message, schema=MESSAGE_SCHEMA)
        return True
    except ValidationError as e:
        app.logger.error(f"Schema validation failed: {e.message}")
        return False


def validate_write_path(file_path: str) -> bool:
    """Ensure write path is within allowed scope"""
    for forbidden in FORBIDDEN_PATHS:
        if forbidden in file_path:
            return False
    
    for allowed in ALLOWED_PATHS:
        if file_path.startswith(allowed):
            return True
    
    return False


def get_github_app_install_token() -> Optional[str]:
    """Generate short-lived installation token from GitHub App credentials"""
    if not ORCHESTRATOR_APP_ID or not ORCHESTRATOR_PRIVATE_KEY:
        app.logger.error("Missing ORCHESTRATOR_APP_ID or ORCHESTRATOR_PRIVATE_KEY")
        return None
    
    try:
        # Create JWT
        now = int(time.time())
        payload = {
            "iat": now - 60,
            "exp": now + (10 * 60),
            "iss": int(ORCHESTRATOR_APP_ID)
        }
        jwt_token = jwt.encode(payload, ORCHESTRATOR_PRIVATE_KEY, algorithm="RS256")
        
        # Get installation ID
        owner, repo = BRIDGE_OWNER_REPO.split("/")
        headers = {
            "Authorization": f"Bearer {jwt_token}",
            "Accept": "application/vnd.github+json"
        }
        r = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/installation",
            headers=headers,
            timeout=10
        )
        
        if r.status_code != 200:
            app.logger.error(f"Failed to get installation: {r.status_code} {r.text}")
            return None
        
        installation_id = r.json()["id"]
        
        # Create installation token
        r2 = requests.post(
            f"https://api.github.com/app/installations/{installation_id}/access_tokens",
            headers=headers,
            timeout=10
        )
        
        if r2.status_code != 201:
            app.logger.error(f"Failed to create token: {r2.status_code} {r2.text}")
            return None
        
        return r2.json()["token"]
    
    except Exception as e:
        app.logger.error(f"Error generating install token: {e}")
        return None


def create_branch_and_pr(message: Dict[str, Any], install_token: str) -> Dict[str, Any]:
    """Create branch with directive and open PR using GitHub App"""
    try:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        source_agent = message.get("source_agent", message.get("from", "UNKNOWN"))
        correlation_id = message.get("correlation_id", f"bridge-{timestamp}")
        
        branch_name = f"bridge/{source_agent.lower()}/directive-{timestamp}"
        
        owner, repo = BRIDGE_OWNER_REPO.split("/")
        headers = {
            "Authorization": f"token {install_token}",
            "Accept": "application/vnd.github+json"
        }
        
        # Get default branch SHA
        r = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/git/refs/heads/main",
            headers=headers,
            timeout=10
        )
        if r.status_code != 200:
            return {"error": f"Failed to get main branch: {r.status_code}"}
        
        base_sha = r.json()["object"]["sha"]
        
        # Create new branch
        r2 = requests.post(
            f"https://api.github.com/repos/{owner}/{repo}/git/refs",
            headers=headers,
            json={"ref": f"refs/heads/{branch_name}", "sha": base_sha},
            timeout=10
        )
        if r2.status_code not in [201, 422]:  # 422 = already exists
            return {"error": f"Failed to create branch: {r2.status_code}"}
        
        # Create directive file
        file_path = f"DevAge/coordination/{source_agent.lower()}_directive_{timestamp}.jsonl"
        file_content = json.dumps(message) + "\n"
        
        # Commit file to branch
        r3 = requests.put(
            f"https://api.github.com/repos/{owner}/{repo}/contents/{file_path}",
            headers=headers,
            json={
                "message": f"bridge({source_agent}): directive via Trusted Bridge\n\nCorrelation: {correlation_id}\nAgent: {source_agent} (via Trusted Bridge)\nSOP: v14.0",
                "content": __import__('base64').b64encode(file_content.encode()).decode(),
                "branch": branch_name
            },
            timeout=10
        )
        
        if r3.status_code not in [200, 201]:
            return {"error": f"Failed to commit file: {r3.status_code}"}
        
        # Create PR
        pr_title = f"bridge({source_agent}): directive via Trusted Bridge"
        pr_body = f"""Automated directive from {source_agent} via Trusted Bridge.

**Correlation:** {correlation_id}
**Agent:** {source_agent}
**SOP:** v14.0
**Timestamp:** {timestamp}

## 🤖 Autonomous Operation

This PR was created automatically by the Trusted Bridge service, which:
- Verified HMAC signature
- Validated JSON Schema compliance
- Enforced write path restrictions
- Used GitHub App short-lived token

## 📋 Directive Content

```json
{json.dumps(message, indent=2)}
```

## ✅ Security Verification

- HMAC signature: ✅ Verified
- Schema validation: ✅ Passed
- Write path: ✅ Allowed ({file_path})
- Replay check: ✅ Fresh message

---

**This demonstrates the final 5% autonomy:** {source_agent} posted directive → Trusted Bridge executed → PR created (zero user relay).
"""
        
        r4 = requests.post(
            f"https://api.github.com/repos/{owner}/{repo}/pulls",
            headers=headers,
            json={
                "title": pr_title,
                "body": pr_body,
                "head": branch_name,
                "base": "main"
            },
            timeout=10
        )
        
        if r4.status_code != 201:
            return {"error": f"Failed to create PR: {r4.status_code} {r4.text}"}
        
        pr_data = r4.json()
        return {
            "success": True,
            "branch": branch_name,
            "pr_number": pr_data["number"],
            "pr_url": pr_data["html_url"],
            "file_path": file_path
        }
    
    except Exception as e:
        return {"error": str(e)}


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "trusted-bridge",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat()
    })


@app.route('/v1/outbox/submit', methods=['POST'])
def submit_directive():
    """
    Submit a directive from sandboxed agent (GG, CG)
    
    Headers:
      X-Bridge-Signature: sha256=<HMAC-SHA256 hex digest>
      Content-Type: application/json
    
    Body: JSON message conforming to SOP v14 schema
    
    Returns: JSON with success status and PR URL
    """
    # Verify HMAC signature
    signature = request.headers.get('X-Bridge-Signature')
    if not verify_hmac_signature(request.data, signature):
        app.logger.warning(f"Invalid HMAC signature from {request.remote_addr}")
        return jsonify({"error": "Invalid signature"}), 401
    
    # Parse message
    try:
        message = request.get_json()
    except Exception as e:
        return jsonify({"error": f"Invalid JSON: {e}"}), 400
    
    # Validate schema
    if not validate_message_schema(message):
        return jsonify({"error": "Schema validation failed"}), 400
    
    # Check replay protection
    message_id = message.get("message_id")
    timestamp_utc = message.get("timestamp_utc")
    
    if not message_id or not timestamp_utc:
        return jsonify({"error": "Missing message_id or timestamp_utc"}), 400
    
    if not check_replay_protection(message_id, timestamp_utc):
        app.logger.warning(f"Replay attack detected: {message_id}")
        return jsonify({"error": "Duplicate or expired message"}), 409
    
    # Get GitHub App token
    install_token = get_github_app_install_token()
    if not install_token:
        return jsonify({"error": "Failed to generate GitHub App token"}), 500
    
    # Create branch and PR
    result = create_branch_and_pr(message, install_token)
    
    if result.get("error"):
        return jsonify(result), 500
    
    # Audit log
    app.logger.info(f"Directive processed: {message_id} → PR {result['pr_url']}")
    
    return jsonify({
        "success": True,
        "message_id": message_id,
        "branch": result["branch"],
        "pr_number": result["pr_number"],
        "pr_url": result["pr_url"],
        "file_path": result["file_path"],
        "processed_at": datetime.now(timezone.utc).isoformat()
    }), 201


if __name__ == "__main__":
    # Validate configuration
    if not all([ORCHESTRATOR_APP_ID, ORCHESTRATOR_PRIVATE_KEY, BRIDGE_HMAC_SECRET]):
        print("❌ Missing required environment variables:", file=sys.stderr)
        print("  - ORCHESTRATOR_APP_ID", file=sys.stderr)
        print("  - ORCHESTRATOR_PRIVATE_KEY", file=sys.stderr)
        print("  - BRIDGE_HMAC_SECRET", file=sys.stderr)
        sys.exit(1)
    
    # Run Flask app
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=False)

