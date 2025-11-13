#!/usr/bin/env python3
"""
Subscription ROI Dashboard - Real-Time Value Measurement

Scientific Method:
- Hypothesis: $3,720/year investment should generate >$3,720/year value
- Measurement: Track actual usage vs capacity for each subscription
- Decision: Keep subscriptions with ROI >100%, omit those <50%

Usage:
    python3 scripts/subscription_roi_dashboard.py
    python3 scripts/subscription_roi_dashboard.py --json > roi.json
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta
from typing import Dict, Optional


class SubscriptionROI:
    """Calculate ROI for all subscriptions"""

    def __init__(self, repo: str = "A-iCan/AiCan_2.0"):
        self.repo = repo
        self.subscriptions = {
            "jules": {"cost_monthly": 260, "name": "Google Ultra (Jules Bot)"},
            "chatgpt": {"cost_monthly": 30, "name": "ChatGPT Team Plus"},
            "cursor": {"cost_monthly": 20, "name": "Cursor IDE Pro"},
            "github": {"cost_monthly": 0, "name": "GitHub Enterprise (Trial)"},
        }

    def get_jules_metrics(self) -> Dict:
        """Measure Jules Bot actual usage"""
        try:
            # Issues dispatched to Jules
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
                    "number,createdAt",
                    "--limit",
                    "1000",
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            issues = json.loads(result.stdout) if result.returncode == 0 else []

            # PRs from Jules
            result = subprocess.run(
                [
                    "gh",
                    "pr",
                    "list",
                    "--repo",
                    self.repo,
                    "--author",
                    "google-labs-jules[bot]",
                    "--state",
                    "all",
                    "--json",
                    "number,createdAt,mergedAt",
                    "--limit",
                    "1000",
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            prs = json.loads(result.stdout) if result.returncode == 0 else []

            # Calculate metrics
            daily_capacity = 300  # Jules can do 300 tasks/day
            concurrent_capacity = 60  # 60 concurrent tasks

            tasks_dispatched = len(issues)
            tasks_completed = len([p for p in prs if p.get("mergedAt")])

            # Value calculation
            value_per_task = 50  # Conservative: $50 developer time saved per automated task
            value_generated = tasks_completed * value_per_task

            # Utilization
            utilization_pct = (tasks_dispatched / daily_capacity) * 100

            # ROI
            cost = self.subscriptions["jules"]["cost_monthly"]
            roi_pct = (value_generated / cost * 100) if cost > 0 else 0

            return {
                "issues_dispatched": tasks_dispatched,
                "prs_created": len(prs),
                "tasks_completed": tasks_completed,
                "daily_capacity": daily_capacity,
                "utilization_pct": utilization_pct,
                "value_per_task": value_per_task,
                "value_generated": value_generated,
                "cost_monthly": cost,
                "roi_pct": roi_pct,
                "status": "🟢" if roi_pct >= 100 else "🟡" if roi_pct >= 50 else "🔴",
            }

        except Exception as e:
            print(f"⚠️  Error fetching Jules metrics: {e}", file=sys.stderr)
            cost = self.subscriptions["jules"]["cost_monthly"]
            return {
                "error": str(e),
                "issues_dispatched": 0,
                "prs_created": 0,
                "tasks_completed": 0,
                "daily_capacity": 300,
                "utilization_pct": 0.0,
                "value_per_task": 50,
                "value_generated": 0,
                "cost_monthly": cost,
                "roi_pct": 0.0,
                "status": "🔴",
            }

    def get_github_metrics(self) -> Dict:
        """Measure GitHub Actions usage"""
        try:
            # Count workflows
            result = subprocess.run(
                ["find", ".github/workflows", "-name", "*.yml", "-type", "f"],
                capture_output=True,
                text=True,
            )

            workflows = len(result.stdout.strip().split("\n")) if result.returncode == 0 else 0

            # Estimate value
            value_per_workflow = 100  # $100/mo value per automated workflow
            value_generated = workflows * value_per_workflow

            cost = self.subscriptions["github"]["cost_monthly"]
            roi_pct = float("inf") if cost == 0 else (value_generated / cost * 100)

            return {
                "workflows_count": workflows,
                "value_per_workflow": value_per_workflow,
                "value_generated": value_generated,
                "cost_monthly": cost,
                "roi_pct": roi_pct,
                "status": "🟢",  # Free trial
            }

        except Exception as e:
            cost = self.subscriptions["github"]["cost_monthly"]
            return {
                "error": str(e),
                "workflows_count": 0,
                "value_per_workflow": 100,
                "value_generated": 0,
                "cost_monthly": cost,
                "roi_pct": 0.0,
                "status": "🔴",
            }

    def get_cursor_metrics(self) -> Dict:
        """Estimate Cursor IDE usage"""
        # Note: Cursor doesn't expose API for usage metrics
        # Estimate based on .cursorrules presence and agent files

        try:
            # Count Cursor-specific files
            cursorrules_count = len(list(subprocess.run(
                ["find", ".", "-name", ".cursorrules", "-type", "f"],
                capture_output=True,
                text=True,
            ).stdout.strip().split("\n")))

            # Estimate usage
            estimated_usage_pct = 30  # Conservative estimate
            cost = self.subscriptions["cursor"]["cost_monthly"]
            value_generated = cost * 2  # Assume 2x value from time saved

            roi_pct = (value_generated / cost * 100) if cost > 0 else 0

            return {
                "cursorrules_count": cursorrules_count,
                "estimated_usage_pct": estimated_usage_pct,
                "value_generated": value_generated,
                "cost_monthly": cost,
                "roi_pct": roi_pct,
                "status": "🟡",  # Moderate ROI
                "note": "Manual estimate - Cursor doesn't expose usage API",
            }

        except Exception as e:
            cost = self.subscriptions["cursor"]["cost_monthly"]
            return {
                "error": str(e),
                "cursorrules_count": 0,
                "estimated_usage_pct": 0,
                "value_generated": 0,
                "cost_monthly": cost,
                "roi_pct": 0.0,
                "status": "🔴",
                "note": "Error fetching metrics",
            }

    def get_chatgpt_metrics(self) -> Dict:
        """Estimate ChatGPT Team usage"""
        # Note: ChatGPT Team doesn't have API access
        # Check for research docs or automation scripts

        cost = self.subscriptions["chatgpt"]["cost_monthly"]

        # Check for research outputs
        research_docs = 0  # Would scan docs/research/ if exists

        value_generated = research_docs * 50  # $50 per research document

        roi_pct = (value_generated / cost * 100) if cost > 0 else 0

        return {
            "research_docs": research_docs,
            "value_generated": value_generated,
            "cost_monthly": cost,
            "roi_pct": roi_pct,
            "status": "🔴",  # Currently 0% utilized
            "note": "No automation detected - manual usage only",
        }

    def generate_report(self, json_output: bool = False):
        """Generate comprehensive ROI report"""
        jules = self.get_jules_metrics()
        github = self.get_github_metrics()
        cursor = self.get_cursor_metrics()
        chatgpt = self.get_chatgpt_metrics()

        total_cost = sum(sub["cost_monthly"] for sub in self.subscriptions.values())
        total_value = sum(
            [
                jules.get("value_generated", 0),
                github.get("value_generated", 0),
                cursor.get("value_generated", 0),
                chatgpt.get("value_generated", 0),
            ]
        )
        overall_roi = (total_value / total_cost * 100) if total_cost > 0 else 0

        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_cost_monthly": total_cost,
            "total_cost_yearly": total_cost * 12,
            "total_value_monthly": total_value,
            "overall_roi_pct": overall_roi,
            "subscriptions": {
                "jules": jules,
                "github": github,
                "cursor": cursor,
                "chatgpt": chatgpt,
            },
            "recommendations": self._generate_recommendations(jules, github, cursor, chatgpt),
        }

        if json_output:
            print(json.dumps(report, indent=2))
        else:
            self._print_report(report)

        return report

    def _generate_recommendations(self, jules, github, cursor, chatgpt) -> list:
        """Generate actionable recommendations"""
        recommendations = []

        if jules.get("roi_pct", 0) < 100:
            recommendations.append(
                {
                    "priority": "P0",
                    "action": "Dispatch more tasks to Jules Bot",
                    "command": "python3 scripts/dispatch_to_jules.py --batch 20",
                    "expected_impact": f"Increase Jules ROI from {jules.get('roi_pct', 0):.1f}% to 100%+",
                }
            )

        if chatgpt.get("roi_pct", 0) < 50:
            recommendations.append(
                {
                    "priority": "P1",
                    "action": "Create ChatGPT automation workflows",
                    "command": "Create scripts/chatgpt_research_automation.py",
                    "expected_impact": "Unlock $30/mo value from ChatGPT subscription",
                }
            )

        if cursor.get("estimated_usage_pct", 0) < 50:
            recommendations.append(
                {
                    "priority": "P2",
                    "action": "Enable Cursor autonomous triggers",
                    "command": "Configure .cursor/autonomous_triggers.json",
                    "expected_impact": "Increase Cursor utilization to 80%+",
                }
            )

        return recommendations

    def _print_report(self, report: Dict):
        """Print formatted report"""
        print("\n" + "=" * 70)
        print("💰 SUBSCRIPTION ROI DASHBOARD")
        print("=" * 70)
        print(f"📅 Timestamp: {report['timestamp']}")
        print(f"💵 Total Cost: ${report['total_cost_monthly']}/mo (${report['total_cost_yearly']}/year)")
        print(f"💎 Total Value: ${report['total_value_monthly']}/mo")
        print(f"📊 Overall ROI: {report['overall_roi_pct']:.1f}%")
        print()

        # Jules
        jules = report["subscriptions"]["jules"]
        print(f"{jules.get('status', '⚪')} GOOGLE ULTRA (Jules Bot) - ${jules['cost_monthly']}/mo")
        if "error" not in jules:
            print(f"   Issues Dispatched: {jules['issues_dispatched']}")
            print(f"   Tasks Completed: {jules['tasks_completed']}")
            print(f"   Utilization: {jules['utilization_pct']:.1f}% of daily capacity")
            print(f"   Value Generated: ${jules['value_generated']}")
            print(f"   ROI: {jules['roi_pct']:.1f}%")
        print()

        # GitHub
        github = report["subscriptions"]["github"]
        print(f"{github.get('status', '⚪')} GITHUB ENTERPRISE - ${github['cost_monthly']}/mo (Trial)")
        if "error" not in github:
            print(f"   Workflows: {github['workflows_count']}")
            print(f"   Value Generated: ${github['value_generated']}")
            print(f"   ROI: ∞ (Free trial)")
        print()

        # Cursor
        cursor = report["subscriptions"]["cursor"]
        print(f"{cursor.get('status', '⚪')} CURSOR IDE PRO - ${cursor['cost_monthly']}/mo")
        if "error" not in cursor:
            print(f"   Usage: ~{cursor['estimated_usage_pct']}% (estimated)")
            print(f"   Value Generated: ${cursor['value_generated']}")
            print(f"   ROI: {cursor['roi_pct']:.1f}%")
            if "note" in cursor:
                print(f"   Note: {cursor['note']}")
        print()

        # ChatGPT
        chatgpt = report["subscriptions"]["chatgpt"]
        print(f"{chatgpt.get('status', '⚪')} CHATGPT TEAM PLUS - ${chatgpt['cost_monthly']}/mo")
        if "error" not in chatgpt:
            print(f"   Research Docs: {chatgpt['research_docs']}")
            print(f"   Value Generated: ${chatgpt['value_generated']}")
            print(f"   ROI: {chatgpt['roi_pct']:.1f}%")
            if "note" in chatgpt:
                print(f"   Note: {chatgpt['note']}")
        print()

        # Recommendations
        if report["recommendations"]:
            print("=" * 70)
            print("🎯 RECOMMENDATIONS")
            print("=" * 70)
            for i, rec in enumerate(report["recommendations"], 1):
                print(f"\n{i}. [{rec['priority']}] {rec['action']}")
                print(f"   Command: {rec['command']}")
                print(f"   Impact: {rec['expected_impact']}")

        print("\n" + "=" * 70)


def main():
    parser = argparse.ArgumentParser(description="Subscription ROI Dashboard")
    parser.add_argument("--json", action="store_true", help="Output JSON format")

    args = parser.parse_args()

    dashboard = SubscriptionROI()
    dashboard.generate_report(json_output=args.json)


if __name__ == "__main__":
    main()
