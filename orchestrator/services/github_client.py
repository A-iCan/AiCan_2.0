import os
import time
import jwt
import requests
from typing import Optional

# --- CONFIGURATION ---
# Load from environment variables
GITHUB_APP_ID = os.getenv("GITHUB_APP_ID")
# CRITICAL: Load the private key from a file path, not an environment variable
GITHUB_APP_PRIVATE_KEY_PATH = os.getenv("GITHUB_APP_PRIVATE_KEY_PATH")

if not GITHUB_APP_ID or not GITHUB_APP_PRIVATE_KEY_PATH:
    print("FATAL: GITHUB_APP_ID or GITHUB_APP_PRIVATE_KEY_PATH is not set.")
    exit(1)

try:
    with open(GITHUB_APP_PRIVATE_KEY_PATH, 'r') as f:
        GITHUB_APP_PRIVATE_KEY = f.read()
except FileNotFoundError:
    print(f"FATAL: Private key file not found at {GITHUB_APP_PRIVATE_KEY_PATH}")
    exit(1)

class GitHubAppClient:
    """
    A secure client for authenticating as a GitHub App.
    It handles JSON Web Token creation and Installation Token generation.
    """
    
    def __init__(self, installation_id: int):
        self.installation_id = installation_id
        self._token_cache = {"token": None, "expires_at": 0}

    def _get_app_jwt(self) -> str:
        """Creates a short-lived JSON Web Token for the App."""
        payload = {
            "iat": int(time.time()),
            "exp": int(time.time()) + (10 * 60), # 10 minute expiry
            "iss": GITHUB_APP_ID
        }
        return jwt.encode(payload, GITHUB_APP_PRIVATE_KEY, algorithm="RS256")

    def _get_installation_token(self) -> str:
        """Gets a new installation token."""
        app_jwt = self._get_app_jwt()
        headers = {
            "Authorization": f"Bearer {app_jwt}",
            "Accept": "application/vnd.github.v3+json",
        }
        url = f"https://api.github.com/app/installations/{self.installation_id}/access_tokens"
        
        response = requests.post(url, headers=headers)
        response.raise_for_status() # Fail hard if auth fails
        
        data = response.json()
        self._token_cache = {
            "token": data["token"],
            "expires_at": time.time() + (50 * 60) # Cache for 50 mins
        }
        return self._token_cache["token"]

    def get_token(self) -> str:
        """Returns a valid installation token, refreshing if needed."""
        if time.time() > self._token_cache["expires_at"]:
            return self._get_installation_token()
        return self._token_cache["token"]

    def dispatch_workflow(self, owner: str, repo: str, issue_number: int, commands: str, description: str):
        """Dispatches a task to the ephemeral sandbox."""
        token = self.get_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github.v3+json",
        }
        url = f"https://api.github.com/repos/{owner}/{repo}/actions/workflows/agent-executor.yml/dispatches"
        
        # TODO: Get the correct ref (branch) for the issue
        branch = "main" # This needs to be smarter
        
        data = {
            "ref": branch,
            "inputs": {
                "task_description": description,
                "commands_to_run": commands,
                "issue_number": str(issue_number)
            }
        }
        
        response = requests.post(url, headers=headers, json=data)
        if response.status_code != 204:
            print(f"Error dispatching workflow: {response.status_code} {response.text}")
        response.raise_for_status()
        print(f"Dispatched task for issue {issue_number} to ephemeral sandbox.")

