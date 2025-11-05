import json
import os
import requests

GITHUB_API = "https://api.github.com"


def dispatch(owner: str, repo: str, token: str, workflow: str, bash_commands: str, report_path: str) -> str:
    url = f"{GITHUB_API}/repos/{owner}/{repo}/actions/workflows/{workflow}/dispatches"
    r = requests.post(url,
        headers={
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
        },
        json={
            "ref": os.environ.get("AGENT_EXECUTOR_REF", "main"),
            "inputs": {
                "bash_commands": bash_commands,
                "report_path": report_path,
            },
        })
    r.raise_for_status()
    return "ok"

