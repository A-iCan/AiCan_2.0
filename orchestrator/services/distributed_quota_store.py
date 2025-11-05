import json
import base64
import time
import asyncio
from typing import Optional
from orchestrator.services.github_app_client import GitHubAppClient

class DistributedQuotaStore:
    """
    A distributed-safe, file-based quota store using the GitHub
    Contents API 'sha' for atomic compare-and-swap.
    This avoids race conditions between multiple orchestrator instances.
    """
    
    def __init__(self, client: GitHubAppClient, owner: str, repo: str):
        self.client = client
        self.owner = owner
        self.repo = repo

    async def _get_file_content(self, path: str) -> dict:
        """Gets a file's content and SHA."""
        session = self.client.get_session()
        url = f"https://api.github.com/repos/{self.owner}/{self.repo}/contents/{path}"
        
        response = session.get(url)
        if response.status_code == 404:
            return {"sha": None, "content": {}} # File doesn't exist
        response.raise_for_status()
        data = response.json()
        
        content = json.loads(base64.b64decode(data["content"]).decode("utf-8"))
        return {"sha": data["sha"], "content": content}

    async def check_and_increment(self, resource_name: str, daily_limit: int) -> bool:
        """
        Atomically checks and increments a daily quota.
        Retries on compare-and-swap conflicts.
        """
        today = time.strftime("%Y-%m-%d")
        path = f".github/agent_state/quotas/{resource_name}/{today}.json"
        
        for _ in range(5): # Retry up to 5 times on conflict
            try:
                file_data = await self._get_file_content(path)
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
                content_bytes = json.dumps(quota, indent=2).encode("utf-8")
                content_base64 = base64.b64encode(content_bytes).decode("utf-8")
                
                if await self.client.update_file(self.owner, self.repo, path, content_base64, sha):
                    print(f"Quota incremented for {resource_name}. Used: {quota['count']}")
                    return True # Success!
                
                # If we are here, it means we got a 409 conflict.
                # Loop will retry after a short sleep.
                await asyncio.sleep(0.5)
                
            except Exception as e:
                print(f"Error checking quota: {e}")
                return False # Fail safe
                
        print(f"FATAL: Quota store failed after 5 retries for {resource_name}.")
        return False # Failed after retries

