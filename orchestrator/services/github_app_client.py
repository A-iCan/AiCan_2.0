import os
import time
import jwt
import requests
from typing import Optional

# Load from environment
GITHUB_APP_ID = os.getenv("GITHUB_APP_ID")
GITHUB_APP_PRIVATE_KEY_PATH = os.getenv("GITHUB_APP_PRIVATE_KEY_PATH")

try:
    with open(GITHUB_APP_PRIVATE_KEY_PATH, 'r') as f:
        GITHUB_APP_PRIVATE_KEY = f.read()
except FileNotFoundError:
    print(f"FATAL: Private key file not found at {GITHUB_APP_PRIVATE_KEY_PATH}")
    exit(1)
except TypeError:
    print(f"FATAL: GITHUB_APP_PRIVATE_KEY_PATH environment variable is not set.")
    exit(1)


class GitHubAppClient:
    """
    Secure client for authenticating as a GitHub App.
    Handles JWT creation, Installation Token generation, and rate limiting.
    """
    
    def __init__(self, installation_id: int):
        self.installation_id = installation_id
        self._token_cache = {"token": None, "expires_at": 0}
        self.session = requests.Session()

    def _get_app_jwt(self) -> str:
        """Creates a short-lived JSON Web Token for the App."""
        payload = {
            "iat": int(time.time()) - 60, # Issued 60s in the past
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
        
        response = self.session.post(url, headers=headers)
        response.raise_for_status() # Fail hard if auth fails
        
        data = response.json()
        self._token_cache = {
            "token": data["token"],
            # Cache for 50 mins (token is valid for 60)
            "expires_at": time.time() + (50 * 60) 
        }
        return self._token_cache["token"]

    def get_token(self) -> str:
        """Returns a valid installation token, refreshing if needed."""
        if time.time() > self._token_cache["expires_at"]:
            return self._get_installation_token()
        return self._token_cache["token"]

    def get_session(self) -> requests.Session:
        """Returns a session pre-authenticated with the installation token."""
        token = self.get_token()
        self.session.headers.update({
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github.v3+json",
        })
        return self.session

    # --- API Methods ---

    async def dispatch_workflow(self, owner: str, repo: str, issue_number: int, commands: str, description: str, branch: str = "main"):
        """Dispatches a task to the ephemeral sandbox."""
        session = self.get_session()
        url = f"https://api.github.com/repos/{owner}/{repo}/actions/workflows/agent-executor.yml/dispatches"
        
        data = {
            "ref": branch, # TODO: Get the correct branch for the issue
            "inputs": {
                "task_description": description,
                "bash_commands": commands,
                "issue_number": str(issue_number)
            }
        }
        
        response = session.post(url, json=data)
        if response.status_code != 204:
            print(f"Error dispatching workflow: {response.status_code} {response.text}")
        response.raise_for_status()
        print(f"Dispatched task for issue {issue_number} to ephemeral sandbox.")
    
    async def get_file_sha(self, owner: str, repo: str, path: str) -> Optional[str]:
        """Gets the SHA of a file. Returns None if 404."""
        session = self.get_session()
        url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"
        
        response = session.get(url)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json().get("sha")

    async def update_file(self, owner: str, repo: str, path: str, content_base64: str, sha: Optional[str]) -> bool:
        """
        Creates or updates a file using compare-and-swap.
        Returns True on success, False on 409 conflict.
        """
        session = self.get_session()
        url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"
        
        payload = {
            "message": f"AUTONOMOUS AGENT UPDATE: {path}",
            "content": content_base64,
            "branch": "main" # TODO: Quotas should be on the default branch
        }
        if sha:
            payload["sha"] = sha # Provide SHA for compare-and-swap
            
        response = session.put(url, json=payload)
        
        if response.status_code == 409: # 409 Conflict
            print("Compare-and-swap conflict. Will retry.")
            return False # Failed, needs retry
        
        response.raise_for_status() # Raise for other errors
        return True # Success

