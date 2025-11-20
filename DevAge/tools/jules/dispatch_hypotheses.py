#!/usr/bin/env python3
"""
Jules Ultra Dispatcher - Queue 60 hypotheses as GitHub Issues for Jules Bot
This script creates GitHub issues that Jules Bot can read and execute
"""
import yaml
import subprocess
from pathlib import Path

REPO = "teano-uTTu-9788/AiCan_2.0"
BACKLOG_PATH = ".github/jules_task_backlog.yml"

def load_hypotheses():
    """Load P5 hypotheses from backlog"""
    with open(BACKLOG_PATH, 'r') as f:
        data = yaml.safe_load(f)
    return data.get('p5_jules_hypotheses', [])

def create_issue(hypothesis):
    """Create a GitHub issue for a hypothesis"""
    body = f"""## Hypothesis: {hypothesis['name']}

**Category:** {hypothesis['category']}

**Goal:** {hypothesis['goal']}

**Change:** {hypothesis['change']}

**Metric/Check:** {hypothesis['metric']}

---

**Jules Task:** Implement this hypothesis with tests and validation.

**Acceptance Criteria:**
- [ ] Implementation complete
- [ ] Tests added and passing
- [ ] Metric validated
- [ ] Code review passed

**Labels:** `jules:auto`, `hypothesis`, `{hypothesis['category'].lower().replace(' ', '-')}`
"""
    
    title = f"{hypothesis['id']}: {hypothesis['name']}"
    
    try:
        result = subprocess.run(
            ['gh', 'issue', 'create', '-R', REPO,
             '--title', title,
             '--body', body,
             '--label', 'jules:auto,hypothesis'],
            capture_output=True,
            text=True,
            timeout=15
        )
        if result.returncode == 0:
            issue_url = result.stdout.strip()
            print(f"✅ Created {hypothesis['id']}: {issue_url}")
            return issue_url
        else:
            print(f"⚠️  Failed to create {hypothesis['id']}: {result.stderr[:200]}")
            return None
    except Exception as e:
        print(f"⚠️  Exception creating {hypothesis['id']}: {e}")
        return None

def main():
    print("Jules Ultra Dispatcher - Creating 60 Hypothesis Issues")
    print("=" * 60)
    
    hypotheses = load_hypotheses()
    print(f"Loaded {len(hypotheses)} hypotheses from backlog\n")
    
    created = []
    failed = []
    
    for hyp in hypotheses:
        url = create_issue(hyp)
        if url:
            created.append((hyp['id'], url))
        else:
            failed.append(hyp['id'])
    
    print("\n" + "=" * 60)
    print(f"✅ Created: {len(created)} issues")
    print(f"⚠️  Failed: {len(failed)} issues")
    
    if failed:
        print(f"\nFailed IDs: {', '.join(failed)}")
    
    print("\n✅ Issue creation complete!")
    print("Next: Queue these issues in Jules Ultra panel for parallel execution")
    print("Jules Bot will read issues, implement changes, and open PRs automatically")

if __name__ == '__main__':
    main()

