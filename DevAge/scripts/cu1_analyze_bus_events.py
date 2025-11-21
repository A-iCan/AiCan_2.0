#!/usr/bin/env python3
"""
CU1: Analyze bus events for monetization metrics
P0: Calculate conversion rates, reply rates, and update experiment docs
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from datetime import datetime

REPO_ROOT = Path(__file__).parent.parent
BUS_EVENTS_PATH = REPO_ROOT / "bus" / "events.jsonl"


def load_mergeproof_events() -> list[dict]:
    """Load all MergeProof monetization events from bus."""
    if not BUS_EVENTS_PATH.exists():
        return []
    
    events = []
    with BUS_EVENTS_PATH.open() as f:
        for line in f:
            if not line.strip():
                continue
            if "MERGEPROOF_MONETIZATION" not in line:
                continue
            try:
                event = json.loads(line)
                events.append(event)
            except json.JSONDecodeError:
                continue
    
    return events


def analyze_events(events: list[dict]) -> dict:
    """Analyze events and calculate metrics."""
    metrics = {
        "total_events": len(events),
        "by_experiment": defaultdict(int),
        "by_channel": defaultdict(int),
        "by_event_type": defaultdict(int),
        "experiments": defaultdict(lambda: {
            "total": 0,
            "by_channel": defaultdict(int),
            "by_event_type": defaultdict(int),
        }),
    }
    
    for event in events:
        payload = event.get("payload", {})
        metadata = payload.get("metadata", {})
        exp_id = metadata.get("experiment_id", "unknown")
        channel = metadata.get("channel", "unknown")
        event_type = payload.get("event_type", event.get("event_type", "unknown"))
        
        metrics["by_experiment"][exp_id] += 1
        metrics["by_channel"][channel] += 1
        metrics["by_event_type"][event_type] += 1
        
        exp_metrics = metrics["experiments"][exp_id]
        exp_metrics["total"] += 1
        exp_metrics["by_channel"][channel] += 1
        exp_metrics["by_event_type"][event_type] += 1
    
    return metrics


def print_analysis(metrics: dict) -> None:
    """Print human-readable analysis."""
    print("=" * 60)
    print("📊 MergeProof Bus Event Analysis")
    print("=" * 60)
    print(f"\nTotal MergeProof events: {metrics['total_events']}")
    
    print("\n📈 By Experiment:")
    for exp_id, count in sorted(metrics["by_experiment"].items()):
        print(f"   {exp_id}: {count} events")
        exp_metrics = metrics["experiments"][exp_id]
        if exp_metrics["by_channel"]:
            print(f"      Channels: {dict(exp_metrics['by_channel'])}")
        if exp_metrics["by_event_type"]:
            print(f"      Event types: {dict(exp_metrics['by_event_type'])}")
    
    print("\n📧 By Channel:")
    for channel, count in sorted(metrics["by_channel"].items()):
        print(f"   {channel}: {count} events")
    
    print("\n🎯 By Event Type:")
    for event_type, count in sorted(metrics["by_event_type"].items()):
        print(f"   {event_type}: {count} events")
    
    print("\n" + "=" * 60)
    
    # Statistical assessment
    m001_count = metrics["by_experiment"].get("M-20251121-001", 0)
    if m001_count > 0:
        print(f"\n📊 M-20251121-001 Status:")
        print(f"   Current n: {m001_count}")
        print(f"   Target n: ≥30")
        print(f"   Remaining: {max(0, 30 - m001_count)} exposures needed")
        if m001_count >= 30:
            print("   ✅ Statistical validity threshold MET")
        else:
            print("   ⚠️  Below statistical validity threshold (n≥30)")


def main() -> int:
    """Main entry point."""
    events = load_mergeproof_events()
    
    if not events:
        print("❌ No MergeProof events found in bus/events.jsonl")
        return 1
    
    metrics = analyze_events(events)
    print_analysis(metrics)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

