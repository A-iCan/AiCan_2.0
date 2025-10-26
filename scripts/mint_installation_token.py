#!/usr/bin/env python3
"""
Mint GitHub App Installation Token
Uses GitHub App credentials to generate an installation token for API access
"""
import json
import os
import sys
import time
from datetime import datetime, timedelta

import jwt
import requests


def generate_jwt(app_id: str, private_key: str) -> str:
    """Generate JWT for GitHub App authentication"""
    # JWT expires in 10 minutes (GitHub's max)
    now = int(time.time())
    payload = {
        "iat": now,
        "exp": now + (10 * 60),
        "iss": app_id,
    }

    # Sign with RS256
    token = jwt.encode(payload, private_key, algorithm="RS256")
    return token


def get_installation_id(app_jwt: str, owner: str, repo: str) -> int:
    """Get the installation ID for a repository"""
    url = f"https://api.github.com/repos/{owner}/{repo}/installation"
    headers = {
        "Authorization": f"Bearer {app_jwt}",
        "Accept": "application/vnd.github.v3+json",
    }

    response = requests.get(url, headers=headers)
    response.raise_for_status()
    return response.json()["id"]


def mint_installation_token(app_jwt: str, installation_id: int) -> Dict[str, str]:
    """Mint an installation token"""
    url = f"https://api.github.com/app/installations/{installation_id}/access_tokens"
    headers = {
        "Authorization": f"Bearer {app_jwt}",
        "Accept": "application/vnd.github.v3+json",
    }

    response = requests.post(url, headers=headers)
    response.raise_for_status()
    return response.json()


def main():
    # Get configuration from environment
    app_id = os.getenv("ORCHESTRATOR_APP_ID")
    private_key_path = os.getenv("ORCHESTRATOR_PRIVATE_KEY_PATH")
    private_key = os.getenv("ORCHESTRATOR_PRIVATE_KEY")
    repo = os.getenv("GITHUB_REPOSITORY", "")

    if not app_id:
        print("ERROR: ORCHESTRATOR_APP_ID not set", file=sys.stderr)
        sys.exit(1)

    # Get private key from path or env
    if private_key_path and os.path.exists(private_key_path):
        with open(private_key_path, "r") as f:
            private_key = f.read()
    elif not private_key:
        print(
            "ERROR: ORCHESTRATOR_PRIVATE_KEY or ORCHESTRATOR_PRIVATE_KEY_PATH not set",
            file=sys.stderr,
        )
        sys.exit(1)

    if not repo or "/" not in repo:
        print(
            "ERROR: GITHUB_REPOSITORY not set or invalid format (should be owner/repo)",
            file=sys.stderr,
        )
        sys.exit(1)

    owner, repo_name = repo.split("/", 1)

    try:
        # Generate JWT
        app_jwt = generate_jwt(app_id, private_key)

        # Get installation ID
        installation_id = get_installation_id(app_jwt, owner, repo_name)

        # Mint installation token
        token_data = mint_installation_token(app_jwt, installation_id)

        # Output token to stdout (for use in scripts/workflows)
        print(token_data["token"])

        # Log to stderr for debugging
        expires_at = token_data.get("expires_at", "unknown")
        print(f"Installation token minted successfully", file=sys.stderr)
        print(f"Installation ID: {installation_id}", file=sys.stderr)
        print(f"Expires at: {expires_at}", file=sys.stderr)

    except Exception as e:
        print(f"ERROR: Failed to mint installation token: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
