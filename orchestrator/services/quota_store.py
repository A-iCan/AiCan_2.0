import os
import json
import base64
import time
import requests
from orchestrator.services.github_client import GitHubAppClient
from typing import Optional

class DistributedQuotaStore:
    """
    A distributed-safe, file-based quota store using the GitHub
    Contents API 'sha' for atomic compare-and-swap.
    This avoids a race condition between multiple orchestrator instances.
    """
    
    def __init__(self, client: GitHubAppClient, owner: str, repo: str):
        self.client = client
        self.owner = owner
        self.repo = repo
        self.repo_path = f"repos/{owner}/{repo}"

    def _get_file(self, path: str) -> dict:
        """Gets a file's content and SHA."""
        token = self.client.get_token()
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"}
        url = f"https://api.github.com/{self.repo_path}/contents/{path}"
        
        response = requests.get(url, headers=headers)
        if response.status_code == 404:
            return {"sha": None, "content": {}} # File doesn't exist
        response.raise_for_status()
        data = response.json()
        
        content = json.loads(base64.b64decode(data["content"]).decode("utf-8"))
        return {"sha": data["sha"], "content": content}

    def _update_file(self, path: str, content: dict, sha: Optional[str]) -> bool:
        """Updates a file using the SHA for compare-and-swap."""
        token = self.client.get_token()
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github.v3+json"}
        url = f"https://api.github.com/{self.repo_path}/contents/{path}"
        
        content_bytes = json.dumps(content, indent=2).encode("utf-8")
        payload = {
            "message": f"AUTONOMOUS QUOTA UPDATE: {path}",
            "content": base64.b64encode(content_bytes).decode("utf-8"),
            "sha": sha # If SHA is None, this creates a new file. If it matches, it updates.
        }
        
        response = requests.put(url, headers=headers, json=payload)
        
        if response.status_code == 409: # 409 Conflict
            print("Quota Store: Compare-and-swap conflict. Will retry.")
            return False # Failed, needs retry
        
        response.raise_for_status()
        return True # Success

    def check_and_increment(self, resource_name: str, daily_limit: int) -> bool:
        """
        Atomically checks and increments a daily quota.
        Retries on compare-and-swap conflicts.
        """
        today = time.strftime("%Y-%m-%d")
        path = f".github/quotas/{resource_name}/{today}.json"
        
        for _ in range(5): # Retry up to 5 times on conflict
            try:
                file_data = self._get_file(path)
                sha = file_data["sha"]
                quota = file_data["content"]
                
                current_usage = quota.get("count", 0)
                
                if current_usage >= daily_limit:
                    print(f"Quota EXCEEDED for {resource_name}. Used: {current_usage}")
                    return False # Quota is full
                
                # Increment
                quota["count"] = current_usage + 1
                quota["last_updated"] = time.time()
                
                # Try to write back
                if self._update_file(path, quota, sha):
                    print(f"Quota incremented for {resource_name}. Used: {quota['count']}")
                    return True # Success!
                
                # If we are here, it means we got a 409 conflict.
                # Loop will retry after a short sleep.
                time.sleep(0.5)
                
            except Exception as e:
                print(f"Error checking quota: {e}")
                return False # Fail safe
                
        print(f"FATAL: Quota store failed after 5 retries for {resource_name}.")
        return False # Failed after retries

