import base64
import json
import time
from datetime import datetime, timedelta, timezone
from orchestrator.services.github_client import GitHubClient

class GitHubQuotaStore:
    def __init__(self, gh: GitHubClient, owner: str, repo: str):
        self.gh = gh
        self.owner = owner
        self.repo = repo
        self.base = f"https://api.github.com/repos/{owner}/{repo}/contents/.github/agent_state/quotas"

    def _path(self, resource: str, day: str):
        return f"{self.base}/{resource}/{day}.json"

    def ensure(self, resource: str, limit: int) -> bool:
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        url = self._path(resource, day)
        # Read current
        r = self.gh.get(url)
        if r.status_code == 200:
            content = json.loads(base64.b64decode(r.json()["content"]).decode())
            sha = r.json()["sha"]
        else:
            content = {"used": 0, "limit": limit, "updated": datetime.now(timezone.utc).isoformat()}
            sha = None
        if content["used"] >= limit:
            return False
        content["used"] += 1
        content["updated"] = datetime.now(timezone.utc).isoformat()
        # Put back using compare‑and‑swap
        data = {
            "message": f"quota {resource} {day}",
            "content": base64.b64encode(json.dumps(content).encode()).decode(),
        }
        if sha:
            data["sha"] = sha
        put = self.gh.session.put(url, json=data)
        if put.status_code == 409:
            time.sleep(0.2)
            return self.ensure(resource, limit)
        put.raise_for_status()
        return True

    def cleanup_old(self, days_to_keep: int = 7):
        # (Implementation left as a scheduled maintenance job; keep 7 days)
        pass

