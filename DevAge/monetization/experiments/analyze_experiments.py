#!/usr/bin/env python3
"""
Basic analysis of MergeProof experiment logs.

- internal_ci: compares review/merge durations and incident rates by arm
- pilot_customer: shows outcomes and ACV distributions
- outbound_funnel: shows reply and booking rates by channel

Pure stdlib, no pandas dependency.
"""

import csv
import os
from collections import Counter, defaultdict
from statistics import mean
from typing import Dict, List, Tuple

BASE_DIR = os.path.dirname(__file__)


def load_csv(path: str) -> List[Dict[str, str]]:
    if not os.path.exists(path):
        return []
    with open(path, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)


def safe_float(s: str):
    try:
        return float(s)
    except Exception:
        return None


def analyze_internal_ci(rows: List[Dict[str, str]]) -> None:
    print("=== internal_ci: MergeProof internal trial ===")
    if not rows:
        print("No data yet.")
        print()
        return

    by_arm: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for r in rows:
        arm = r.get("arm") or "unknown"
        by_arm[arm].append(r)

    for arm, arm_rows in by_arm.items():
        review_times = [safe_float(r.get("review_duration_hours", "")) for r in arm_rows]
        review_times = [x for x in review_times if x is not None]

        merge_times = [safe_float(r.get("merge_duration_hours", "")) for r in arm_rows]
        merge_times = [x for x in merge_times if x is not None]

        incidents = [r.get("incident_within_14d", "").lower() == "true" for r in arm_rows]
        incident_rate = sum(1 for x in incidents if x) / len(incidents) if incidents else 0.0

        print(f"- Arm: {arm}")
        print(f"  PRs: {len(arm_rows)}")
        if review_times:
            print(f"  avg review_duration_hours: {mean(review_times):.2f}")
        if merge_times:
            print(f"  avg merge_duration_hours:  {mean(merge_times):.2f}")
        print(f"  incident_rate_within_14d:   {incident_rate*100:.1f}%")
    print()


def analyze_pilot_customers(rows: List[Dict[str, str]]) -> None:
    print("=== pilot_customer: MergeProof pilot customers ===")
    if not rows:
        print("No data yet.")
        print()
        return

    outcomes = Counter(r.get("decision_outcome", "unknown") for r in rows)
    acvs = [safe_float(r.get("acv_usd", "")) for r in rows]
    acvs = [x for x in acvs if x is not None and x > 0]

    print(f"Total pilots: {len(rows)}")
    print("Outcomes:")
    for outcome, count in outcomes.items():
        print(f"  {outcome}: {count}")

    if acvs:
        print(f"Avg ACV (closed_won only): {mean(acvs):.2f} USD")
    print()


def analyze_outbound_funnel(rows: List[Dict[str, str]]) -> None:
    print("=== outbound_funnel: Outbound campaigns ===")
    if not rows:
        print("No data yet.")
        print()
        return

    by_channel: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for r in rows:
        ch = r.get("channel") or "unknown"
        by_channel[ch].append(r)

    for ch, ch_rows in by_channel.items():
        total = len(ch_rows)
        responses = [r.get("response_type", "none") for r in ch_rows]
        positive = sum(1 for r in responses if r == "positive")
        non_none = sum(1 for r in responses if r != "none")

        meetings = sum(1 for r in ch_rows if (r.get("meeting_booked", "").lower() == "true"))

        print(f"- Channel: {ch}")
        print(f"  touches:           {total}")
        print(f"  response_rate:     {non_none/total*100:.1f}%")
        print(f"  positive_rate:     {positive/total*100:.1f}%")
        print(f"  meeting_book_rate: {meetings/total*100:.1f}%")
    print()


def main() -> None:
    internal_path = os.path.join(BASE_DIR, "mergeproof_internal_trial.csv")
    pilot_path = os.path.join(BASE_DIR, "mergeproof_pilot_customers.csv")
    outbound_path = os.path.join(BASE_DIR, "outbound_funnel_events.csv")

    internal_rows = load_csv(internal_path)
    pilot_rows = load_csv(pilot_path)
    outbound_rows = load_csv(outbound_path)

    analyze_internal_ci(internal_rows)
    analyze_pilot_customers(pilot_rows)
    analyze_outbound_funnel(outbound_rows)


if __name__ == "__main__":
    main()

