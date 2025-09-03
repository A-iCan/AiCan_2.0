#!/usr/bin/env python3
"""
Analyze agent failure patterns to identify systematic issues
"""

import json
import subprocess
import sys
from pathlib import Path
from collections import defaultdict


def run_smoke_test():
    """Run smoke test and return results"""
    result = subprocess.run(
        ["python", "tools/health/agent_smoke.py"], capture_output=True, text=True
    )

    if result.returncode != 0:
        print(f"Error running smoke test: {result.stderr}")
        return None

    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as e:
        print(f"JSON decode error: {e}")
        return None


def categorize_error(error_msg):
    """Categorize error messages into common patterns"""
    error_msg = str(error_msg).lower()

    if "importerror" in error_msg:
        return "Import/Module Issues"
    elif "keyerror" in error_msg:
        return "State/Data Issues"
    elif "attributeerror" in error_msg:
        return "Interface Issues"
    elif "runtime" in error_msg and "below minimum" in error_msg:
        return "Timing Issues"
    elif "no" in error_msg and ("found" in error_msg or "available" in error_msg):
        return "Missing Resources"
    elif "disabled" in error_msg:
        return "Configuration Issues"
    elif "timeout" in error_msg or "connection" in error_msg:
        return "Network/Service Issues"
    else:
        return "Other Issues"


def analyze_failures():
    """Analyze failure patterns across agents"""
    data = run_smoke_test()
    if not data:
        return None

    # Collect failure information
    patterns = defaultdict(list)
    failing_agents = []

    for result in data.get("results", []):
        if not result.get("success", False):
            agent = result.get("agent", "unknown")
            error = result.get("error", "Unknown error")

            failing_agents.append(agent)
            category = categorize_error(error)
            patterns[category].append(
                {
                    "agent": agent,
                    "error": error,
                    "duration": result.get("duration_ms", 0),
                }
            )

    return {
        "total_failing": len(failing_agents),
        "patterns": dict(patterns),
        "summary": data.get("summary", {}),
    }


def generate_fix_plan(analysis):
    """Generate systematic fix plan based on failure patterns"""
    if not analysis:
        return []

    fix_plan = []
    patterns = analysis["patterns"]

    # Priority order for fixes
    priority_order = [
        "Import/Module Issues",
        "Timing Issues",
        "State/Data Issues",
        "Interface Issues",
        "Configuration Issues",
        "Missing Resources",
        "Network/Service Issues",
        "Other Issues",
    ]

    for category in priority_order:
        if category in patterns:
            issues = patterns[category]
            fix_plan.append(
                {
                    "category": category,
                    "count": len(issues),
                    "agents": [issue["agent"] for issue in issues],
                    "examples": [issue["error"] for issue in issues[:3]],
                    "priority": priority_order.index(category) + 1,
                }
            )

    return fix_plan


def main():
    """Main analysis function"""
    print("AGENT FAILURE ANALYSIS")
    print("=" * 50)

    analysis = analyze_failures()
    if not analysis:
        print("Failed to analyze agent failures")
        return False

    summary = analysis["summary"]
    print(f"Total agents: {summary.get('total', 0)}")
    print(f"Passing agents: {summary.get('passed', 0)}")
    print(f"Failing agents: {analysis['total_failing']}")
    print(
        f"Success rate: {(summary.get('passed', 0) / summary.get('total', 1)) * 100:.1f}%"
    )
    print()

    print("FAILURE BREAKDOWN BY CATEGORY:")
    print("-" * 40)

    fix_plan = generate_fix_plan(analysis)

    for plan_item in fix_plan:
        category = plan_item["category"]
        count = plan_item["count"]
        agents = plan_item["agents"]
        examples = plan_item["examples"]
        priority = plan_item["priority"]

        print(f"\n{priority}. {category}: {count} agents")
        print(f"   Agents: {', '.join(agents[:5])}")
        if len(agents) > 5:
            print(f"   ... and {len(agents) - 5} more")
        print(f"   Example errors:")
        for example in examples:
            print(f"     - {example[:80]}...")

    print("\n" + "=" * 50)
    print("RECOMMENDED FIX ORDER:")
    print("-" * 25)

    for i, plan_item in enumerate(fix_plan, 1):
        category = plan_item["category"]
        count = plan_item["count"]
        print(f"{i}. Fix {category} ({count} agents)")

    # Save detailed results
    with open("tools/analysis/failure_analysis.json", "w") as f:
        json.dump(analysis, f, indent=2)

    print(f"\nDetailed analysis saved to: tools/analysis/failure_analysis.json")

    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
