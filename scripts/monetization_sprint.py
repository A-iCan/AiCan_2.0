#!/usr/bin/env python3
"""
Monetization Sprint Planner
Ranks experiments by Expected Value (EV) per hour to maximize revenue.
"""

import csv
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

# Experiment definitions with time estimates and conversion assumptions
EXPERIMENTS = [
    {
        "id": "E1",
        "name": "HN Post - Show HN: AiCan Studio",
        "description": "Post 'Show HN' on Hacker News about AiCan Studio",
        "time_hours": 0.5,
        "reach": 5000,  # Estimated HN views
        "ctr": 0.05,  # 5% click-through rate
        "conversion_rate": 0.02,  # 2% conversion (100 signups)
        "lifetime_value": 228,  # $19/mo * 12 months
        "platform": "HackerNews",
        "type": "post"
    },
    {
        "id": "E2",
        "name": "Reddit r/entrepreneur Post",
        "description": "Post in r/entrepreneur about AI agent automation",
        "time_hours": 0.75,
        "reach": 3000,
        "ctr": 0.04,
        "conversion_rate": 0.015,
        "lifetime_value": 228,
        "platform": "Reddit",
        "type": "post"
    },
    {
        "id": "E3",
        "name": "LinkedIn DMs to 50 Prospects",
        "description": "Personalized LinkedIn DMs to 50 target creators",
        "time_hours": 2.0,
        "reach": 50,
        "ctr": 0.60,  # High for DMs
        "conversion_rate": 0.10,  # 10% conversion (5 signups)
        "lifetime_value": 228,
        "platform": "LinkedIn",
        "type": "dm"
    },
    {
        "id": "E4",
        "name": "Twitter/X Thread",
        "description": "Post a thread about building AI agents",
        "time_hours": 0.5,
        "reach": 2000,
        "ctr": 0.03,
        "conversion_rate": 0.01,
        "lifetime_value": 228,
        "platform": "Twitter",
        "type": "post"
    },
    {
        "id": "E5",
        "name": "Indie Hackers Post",
        "description": "Post in Indie Hackers community",
        "time_hours": 0.5,
        "reach": 1500,
        "ctr": 0.06,
        "conversion_rate": 0.02,
        "lifetime_value": 228,
        "platform": "IndieHackers",
        "type": "post"
    },
    {
        "id": "E6",
        "name": "Product Hunt Launch Prep",
        "description": "Prepare and schedule Product Hunt launch",
        "time_hours": 3.0,
        "reach": 10000,
        "ctr": 0.08,
        "conversion_rate": 0.03,
        "lifetime_value": 228,
        "platform": "ProductHunt",
        "type": "launch"
    },
    {
        "id": "E7",
        "name": "Email Outreach to 20 Beta Testers",
        "description": "Personalized emails to 20 potential beta testers",
        "time_hours": 1.5,
        "reach": 20,
        "ctr": 0.70,  # Very high for email
        "conversion_rate": 0.25,  # 25% conversion (5 signups)
        "lifetime_value": 228,
        "platform": "Email",
        "type": "outreach"
    }
]


def calculate_ev(experiment: Dict) -> Tuple[float, Dict]:
    """Calculate Expected Value (EV) and detailed metrics for an experiment."""
    # Calculate conversions
    clicks = experiment["reach"] * experiment["ctr"]
    conversions = clicks * experiment["conversion_rate"]
    
    # Calculate revenue
    revenue = conversions * experiment["lifetime_value"]
    
    # Calculate EV per hour
    ev_per_hour = revenue / experiment["time_hours"] if experiment["time_hours"] > 0 else 0
    
    metrics = {
        "clicks": clicks,
        "conversions": conversions,
        "revenue": revenue,
        "ev_per_hour": ev_per_hour
    }
    
    return ev_per_hour, metrics


def rank_experiments(experiments: List[Dict]) -> List[Tuple[Dict, float, Dict]]:
    """Rank experiments by EV/hour."""
    ranked = []
    for exp in experiments:
        ev_per_hour, metrics = calculate_ev(exp)
        ranked.append((exp, ev_per_hour, metrics))
    
    # Sort by EV/hour (descending)
    ranked.sort(key=lambda x: x[1], reverse=True)
    return ranked


def print_ranked_output(ranked: List[Tuple[Dict, float, Dict]]):
    """Print ranked experiments in a readable format."""
    print("\n" + "="*80)
    print("MONETIZATION SPRINT PLANNER - RANKED BY EV/HOUR")
    print("="*80)
    print(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    for rank, (exp, ev_per_hour, metrics) in enumerate(ranked, 1):
        print(f"#{rank} - {exp['name']}")
        print(f"  Platform: {exp['platform']} | Type: {exp['type']}")
        print(f"  Time: {exp['time_hours']} hours")
        print(f"  Reach: {exp['reach']:,} | CTR: {exp['ctr']*100:.1f}% | Conversion: {exp['conversion_rate']*100:.1f}%")
        print(f"  Expected: {metrics['clicks']:.0f} clicks → {metrics['conversions']:.1f} conversions")
        print(f"  Revenue: ${metrics['revenue']:,.2f}")
        print(f"  ⭐ EV/Hour: ${ev_per_hour:,.2f}")
        print()


def create_csv_log(ranked: List[Tuple[Dict, float, Dict]], output_path: Path):
    """Create CSV log file for tracking experiment outcomes."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Check if file exists to determine if we need headers
    file_exists = output_path.exists()
    
    with open(output_path, 'a', newline='') as f:
        writer = csv.writer(f)
        
        # Write headers if new file
        if not file_exists:
            writer.writerow([
                "timestamp",
                "experiment_id",
                "experiment_name",
                "platform",
                "type",
                "time_hours",
                "reach",
                "ctr",
                "conversion_rate",
                "expected_clicks",
                "expected_conversions",
                "expected_revenue",
                "ev_per_hour",
                "rank",
                "executed",
                "actual_clicks",
                "actual_conversions",
                "actual_revenue",
                "notes"
            ])
        
        # Write experiment data
        for rank, (exp, ev_per_hour, metrics) in enumerate(ranked, 1):
            writer.writerow([
                datetime.now().isoformat(),
                exp["id"],
                exp["name"],
                exp["platform"],
                exp["type"],
                exp["time_hours"],
                exp["reach"],
                exp["ctr"],
                exp["conversion_rate"],
                round(metrics["clicks"], 2),
                round(metrics["conversions"], 2),
                round(metrics["revenue"], 2),
                round(ev_per_hour, 2),
                rank,
                "NO",  # Not executed yet
                "",  # Actual clicks (to be filled)
                "",  # Actual conversions (to be filled)
                "",  # Actual revenue (to be filled)
                ""  # Notes (to be filled)
            ])
    
    print(f"\n✅ CSV log created: {output_path}")
    print(f"   Log your actual outcomes in this file after executing experiments.\n")


def main():
    """Main execution function."""
    # Rank experiments
    ranked = rank_experiments(EXPERIMENTS)
    
    # Print ranked output
    print_ranked_output(ranked)
    
    # Create CSV log
    output_dir = Path("/Users/nguythe/DevAge/monetization/_generated")
    today = datetime.now().strftime("%Y%m%d")
    output_path = output_dir / f"monetization_log_{today}.csv"
    
    create_csv_log(ranked, output_path)
    
    # Print recommendations
    print("="*80)
    print("RECOMMENDATIONS")
    print("="*80)
    print("\nTop 3 experiments for TODAY (highest EV/hour):")
    for rank, (exp, ev_per_hour, metrics) in enumerate(ranked[:3], 1):
        total_time = sum(r[0]["time_hours"] for r in ranked[:rank])
        print(f"  {rank}. {exp['name']} (${ev_per_hour:,.2f}/hr, {exp['time_hours']}h)")
    
    total_time_top3 = sum(r[0]["time_hours"] for r in ranked[:3])
    total_ev_top3 = sum(r[1] * r[0]["time_hours"] for r in ranked[:3])
    
    print(f"\nTotal time for top 3: {total_time_top3:.1f} hours")
    print(f"Total expected value: ${total_ev_top3:,.2f}")
    print(f"\nAfter executing, log outcomes in: {output_path}")
    print("="*80)


if __name__ == "__main__":
    main()

