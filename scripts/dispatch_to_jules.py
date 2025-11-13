#!/usr/bin/env python3
"""
Jules Bot Dispatcher - Maximize Google Ultra Subscription ($260/mo)

Scientific Method:
- Hypothesis: Jules can execute 60 hypotheses in parallel
- Measurement: Track issues created, PRs merged, time saved
- Target ROI: >100% ($260 value from $260 cost)

Usage:
    python3 scripts/dispatch_to_jules.py --batch 10  # Start with 10
    python3 scripts/dispatch_to_jules.py --batch 60  # Full capacity
"""

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import yaml


class JulesDispatcher:
    """Dispatch tasks to Jules Bot with ROI tracking"""

    def __init__(self, repo: str = "A-iCan/AiCan_2.0"):
        self.repo = repo
        self.backlog_path = Path("DevAge/.github/jules_task_backlog.yml")
        self.metrics = {
            "dispatched": 0,
            "failed": 0,
            "start_time": datetime.utcnow(),
        }

    def load_hypotheses(self) -> List[Dict]:
        """Load hypotheses from YAML backlog"""
        if not self.backlog_path.exists():
            print(f"❌ Backlog not found: {self.backlog_path}")
            return []

        with open(self.backlog_path) as f:
            data = yaml.safe_load(f)

        # Extract P5 Jules hypotheses
        hypotheses = data.get("p5_jules_hypotheses", [])
        print(f"📋 Loaded {len(hypotheses)} hypotheses from backlog")
        return hypotheses

    def create_jules_issue(self, hyp: Dict) -> Optional[str]:
        """
        Create GitHub issue for Jules Bot

        Issue format optimized for Jules auto-execution:
        - Title: Clear, actionable
        - Body: Structured with goal, change, metric
        - Labels: jules:auto (triggers auto-merge)
        """
        title = f"{hyp['id']}: {hyp['name']}"

        body = f"""## Hypothesis: {hyp['id']}

**Category**: {hyp['category']}
**Goal**: {hyp['goal']}

### Implementation Required
{hyp['change']}

### Success Criteria
✅ {hyp['metric']}

---

**Assigned to**: Jules Bot (`google-labs-jules[bot]`)
**Auto-merge**: Enabled on passing tests
**Expected outcome**: PR with implementation + tests

### Jules Execution Checklist
- [ ] Implementation complete
- [ ] Unit tests added and passing
- [ ] Integration tests passing
- [ ] Success criteria validated
- [ ] PR created with `jules:auto` label
- [ ] Auto-merged on CI success

---
*Dispatched by Jules Dispatcher*
*Timestamp*: {datetime.utcnow().isoformat()}
*Tracking ID*: `jules-{hyp['id'].lower()}-{int(time.time())}`
"""

        try:
            # Create issue via gh CLI
            result = subprocess.run(
                [
                    "gh",
                    "issue",
                    "create",
                    "--repo",
                    self.repo,
                    "--title",
                    title,
                    "--body",
                    body,
                    "--label",
                    "jules:auto",
                    "--label",
                    "hypothesis",
                    "--label",
                    hyp["category"].lower().replace(" ", "-").replace("/", "-"),
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode == 0:
                issue_url = result.stdout.strip()
                print(f"✅ {hyp['id']}: {issue_url}")
                self.metrics["dispatched"] += 1
                return issue_url
            else:
                error = result.stderr.strip()
                print(f"❌ {hyp['id']}: Failed - {error[:100]}")
                self.metrics["failed"] += 1
                return None

        except subprocess.TimeoutExpired:
            print(f"⏱️  {hyp['id']}: Timeout (>30s)")
            self.metrics["failed"] += 1
            return None
        except Exception as e:
            print(f"❌ {hyp['id']}: Exception - {e}")
            self.metrics["failed"] += 1
            return None

    def dispatch_batch(self, batch_size: int = 10, start_index: int = 0):
        """Dispatch a batch of hypotheses to Jules"""
        hypotheses = self.load_hypotheses()

        if not hypotheses:
            print("❌ No hypotheses found in backlog")
            return

        # Select batch
        end_index = min(start_index + batch_size, len(hypotheses))
        batch = hypotheses[start_index:end_index]

        print(f"\n🚀 Dispatching {len(batch)} hypotheses to Jules Bot...")
        print(f"   Batch: {start_index + 1}-{end_index} of {len(hypotheses)}")
        print("=" * 60)

        for hyp in batch:
            self.create_jules_issue(hyp)
            time.sleep(2)  # Rate limit: 30 issues/min max

        self.print_summary()

    def print_summary(self):
        """Print execution summary with ROI calculation"""
        elapsed = (datetime.utcnow() - self.metrics["start_time"]).total_seconds()

        print("\n" + "=" * 60)
        print("📊 JULES DISPATCHER SUMMARY")
        print("=" * 60)
        print(f"✅ Dispatched: {self.metrics['dispatched']}")
        print(f"❌ Failed: {self.metrics['failed']}")
        print(f"⏱️  Elapsed: {elapsed:.1f}s")
        print(f"📈 Rate: {self.metrics['dispatched'] / (elapsed / 60):.1f} issues/min")

        # ROI Calculation
        jules_cost_monthly = 260  # USD
        jules_daily_capacity = 300  # tasks/day
        value_per_task = 50  # Conservative: $50 value per automated task

        utilization_pct = (self.metrics["dispatched"] / jules_daily_capacity) * 100
        value_generated = self.metrics["dispatched"] * value_per_task
        roi_pct = (value_generated / jules_cost_monthly) * 100 if jules_cost_monthly > 0 else 0

        print(f"\n💰 ROI ANALYSIS")
        print(f"   Jules Cost: ${jules_cost_monthly}/mo")
        print(f"   Utilization: {utilization_pct:.1f}% of daily capacity")
        print(f"   Value Generated: ${value_generated}")
        print(f"   ROI: {roi_pct:.1f}%")

        if roi_pct < 100:
            print(f"\n⚠️  WARNING: Below target ROI (100%)")
            print(f"   Recommendation: Dispatch {int(jules_cost_monthly / value_per_task)} more tasks")
        else:
            print(f"\n✅ EXCELLENT: Exceeding target ROI!")

    def get_jules_status(self) -> Dict:
        """Get current Jules Bot activity status"""
        try:
            # Get issues with jules:auto label
            result = subprocess.run(
                [
                    "gh",
                    "issue",
                    "list",
                    "--repo",
                    self.repo,
                    "--label",
                    "jules:auto",
                    "--json",
                    "number,title,createdAt,state",
                    "--limit",
                    "100",
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            issues = json.loads(result.stdout) if result.returncode == 0 else []

            # Get PRs from Jules
            result = subprocess.run(
                [
                    "gh",
                    "pr",
                    "list",
                    "--repo",
                    self.repo,
                    "--author",
                    "google-labs-jules[bot]",
                    "--json",
                    "number,title,createdAt,state,mergedAt",
                    "--limit",
                    "100",
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            prs = json.loads(result.stdout) if result.returncode == 0 else []

            return {
                "issues_total": len(issues),
                "issues_open": len([i for i in issues if i["state"] == "open"]),
                "prs_total": len(prs),
                "prs_merged": len([p for p in prs if p.get("mergedAt")]),
            }

        except Exception as e:
            print(f"⚠️  Could not fetch Jules status: {e}")
            return {}


def main():
    parser = argparse.ArgumentParser(description="Dispatch tasks to Jules Bot")
    parser.add_argument(
        "--batch", type=int, default=10, help="Number of tasks to dispatch (default: 10)"
    )
    parser.add_argument("--start", type=int, default=0, help="Start index (default: 0)")
    parser.add_argument("--status", action="store_true", help="Show Jules Bot status only")

    args = parser.parse_args()

    dispatcher = JulesDispatcher()

    if args.status:
        status = dispatcher.get_jules_status()
        print("\n📊 JULES BOT STATUS")
        print("=" * 60)
        print(f"Issues Total: {status.get('issues_total', 0)}")
        print(f"Issues Open: {status.get('issues_open', 0)}")
        print(f"PRs Total: {status.get('prs_total', 0)}")
        print(f"PRs Merged: {status.get('prs_merged', 0)}")
    else:
        dispatcher.dispatch_batch(batch_size=args.batch, start_index=args.start)


if __name__ == "__main__":
    main()
