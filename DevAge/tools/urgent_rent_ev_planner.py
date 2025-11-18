#!/usr/bin/env python3
"""
Urgent Rent EV Planner

This script is ANALYSIS-ONLY. It computes expected value (EV) for monetization
tracks and generates a plan object. It does NOT touch the Team Bus in production.

TU can later wire its output into the real CU bus if desired.

Usage:
    python3 DevAge/tools/urgent_rent_ev_planner.py

Output:
    - Prints ranked tracks to stdout
    - Prints adversarial conclusion
    - Prints JSON plan to stdout
    - Writes JSON plan to DevAge/tools/_generated/urgent_rent_plan.json
"""

import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any


# ============================================================================
# Constants
# ============================================================================

DAYS_LEFT = 13  # 2025-11-17 to 2025-11-30
MONTHS_RENT = 3
RENT_TARGET_USD = 3000  # Minimum target


# ============================================================================
# Data Classes
# ============================================================================

@dataclass
class MonetizationTrack:
    """Represents a monetization strategy with its parameters."""

    name: str
    min_time_to_first_cash_days: int
    setup_hours_required: int
    price_point: float
    max_deal_attempts: int
    prob_deal_success: float
    external_blockers: bool = False
    notes: str = ""


@dataclass
class Experiment:
    """Represents an execution experiment for a track."""

    experiment_id: str
    name: str
    channel: str
    timebox_days: int
    success_threshold: str
    hard_stop_rule: str
    cost_usd: float = 0.0
    expected_leads: int = 0
    expected_conversion_rate: float = 0.0
    status: str = "PENDING"


# ============================================================================
# Track Definitions
# ============================================================================

def define_tracks() -> List[MonetizationTrack]:
    """Define all monetization tracks being evaluated."""

    return [
        MonetizationTrack(
            name="UltraAudit",
            min_time_to_first_cash_days=3,
            setup_hours_required=4,
            price_point=1500,  # Standard tier
            max_deal_attempts=50,
            prob_deal_success=0.15,
            external_blockers=False,
            notes="Professional Storybook privacy & performance audits. "
                  "Landing page deployed, Gumroad active. Rush tier available at $2,500."
        ),

        MonetizationTrack(
            name="ChromeExtension",
            min_time_to_first_cash_days=7,
            setup_hours_required=20,
            price_point=5,  # Monthly subscription
            max_deal_attempts=100,
            prob_deal_success=0.05,
            external_blockers=True,
            notes="AiCan Read extension. Requires CWS approval (external blocker), "
                  "packaging, and marketing. Low price point requires high volume."
        ),

        MonetizationTrack(
            name="StoryAppTips",
            min_time_to_first_cash_days=14,
            setup_hours_required=30,
            price_point=2,  # Per-tip revenue
            max_deal_attempts=500,
            prob_deal_success=0.01,
            external_blockers=True,
            notes="In-app tips for AiCan Studio storybook app. Requires app deployment, "
                  "payment integration, user base growth. Unproven conversion funnel."
        ),

        MonetizationTrack(
            name="Freelance",
            min_time_to_first_cash_days=2,
            setup_hours_required=2,
            price_point=3000,  # Per-project
            max_deal_attempts=10,
            prob_deal_success=0.20,
            external_blockers=False,
            notes="Direct client work (web dev, component audits, consulting). "
                  "Fast to cash but competes for same time as Ultra Audit delivery."
        ),
    ]


def define_ultra_audit_experiments() -> List[Experiment]:
    """Define experiments for Ultra Audit track."""

    return [
        Experiment(
            experiment_id="E1",
            name="Hacker News (Show HN)",
            channel="HackerNews",
            timebox_days=1,
            success_threshold="≥ 3 meaningful comments OR ≥ 1 lead request",
            hard_stop_rule="If downvoted to oblivion in first hour, pivot to E2",
            cost_usd=0.0,
            expected_leads=3,
            expected_conversion_rate=0.05,
            status="PENDING"
        ),

        Experiment(
            experiment_id="E2",
            name="Reddit (r/reactjs + r/webdev + r/frontend)",
            channel="Reddit",
            timebox_days=2,
            success_threshold="≥ 10 upvotes OR ≥ 2 DMs per post",
            hard_stop_rule="If removed as spam, do not repost",
            cost_usd=0.0,
            expected_leads=8,
            expected_conversion_rate=0.05,
            status="PENDING"
        ),

        Experiment(
            experiment_id="E3",
            name="Twitter/X + LinkedIn",
            channel="Twitter+LinkedIn",
            timebox_days=2,
            success_threshold="≥ 50 impressions OR ≥ 1 DM",
            hard_stop_rule="If zero engagement after 24 hours, do not repost",
            cost_usd=0.0,
            expected_leads=4,
            expected_conversion_rate=0.05,
            status="PENDING"
        ),

        Experiment(
            experiment_id="E4",
            name="Warm Outreach (Email + DM)",
            channel="Email+Slack+Discord",
            timebox_days=4,
            success_threshold="≥ 2 responses per batch (10-20 contacts)",
            hard_stop_rule="If <10% response rate after first batch, refine messaging",
            cost_usd=0.0,
            expected_leads=6,
            expected_conversion_rate=0.10,
            status="PENDING"
        ),
    ]


# ============================================================================
# EV Calculation
# ============================================================================

def expected_value_for_track(track: MonetizationTrack) -> Dict[str, Any]:
    """
    Calculate expected value for a monetization track with weighting factors.

    Returns:
        Dict with raw EV, weighted EV, and all weighting factors
    """

    # Raw EV calculation
    expected_deals = track.max_deal_attempts * track.prob_deal_success
    expected_revenue = expected_deals * track.price_point

    # Weighting factors
    time_weight = 1.0
    if track.min_time_to_first_cash_days > DAYS_LEFT:
        time_weight = 0.2  # Severe penalty if exceeds deadline

    setup_weight = 1.0
    max_setup_hours = DAYS_LEFT * 3  # Assume 3 hours/day available
    if track.setup_hours_required > max_setup_hours:
        setup_weight = 0.5  # Penalty if setup time exceeds available hours

    blocker_weight = 1.0
    if track.external_blockers:
        blocker_weight = 0.5  # Penalty for external dependencies

    # Weighted EV
    combined_weight = time_weight * setup_weight * blocker_weight
    weighted_ev = expected_revenue * combined_weight

    return {
        "track_name": track.name,
        "expected_deals": round(expected_deals, 2),
        "expected_revenue": round(expected_revenue, 2),
        "time_weight": time_weight,
        "setup_weight": setup_weight,
        "blocker_weight": blocker_weight,
        "combined_weight": combined_weight,
        "weighted_ev": round(weighted_ev, 2),
        "raw_ev": round(expected_revenue, 2),
    }


def rank_tracks(tracks: List[MonetizationTrack]) -> List[Dict[str, Any]]:
    """
    Rank tracks by weighted EV (descending).

    Returns:
        List of track EV results sorted by weighted_ev
    """

    results = [expected_value_for_track(track) for track in tracks]
    results.sort(key=lambda x: x["weighted_ev"], reverse=True)

    # Add rank
    for i, result in enumerate(results, start=1):
        result["rank"] = i

    return results


# ============================================================================
# Plan Object Builder
# ============================================================================

def build_plan_object(
    ranked_tracks: List[Dict[str, Any]],
    experiments: List[Experiment]
) -> Dict[str, Any]:
    """
    Build plan object compatible with Team Bus schema (if needed later).

    Returns:
        Dict representing the urgent rent plan
    """

    focus_track = ranked_tracks[0]["track_name"] if ranked_tracks else "Unknown"

    # Simplified track list for plan
    tracks_summary = [
        {
            "name": t["track_name"],
            "rank": t["rank"],
            "weighted_ev": t["weighted_ev"],
            "raw_ev": t["raw_ev"],
        }
        for t in ranked_tracks
    ]

    # Experiments list
    experiments_summary = [
        {
            "experiment_id": e.experiment_id,
            "name": e.name,
            "channel": e.channel,
            "timebox_days": e.timebox_days,
            "expected_leads": e.expected_leads,
            "expected_conversion_rate": e.expected_conversion_rate,
            "status": e.status,
        }
        for e in experiments
    ]

    # Summary text
    summary = (
        f"Focus: {focus_track} (Weighted EV: ${ranked_tracks[0]['weighted_ev']:,.0f}). "
        f"Objective: Pay {MONTHS_RENT} months rent (${RENT_TARGET_USD:,} minimum) "
        f"in {DAYS_LEFT} days via {len(experiments)} experiments across organic channels. "
        f"Success requires ≥ 2 deals at ${ranked_tracks[0]['raw_ev'] / ranked_tracks[0]['expected_deals']:,.0f} avg. "
        f"Zero budget, solo operator, manual fulfillment only."
    )

    return {
        "ts": datetime.now(timezone.utc).isoformat(),
        "kind": "plan.update",
        "plan_id": f"urgent_rent_{datetime.now().strftime('%Y-%m-%d')}",
        "focus_track": focus_track,
        "objective": {
            "months_rent": MONTHS_RENT,
            "target_usd": RENT_TARGET_USD,
            "days_left": DAYS_LEFT,
        },
        "tracks_ranked": tracks_summary,
        "experiments": experiments_summary,
        "summary": summary,
    }


# ============================================================================
# Main
# ============================================================================

def main() -> None:
    """Main execution."""

    print("=" * 70)
    print("URGENT RENT EV PLANNER – Adversarial Analysis")
    print("=" * 70)
    print()

    # Define tracks
    tracks = define_tracks()

    # Rank tracks
    ranked = rank_tracks(tracks)

    # Print ranking
    print("MONETIZATION TRACKS RANKED BY WEIGHTED EV:")
    print()
    print(f"{'Rank':<6} {'Track':<20} {'Raw EV':<12} {'Weighted EV':<14} {'Time':<7} {'Setup':<7} {'Blocker':<8}")
    print("-" * 70)

    for r in ranked:
        print(
            f"{r['rank']:<6} "
            f"{r['track_name']:<20} "
            f"${r['raw_ev']:>10,.0f} "
            f"${r['weighted_ev']:>12,.0f} "
            f"{r['time_weight']:<7.1f} "
            f"{r['setup_weight']:<7.1f} "
            f"{r['blocker_weight']:<8.1f}"
        )

    print()
    print("=" * 70)
    print()

    # Adversarial conclusion
    top_track = ranked[0]
    print("ADVERSARIAL CONCLUSION:")
    print()
    print(f"P0 = {top_track['track_name']} (Weighted EV: ${top_track['weighted_ev']:,.0f})")
    print()
    print("Reasoning:")
    print(f"- Highest weighted EV by {(top_track['weighted_ev'] - ranked[1]['weighted_ev']) / top_track['weighted_ev'] * 100:.0f}% margin")
    print(f"- Time to cash ({tracks[0].min_time_to_first_cash_days} days) fits within deadline ({DAYS_LEFT} days)")
    print(f"- Setup hours ({tracks[0].setup_hours_required}h) achievable in available time")
    print(f"- No external blockers (vs. ChromeExtension/StoryAppTips)")
    print()
    print(f"P1 = {ranked[1]['track_name']} (Backup if P0 fails)")
    print()
    print(f"OMIT = {', '.join([r['track_name'] for r in ranked[2:]])}")
    print()
    print("=" * 70)
    print()

    # Define experiments for top track
    experiments = define_ultra_audit_experiments()

    # Build plan object
    plan = build_plan_object(ranked, experiments)

    # Print JSON plan
    print("PLAN OBJECT (JSON):")
    print()
    print(json.dumps(plan, indent=2))
    print()

    # Write to file
    output_dir = Path(__file__).parent / "_generated"
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / "urgent_rent_plan.json"
    with open(output_file, "w") as f:
        json.dump(plan, f, indent=2)

    print("=" * 70)
    print(f"✅ Plan written to: {output_file}")
    print("=" * 70)


if __name__ == "__main__":
    main()
