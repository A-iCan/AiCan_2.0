#!/usr/bin/env python3
"""
Trusted Bridge service (Flask)

- Endpoint: POST /v1/outbox/submit
- Auth: X-Bridge-Signature: sha256=<hex> (HMAC-SHA256 using BRIDGE_HMAC_SECRET)
- Env vars required:
    ORCHESTRATOR_APP_ID         # numeric GitHub App ID
    ORCHESTRATOR_PRIVATE_KEY    # PEM contents of App private key
    BRIDGE_HMAC_SECRET          # secret used to compute/verify HMAC
    REDIS_URL (optional)        # for replay protection; if absent, in-memory cache used (dev only)
    GITHUB_API_URL (optional)     # defaults to https://api.github.com
    BRIDGE_OWNER_REPO (optional)  # defaults to teano-uTTu-9788/AiCan_2.0
"""
import os
import time
import json
import hmac
import hashlib
import logging
import requests
from flask import Flask, request, jsonify, abort
from jsonschema import validate, ValidationError
from typing import Optional

# Optional Redis for replay protection
try:
    import redis
except Exception:
    redis = None

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("bridge")

# Config
APP = Flask(__name__)
ORCHESTRATOR_APP_ID = os.environ.get("ORCHESTRATOR_APP_ID")
ORCHESTRATOR_PRIVATE_KEY = os.environ.get("ORCHESTRATOR_PRIVATE_KEY")
BRIDGE_HMAC_SECRET = os.environ.get("BRIDGE_HMAC_SECRET")
REDIS_URL = os.environ.get("REDIS_URL")
GITHUB_API_URL = os.environ.get("GITHUB_API_URL", "https://api.github.com")
BRIDGE_OWNER_REPO = os.environ.get("BRIDGE_OWNER_REPO", "teano-uTTu-9788/AiCan_2.0")

if not ORCHESTRATOR_APP_ID or not ORCHESTRATOR_PRIVATE_KEY or not BRIDGE_HMAC_SECRET:
    logger.error("Missing required environment variables (ORCHESTRATOR_APP_ID, ORCHESTRATOR_PRIVATE_KEY, BRIDGE_HMAC_SECRET)")
    # Service will start but will reject requests until envs are set.

# Load schema
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema", "message_schema.json")
with open(SCHEMA_PATH, "r") as f:
    MESSAGE_SCHEMA = json.load(f)

# Replay protection backend
use_redis = False
redis_client = None
if REDIS_URL and redis:
    try:
        redis_client = redis.from_url(REDIS_URL, decode_responses=True)
        use_redis = True
        logger.info("Using Redis for replay protection")
    except Exception as e:
        logger.warning("Could not connect to Redis: %s. Falling back to in-memory dedupe.", e)
else:
    logger.warning("No Redis configured or redis library missing. Using in-memory dedupe (dev only).")

in_memory_seen = set()
IN_MEMORY_MAX = 10000

# Helper: verify HMAC signature
def verify_hmac(raw_body: bytes, signature_header: Optional[str]) -> bool:
    if not signature_header:
        return False
    if not signature_header.startswith("sha256="):
        return False
    sig = signature_header.split("=", 1)[1]
    mac = hmac.new(BRIDGE_HMAC_SECRET.encode(), msg=raw_body, digestmod=hashlib.sha256)
    expected = mac.hexdigest()
    try:
        return hmac.compare_digest(sig, expected)
    except Exception:
        return False

# Helper: dedupe correlation_id
def seen_correlation_id(cid: str) -> bool:
    if use_redis and redis_client:
        key = f"bridge:seen:{cid}"
        if redis_client.get(key):
            return True
        # store with TTL (e.g., 24h)
        redis_client.set(key, "1", ex=24*3600)
        return False
    else:
        # in-memory
        if cid in in_memory_seen:
            return True
        in_memory_seen.add(cid)
        if len(in_memory_seen) > IN_MEMORY_MAX:
            # simple eviction: clear; in production, prefer LRU
            in_memory_seen.clear()
        return False

# Helper: create GitHub App JWT (RS256)
def create_app_jwt():
    import jwt  # PyJWT
    now = int(time.time())
    payload = {"iat": now - 60, "exp": now + (10 * 60), "iss": int(ORCHESTRATOR_APP_ID)}
    token = jwt.encode(payload, ORCHESTRATOR_PRIVATE_KEY, algorithm="RS256")
    return token

# Helper: get installation id and create installation access token
def create_installation_token():
    jwt_token = create_app_jwt()
    headers = {"Authorization": f"Bearer {jwt_token}", "Accept": "application/vnd.github+json"}
    owner, repo = BRIDGE_OWNER_REPO.split("/", 1)
    r = requests.get(f"{GITHUB_API_URL}/repos/{owner}/{repo}/installation", headers=headers)
    if r.status_code != 200:
        logger.error("Failed to get installation id: %s %s", r.status_code, r.text)
        raise RuntimeError("Failed to get installation id: " + r.text)
    installation_id = r.json()["id"]
    r2 = requests.post(f"{GITHUB_API_URL}/app/installations/{installation_id}/access_tokens", headers=headers)
    if r2.status_code != 201:
        logger.error("Failed to create installation token: %s %s", r2.status_code, r2.text)
        raise RuntimeError("Failed to create installation token: " + r2.text)
    return r2.json()["token"]

# Guard: disallow reserved paths (workflows, secrets, .github, etc.)
def path_is_allowed(path: str) -> bool:
    forbidden_prefixes = [".github/", ".github", "settings/", "secrets", ".github/workflows", ".github/actions"]
    # Normalize
    p = path.lstrip("/")
    for fp in forbidden_prefixes:
        if p.startswith(fp):
            return False
    return True

# Main handler
@APP.route("/v1/outbox/submit", methods=["POST"])
def submit():
    raw = request.get_data()
    sig = request.headers.get("X-Bridge-Signature")
    if not verify_hmac(raw, sig):
        logger.warning("Invalid or missing HMAC signature")
        return jsonify({"error": "invalid signature"}), 401

    try:
        payload = request.get_json(force=True)
    except Exception:
        logger.exception("Invalid JSON")
        return jsonify({"error": "invalid json"}), 400

    # Schema validate
    try:
        validate(instance=payload, schema=MESSAGE_SCHEMA)
    except ValidationError as e:
        logger.warning("Schema validation failed: %s", e.message)
        return jsonify({"error": "schema validation failed", "details": e.message}), 400

    correlation_id = payload.get("correlation_id")
    if not correlation_id:
        return jsonify({"error": "missing correlation_id"}), 400

    # Replay protection
    if seen_correlation_id(correlation_id):
        logger.info("Replay detected for correlation_id=%s", correlation_id)
        return jsonify({"error": "replay detected"}), 409

    # Only allow actions within allowed paths
    # The message should include target_path and content (we will only write under DevAge/coordination/)
    target_path = payload.get("target_path", "DevAge/coordination/orchestrator.outbox.txt")
    if not target_path.startswith("DevAge/coordination/"):
        logger.warning("Rejected write to disallowed path: %s", target_path)
        return jsonify({"error": "disallowed path"}), 403

    if not path_is_allowed(target_path):
        return jsonify({"error": "path not allowed"}), 403

    # Build proof file content (example)
    timestamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    file_content = payload.get("body", "")
    # Compose a proof file or commit the message line
    proof_path = target_path
    proof_content = f"Orchestrator Bridge submission\nTimestamp: {timestamp}\nCorrelation: {correlation_id}\nFrom: {payload.get('from')}\n\n{file_content}\n"

    try:
        install_token = create_installation_token()
    except Exception as e:
        logger.exception("Failed to create installation token")
        return jsonify({"error": "install token creation failed", "details": str(e)}), 500

    # Use the installation token to create branch, commit, and create PR
    owner, repo = BRIDGE_OWNER_REPO.split("/", 1)
    session = requests.Session()
    session.headers.update({
        "Authorization": f"token {install_token}",
        "Accept": "application/vnd.github+json"
    })

    try:
        # 1) Get default branch sha
        r = session.get(f"{GITHUB_API_URL}/repos/{owner}/{repo}")
        r.raise_for_status()
        default_branch = r.json().get("default_branch", "main")
        r2 = session.get(f"{GITHUB_API_URL}/repos/{owner}/{repo}/git/refs/heads/{default_branch}")
        r2.raise_for_status()
        base_sha = r2.json()["object"]["sha"]

        # 2) Create new branch
        branch_name = f"orchestrator/provision-{timestamp}"
        r3 = session.post(f"{GITHUB_API_URL}/repos/{owner}/{repo}/git/refs", json={
            "ref": f"refs/heads/{branch_name}",
            "sha": base_sha
        })
        if r3.status_code not in (201, 422):  # 422 if already exists
            logger.error("Failed to create branch: %s %s", r3.status_code, r3.text)
            return jsonify({"error": "failed to create branch", "details": r3.text}), 500

        # 3) Create blob and tree/commit
        # Create file blob
        create_blob = session.post(f"{GITHUB_API_URL}/repos/{owner}/{repo}/git/blobs", json={
            "content": proof_content,
            "encoding": "utf-8"
        })
        create_blob.raise_for_status()
        blob_sha = create_blob.json()["sha"]

        # Get tree of base commit
        base_commit = session.get(f"{GITHUB_API_URL}/repos/{owner}/{repo}/git/commits/{base_sha}")
        base_commit.raise_for_status()
        base_tree_sha = base_commit.json()["tree"]["sha"]

        # Create new tree with our file
        new_tree = session.post(f"{GITHUB_API_URL}/repos/{owner}/{repo}/git/trees", json={
            "base_tree": base_tree_sha,
            "tree": [{
                "path": proof_path,
                "mode": "100644",
                "type": "blob",
                "sha": blob_sha
            }]
        })
        new_tree.raise_for_status()
        new_tree_sha = new_tree.json()["sha"]

        # Create commit
        commit_msg = f"chore(orchestrator): bridge submission (Correlation: {correlation_id})"
        new_commit = session.post(f"{GITHUB_API_URL}/repos/{owner}/{repo}/git/commits", json={
            "message": commit_msg,
            "tree": new_tree_sha,
            "parents": [base_sha]
        })
        new_commit.raise_for_status()
        new_commit_sha = new_commit.json()["sha"]

        # Update ref to point to new commit on branch
        update_ref = session.patch(f"{GITHUB_API_URL}/repos/{owner}/{repo}/git/refs/heads/{branch_name}", json={
            "sha": new_commit_sha
        })
        update_ref.raise_for_status()

        # 4) Create PR (do not merge)
        pr_title = f"chore(orchestrator): provision proof (Correlation: {correlation_id})"
        pr_body = f"Automated provision PR created by Trusted Bridge.\n\nCorrelation: {correlation_id}\nFrom: {payload.get('from')}\nSOP: v14.0"
        pr = session.post(f"{GITHUB_API_URL}/repos/{owner}/{repo}/pulls", json={
            "title": pr_title,
            "body": pr_body,
            "head": branch_name,
            "base": default_branch
        })
        if pr.status_code not in (201, 200):
            # If PR creation failed, keep commit but report error
            logger.error("PR creation failed: %s %s", pr.status_code, pr.text)
            return jsonify({"error": "pr creation failed", "details": pr.text}), 500

        pr_json = pr.json()
        logger.info("Created PR %s", pr_json.get("html_url"))
        audit = {
            "correlation_id": correlation_id,
            "branch": branch_name,
            "pr": pr_json.get("html_url"),
            "timestamp": timestamp,
            "actor": "bridge"
        }
        # In production: write audit to persistent store (Cloud Logging / ELK / etc.)
        logger.info("AUDIT: %s", json.dumps(audit))

        return jsonify({"ok": True, "pr_url": pr_json.get("html_url"), "branch": branch_name}), 201

    except requests.HTTPError as e:
        logger.exception("GitHub API error")
        return jsonify({"error": "github api error", "details": str(e)}), 500
    except Exception as e:
        logger.exception("Unhandled error")
        return jsonify({"error": "internal error", "details": str(e)}), 500

if __name__ == "__main__":
    APP.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
