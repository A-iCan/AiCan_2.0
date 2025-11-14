import time
import random
import requests

class GitHubClient:
    def __init__(self, installation_token: str):
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"token {installation_token}",
            "Accept": "application/vnd.github+json"
        })

    def _respect_limits(self, r):
        rl = r.headers.get("X-RateLimit-Remaining")
        rst = r.headers.get("X-RateLimit-Reset")
        if rl is not None and int(rl) == 0 and rst:
            sleep_for = max(0, int(rst) - int(time.time())) + 1
            time.sleep(sleep_for)

    def get(self, url):
        for i in range(5):
            r = self.session.get(url)
            if r.status_code in (403, 429):
                jitter = random.uniform(0.1, 0.8)
                time.sleep((2 ** i) + jitter)
                continue
            self._respect_limits(r)
            r.raise_for_status()
            return r
        r.raise_for_status()

