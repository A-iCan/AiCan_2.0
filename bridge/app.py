"""
Trusted Bridge Service for GitHub Orchestrator (GG) Directives

This Flask service accepts authenticated directives from the GitHub Orchestrator (GG)
and creates branches/PRs in the target repository using a GitHub App.

Security features:
- HMAC-SHA256 signature verification
- JSON Schema validation
- Replay protection (optional Redis)
- Restricted write paths (only DevAge/coordination/)
- No merge capabilities

Correlation: bridge-provision-20251026T0528Z
SOP: v14.0
"""

import hashlib
import hmac
import json
import os
import time
from pathlib import Path
from typing import Dict, Any, Optional

from flask import Flask, request, jsonify
import jsonschema
import jwt
import requests

# Optional Redis for replay protection
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

app = Flask(__name__)

# Configuration from environment variables
ORCHESTRATOR_APP_ID = os.getenv("ORCHESTRATOR_APP_ID")  # Required - no default for security
ORCHESTRATOR_PRIVATE_KEY = os.getenv("ORCHESTRATOR_PRIVATE_KEY", "")
BRIDGE_HMAC_SECRET = os.getenv("BRIDGE_HMAC_SECRET", "")
BRIDGE_OWNER_REPO = os.getenv("BRIDGE_OWNER_REPO", "A-iCan/AiCan_2.0")  # Updated to org account
REDIS_URL = os.getenv("REDIS_URL", "")
ALLOWED_WRITE_PREFIX = "DevAge/coordination/"
FORBIDDEN_PATHS = [".github/", "workflows/", "secrets/"]

# Redis client for replay protection (optional)
redis_client = None
if REDIS_AVAILABLE and REDIS_URL:
    try:
        redis_client = redis.from_url(REDIS_URL, decode_responses=True)
        redis_client.ping()
        app.logger.info("Redis connected for replay protection")
    except Exception as e:
        app.logger.warning(f"Redis connection failed: {e}")
        redis_client = None

# Load JSON Schema for message validation
SCHEMA_PATH = Path(__file__).parent / "schema" / "message_schema.json"
try:
    with open(SCHEMA_PATH, "r") as f:
        MESSAGE_SCHEMA = json.load(f)
except Exception as e:
    app.logger.error(f"Failed to load message schema: {e}")
    MESSAGE_SCHEMA = {}


def verify_hmac_signature(payload: bytes, signature: str) -> bool:
    """Verify HMAC-SHA256 signature from X-Bridge-Signature header."""
    if not BRIDGE_HMAC_SECRET:
        app.logger.error("BRIDGE_HMAC_SECRET not configured")
        return False
    
    expected_signature = hmac.new(
        BRIDGE_HMAC_SECRET.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(f"sha256={expected_signature}", signature)


def check_replay(nonce: str, timestamp: int) -> bool:
    """
    Check for replay attacks using nonce and timestamp.
    Returns True if request is valid (not replayed), False otherwise.
    """
    # Check timestamp (reject if older than 5 minutes)
    current_time = int(time.time())
    if abs(current_time - timestamp) > 300:
        app.logger.warning(f"Timestamp out of range: {timestamp} vs {current_time}")
        return False
    
    # Check nonce in Redis if available
    if redis_client:
        nonce_key = f"bridge:nonce:{nonce}"
        if redis_client.exists(nonce_key):
            app.logger.warning(f"Nonce already used: {nonce}")
            return False
        # Store nonce with 10-minute expiry
        redis_client.setex(nonce_key, 600, "1")
    
    return True


def validate_write_paths(files: list) -> tuple[bool, Optional[str]]:
    """
    Validate that all file paths are within allowed write prefix
    and not in forbidden directories.
    Returns (is_valid, error_message)
    """
    for file_info in files:
        path = file_info.get("path", "")
        
        # Check if path starts with allowed prefix
        if not path.startswith(ALLOWED_WRITE_PREFIX):
            return False, f"Path '{path}' not in allowed prefix '{ALLOWED_WRITE_PREFIX}'"
        
        # Check if path is in forbidden directories
        for forbidden in FORBIDDEN_PATHS:
            if forbidden in path:
                return False, f"Path '{path}' contains forbidden directory '{forbidden}'"
    
    return True, None


def get_github_app_token() -> Optional[str]:
    """
    Generate a JWT for GitHub App authentication and get an installation token.
    Returns installation access token or None on error.
    """
    if not ORCHESTRATOR_PRIVATE_KEY or not ORCHESTRATOR_APP_ID:
        app.logger.error("GitHub App credentials not configured")
        return None
    
    # Generate JWT for GitHub App
    now = int(time.time())
    payload = {
        "iat": now,
        "exp": now + 600,  # 10 minutes
        "iss": ORCHESTRATOR_APP_ID
    }
    
    try:
        jwt_token = jwt.encode(payload, ORCHESTRATOR_PRIVATE_KEY, algorithm="RS256")
    except Exception as e:
        app.logger.error(f"Failed to generate JWT: {e}")
        return None
    
    # Get installation ID for the repository
    owner, repo = BRIDGE_OWNER_REPO.split("/")
    headers = {
        "Authorization": f"Bearer {jwt_token}",
        "Accept": "application/vnd.github.v3+json"
    }
    
    try:
        # Get installation ID
        response = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/installation",
            headers=headers
        )
        response.raise_for_status()
        installation_id = response.json()["id"]
        
        # Get installation access token
        response = requests.post(
            f"https://api.github.com/app/installations/{installation_id}/access_tokens",
            headers=headers
        )
        response.raise_for_status()
        return response.json()["token"]
    except Exception as e:
        app.logger.error(f"Failed to get GitHub App token: {e}")
        return None


def create_branch_and_pr(
    branch_name: str,
    files: list,
    pr_title: str,
    pr_body: str,
    base_branch: str = "main"
) -> Dict[str, Any]:
    """
    Create a new branch with the specified files and open a PR.
    Returns {"success": bool, "pr_url": str, "error": str}
    """
    token = get_github_app_token()
    if not token:
        return {"success": False, "error": "Failed to get GitHub App token"}
    
    owner, repo = BRIDGE_OWNER_REPO.split("/")
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json"
    }
    
    try:
        # Get base branch SHA
        response = requests.get(
            f"https://api.github.com/repos/{owner}/{repo}/git/refs/heads/{base_branch}",
            headers=headers
        )
        response.raise_for_status()
        base_sha = response.json()["object"]["sha"]
        
        # Create new branch
        response = requests.post(
            f"https://api.github.com/repos/{owner}/{repo}/git/refs",
            headers=headers,
            json={
                "ref": f"refs/heads/{branch_name}",
                "sha": base_sha
            }
        )
        response.raise_for_status()
        
        # Create/update files via commits
        for file_info in files:
            path = file_info["path"]
            content = file_info["content"]
            
            # Get current file SHA if it exists
            file_sha = None
            try:
                response = requests.get(
                    f"https://api.github.com/repos/{owner}/{repo}/contents/{path}",
                    headers={**headers, "ref": branch_name}
                )
                if response.status_code == 200:
                    file_sha = response.json()["sha"]
            except:
                pass
            
            # Update or create file
            import base64
            response = requests.put(
                f"https://api.github.com/repos/{owner}/{repo}/contents/{path}",
                headers=headers,
                json={
                    "message": f"Add/update {path}",
                    "content": base64.b64encode(content.encode()).decode(),
                    "branch": branch_name,
                    "sha": file_sha
                }
            )
            response.raise_for_status()
        
        # Create pull request
        response = requests.post(
            f"https://api.github.com/repos/{owner}/{repo}/pulls",
            headers=headers,
            json={
                "title": pr_title,
                "body": pr_body,
                "head": branch_name,
                "base": base_branch
            }
        )
        response.raise_for_status()
        pr_url = response.json()["html_url"]
        
        return {"success": True, "pr_url": pr_url}
    
    except Exception as e:
        app.logger.error(f"Failed to create branch/PR: {e}")
        return {"success": False, "error": str(e)}


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    status = {
        "status": "healthy",
        "redis": redis_client is not None,
        "schema_loaded": bool(MESSAGE_SCHEMA),
        "github_app_configured": bool(ORCHESTRATOR_APP_ID and ORCHESTRATOR_PRIVATE_KEY),
        "hmac_configured": bool(BRIDGE_HMAC_SECRET)
    }
    return jsonify(status), 200


@app.route("/v1/outbox/submit", methods=["POST"])
def submit_directive():
    """
    Accept and process GG directives.
    
    Expected headers:
    - X-Bridge-Signature: HMAC-SHA256 signature of request body
    
    Expected JSON body:
    {
        "nonce": "unique-request-id",
        "timestamp": 1234567890,
        "directive": {
            "action": "create_pr",
            "branch_name": "orchestrator/feature-xyz",
            "files": [
                {"path": "DevAge/coordination/task.json", "content": "..."}
            ],
            "pr_title": "Title",
            "pr_body": "Description",
            "base_branch": "main"
        }
    }
    """
    # Verify HMAC signature
    signature = request.headers.get("X-Bridge-Signature", "")
    if not verify_hmac_signature(request.data, signature):
        app.logger.warning("Invalid HMAC signature")
        return jsonify({"error": "Invalid signature"}), 401
    
    # Parse JSON payload
    try:
        payload = request.get_json()
    except Exception as e:
        return jsonify({"error": f"Invalid JSON: {e}"}), 400
    
    # Validate against schema
    if MESSAGE_SCHEMA:
        try:
            jsonschema.validate(payload, MESSAGE_SCHEMA)
        except jsonschema.ValidationError as e:
            app.logger.warning(f"Schema validation failed: {e}")
            return jsonify({"error": f"Schema validation failed: {e.message}"}), 400
    
    # Check replay protection
    nonce = payload.get("nonce")
    timestamp = payload.get("timestamp")
    if not check_replay(nonce, timestamp):
        return jsonify({"error": "Replay detected or invalid timestamp"}), 403
    
    # Extract and validate directive
    directive = payload.get("directive", {})
    action = directive.get("action")
    
    if action != "create_pr":
        return jsonify({"error": f"Unsupported action: {action}"}), 400
    
    files = directive.get("files", [])
    is_valid, error = validate_write_paths(files)
    if not is_valid:
        app.logger.warning(f"Path validation failed: {error}")
        return jsonify({"error": error}), 403
    
    # Create branch and PR
    result = create_branch_and_pr(
        branch_name=directive.get("branch_name"),
        files=files,
        pr_title=directive.get("pr_title"),
        pr_body=directive.get("pr_body"),
        base_branch=directive.get("base_branch", "main")
    )
    
    if result["success"]:
        app.logger.info(f"Created PR: {result['pr_url']}")
        return jsonify({
            "status": "success",
            "pr_url": result["pr_url"],
            "audit": {
                "nonce": nonce,
                "timestamp": timestamp,
                "action": action
            }
        }), 201
    else:
        return jsonify({
            "status": "error",
            "error": result["error"]
        }), 500


if __name__ == "__main__":
    # Development server (use gunicorn/uwsgi in production)
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")), debug=False)
