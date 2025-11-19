#!/bin/bash
# mergeproof_daily.sh
# Daily execution script for MergeProof sales - prioritizes channels by EV/hour
# Uses EXPERIMENTS_MERGEPROOF.yaml to calculate expected value

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
EXPERIMENTS_FILE="$REPO_ROOT/DevAge/monetization/EXPERIMENTS_MERGEPROOF.yaml"

if [ ! -f "$EXPERIMENTS_FILE" ]; then
    echo "❌ ERROR: Experiments file not found: $EXPERIMENTS_FILE"
    exit 1
fi

echo "🔍 MergeProof Daily Execution Planner"
echo "======================================"
echo ""

# Calculate EV/hour for each experiment using Python
python3 <<PYTHON_SCRIPT
import yaml
import sys
from pathlib import Path

experiments_file = Path("$EXPERIMENTS_FILE")
with experiments_file.open() as f:
    data = yaml.safe_load(f)

experiments = data.get("mergeproof", {}).get("experiments", [])

# Calculate EV/hour for each experiment
results = []
for exp in experiments:
    if exp.get("test_status") != "READY":
        continue
    
    time_cost = exp.get("time_cost_hours", 1.0)
    expected_leads = exp.get("expected_leads", 0)
    prob_lead_to_call = exp.get("prob_lead_to_call", 0.0)
    prob_call_to_deal = exp.get("prob_call_to_deal", 0.0)
    avg_revenue = exp.get("avg_deal_revenue", 1200)
    
    # Calculate expected value
    expected_calls = expected_leads * prob_lead_to_call
    expected_deals = expected_calls * prob_call_to_deal
    expected_revenue = expected_deals * avg_revenue
    ev_per_hour = expected_revenue / time_cost if time_cost > 0 else 0
    
    results.append({
        "id": exp.get("id"),
        "channel": exp.get("channel"),
        "ev_per_hour": ev_per_hour,
        "expected_revenue": expected_revenue,
        "time_cost": time_cost,
        "expected_leads": expected_leads,
    })

# Sort by EV/hour (descending)
results.sort(key=lambda x: x["ev_per_hour"], reverse=True)

print("📊 CHANNEL PRIORITIZATION (by EV/hour):")
print("")
print(f"{'Rank':<6} {'Channel':<30} {'EV/hour':<12} {'Expected Revenue':<18} {'Time (hrs)':<12} {'Leads':<8}")
print("-" * 90)

for i, result in enumerate(results, 1):
    rank_emoji = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
    print(f"{rank_emoji:<6} {result['channel']:<30} \${result['ev_per_hour']:<11.2f} \${result['expected_revenue']:<17.2f} {result['time_cost']:<12.1f} {result['expected_leads']:<8}")

print("")
print("🎯 RECOMMENDED EXECUTION ORDER:")
print("")
for i, result in enumerate(results[:5], 1):
    print(f"{i}. {result['channel']} (ID: {result['id']})")
    print(f"   → Expected: \${result['expected_revenue']:.2f} revenue in {result['time_cost']:.1f} hours")
    print(f"   → EV/hour: \${result['ev_per_hour']:.2f}")
    print("")

# Calculate total potential
total_ev = sum(r["expected_revenue"] for r in results[:3])  # Top 3 channels
total_time = sum(r["time_cost"] for r in results[:3])

print("💰 TOP 3 CHANNELS COMBINED:")
print(f"   Total Expected Revenue: \${total_ev:.2f}")
print(f"   Total Time Investment: {total_time:.1f} hours")
print(f"   Combined EV/hour: \${total_ev/total_time:.2f}")
print("")

# Save top 3 to file for easy reference
top_3_file = Path("$REPO_ROOT/DevAge/monetization/_generated/top_channels_today.txt")
top_3_file.parent.mkdir(parents=True, exist_ok=True)
with top_3_file.open("w") as f:
    for result in results[:3]:
        f.write(f"{result['id']}\n")

print("✅ Top 3 channels saved to: $REPO_ROOT/DevAge/monetization/_generated/top_channels_today.txt")
PYTHON_SCRIPT

echo ""
echo "🚀 NEXT STEPS:"
echo "1. Review top 3 channels above"
echo "2. Execute outreach using templates in DAY1_SOCIAL_OUTREACH_TEMPLATES.md"
echo "3. Log results: python3 scripts/log_outcome.py --id E1_OUTBOUND_[CHANNEL] --contacted N ..."
echo ""
