#!/usr/bin/env python3
"""Auto-merge dry-run: Evaluates PRs via GitHub API"""
import os, sys, requests, json, time

def get_headers(token):
    return {"Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}"}

def fetch_open_prs(repo, token):
    prs = []
    url = f"https://api.github.com/repos/{repo}/pulls?state=open&per_page=100"
    while url:
        r = requests.get(url, headers=get_headers(token))
        if r.status_code != 200:
            print(f"ERROR: GitHub API returned {r.status_code}", file=sys.stderr)
            return []
        prs.extend(r.json())
        url = r.links.get("next", {}).get("url")
    return prs

def evaluate_pr(pr):
    body = (pr.get("body") or "").lower()
    has_meta = "agent_meta" in body
    return {
        "pr_number": pr["number"],
        "title": pr.get("title", ""),
        "author": pr.get("user", {}).get("login"),
        "passed": has_meta,
        "reasons": ["AGENT_META present"] if has_meta else ["Missing AGENT_META"]
    }

def main():
    repo = os.environ.get("TARGET_REPO") or os.environ.get("GITHUB_REPOSITORY")
    token = os.environ.get("GITHUB_TOKEN")
    output_file = os.environ.get("OUTPUT_FILE", "/tmp/auto-merge-results.json")
    
    if not repo or not token:
        print("ERROR: TARGET_REPO/GITHUB_REPOSITORY and GITHUB_TOKEN required", file=sys.stderr)
        sys.exit(2)
    
    print(f"Fetching open PRs for {repo}...")
    prs = fetch_open_prs(repo, token)
    print(f"Found {len(prs)} open PR(s)")
    
    evaluations = [evaluate_pr(pr) for pr in prs]
    passed = sum(1 for e in evaluations if e["passed"])
    
    results = {
        "timestamp": os.environ.get("GITHUB_RUN_ID", "local"),
        "repository": repo,
        "policy_version": "v1.0",
        "summary": {
            "evaluated_count": len(evaluations),
            "passed_count": passed,
            "failed_count": len(evaluations) - passed,
            "svc_score": round(passed / len(evaluations), 3) if len(evaluations) > 0 else None
        },
        "evaluations": evaluations
    }
    
    # Write
    dirname = os.path.dirname(output_file)
    if dirname:
        os.makedirs(dirname, exist_ok=True)
    
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    
    print(json.dumps(results, indent=2))
    print(f"\n✅ Results written to: {output_file}", file=sys.stderr)
    return 0

if __name__ == "__main__":
    sys.exit(main())
