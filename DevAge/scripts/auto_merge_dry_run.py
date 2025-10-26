#!/usr/bin/env python3
"""
Auto-merge dry-run helper  
- Lists PRs and evaluates them based on AGENT_META presence
- Writes auto_merge_results.json for artifact upload
"""
import os, sys, requests, json, argparse, time

def get_headers(token):
    return {"Accept": "application/vnd.github+json", "Authorization": f"token {token}"}

def list_prs(repo, token, include_closed=False):
    prs = []
    url = f"https://api.github.com/repos/{repo}/pulls?state=open&per_page=100"
    while url:
        r = requests.get(url, headers=get_headers(token))
        r.raise_for_status()
        prs.extend(r.json())
        url = r.links.get("next", {}).get("url")
    
    if len(prs) == 0 and include_closed:
        print("No open PRs. Fetching recent closed PRs for SVC validation...")
        r = requests.get(f"https://api.github.com/repos/{repo}/pulls?state=closed&per_page=20&sort=updated&direction=desc", headers=get_headers(token))
        r.raise_for_status()
        prs = r.json()[:20]
    return prs

def evaluate_pr(pr):
    body = (pr.get("body") or "").lower()
    has_meta = "agent_meta" in body
    return {
        "pr_number": pr["number"],
        "title": pr.get("title", ""),
        "author": pr.get("user", {}).get("login"),
        "decision": "PASS" if has_meta else "REJECT",
        "reason": "AGENT_META present" if has_meta else "Missing AGENT_META"
    }

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"))
    p.add_argument("--out", default="auto_merge_results.json")
    p.add_argument("--include-closed", action="store_true", default=True)
    args = p.parse_args()
    
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not args.repo or not token:
        print("ERROR: GITHUB_REPOSITORY and GITHUB_TOKEN required", file=sys.stderr)
        sys.exit(2)
    
    print(f"Listing PRs for {args.repo}...")
    prs = list_prs(args.repo, token, include_closed=args.include_closed)
    print(f"Found {len(prs)} PR(s) to evaluate")
    
    results = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "evaluated_count": len(prs),
        "results": [evaluate_pr(pr) for pr in prs]
    }
    
    passed = sum(1 for r in results["results"] if r["decision"] == "PASS")
    results["summary"] = {"passed_count": passed, "evaluated_count": len(prs)}
    
    with open(args.out, "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"Wrote {args.out}: evaluated={len(prs)} passed={passed}")
    sys.exit(0)

if __name__ == "__main__":
    main()
