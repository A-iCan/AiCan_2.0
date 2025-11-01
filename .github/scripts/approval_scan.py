import os
import re
import subprocess

FORBIDDEN = [
    r"production[- ]ready",
    r"deployment successful",
    r"deployed successfully",
    r"successfully deployed",
    r"system complete",
    r"implementation complete",
    r"project complete",
    r"ready for use",
    r"fully (functional|operational)",
    r"88/88.*(complete|ready|deployed)",
    r"100% pass rate.*(ready|complete|deployed)",
]


def scan_text(text: str) -> list[str]:
    text = (text or "").lower()
    hits = []
    for p in FORBIDDEN:
        if re.search(p, text):
            hits.append(p)
    return hits


def get_commit_messages() -> str:
    out = subprocess.check_output(["git", "log", "--pretty=%B", "-n", "50"], text=True)
    return out


if __name__ == "__main__":
    pr_title = os.environ.get("PR_TITLE", "")
    pr_body = os.environ.get("PR_BODY", "")
    commits = get_commit_messages()

    hits = scan_text(pr_title) + scan_text(pr_body) + scan_text(commits)
    if hits:
        raise SystemExit(
            "Approval Chain Enforcement: Forbidden completion claims detected. "
            "See docs/APPROVAL_CHAIN_ENFORCEMENT.md and obtain Code Agent + "
            "Expert approvals before claims."
        )
