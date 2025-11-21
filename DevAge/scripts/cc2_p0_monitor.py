#!/usr/bin/env python3
"""
CC2 Real-Time P0 Execution Monitor
Tracks team execution metrics and calculates statistics for monetization sprint.

Usage:
    python3 cc2_p0_monitor.py [--follow] [--stats] [--summary]

Flags:
    --follow: Watch for new events continuously
    --stats: Calculate Bayesian statistics
    --summary: Print summary report
"""

import json
import sys
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
import time
from typing import Dict, List, Any, Optional

class P0Monitor:
    """Real-time monitor for P0 execution metrics."""

    def __init__(self, events_file: Path):
        self.events_file = events_file
        self.metrics = {
            "cu1_dms_sent": 0,
            "cu1_replies_received": 0,
            "cu4_demos_scheduled": 0,
            "cu4_deals_closed": 0,
            "total_revenue": 0,
            "cu2_baseline_captured": False,
            "cu2_delta_verified": False,
            "events_processed": 0,
            "raw_events": []
        }

    def load_events(self) -> List[Dict[str, Any]]:
        """Load all events from JSONL file."""
        events = []
        if not self.events_file.exists():
            return events

        try:
            with open(self.events_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            event = json.loads(line)
                            events.append(event)
                        except json.JSONDecodeError:
                            print(f"Warn: Invalid JSON: {line[:80]}", file=sys.stderr)
        except IOError as e:
            print(f"Error reading events file: {e}", file=sys.stderr)

        return events

    def process_events(self, events: List[Dict[str, Any]]) -> None:
        """Process events and update metrics."""
        for event in events:
            event_type = event.get("event_type", "")

            if event_type == "dm_sent":
                self.metrics["cu1_dms_sent"] += 1

            elif event_type == "reply_received":
                self.metrics["cu1_replies_received"] += 1

            elif event_type == "demo_scheduled":
                self.metrics["cu4_demos_scheduled"] += 1

            elif event_type == "deal_closed":
                self.metrics["cu4_deals_closed"] += 1
                self.metrics["total_revenue"] += event.get("deal_value", 0)

            elif event_type == "baseline_metrics_captured":
                self.metrics["cu2_baseline_captured"] = True

            elif event_type == "delta_calculated":
                self.metrics["cu2_delta_verified"] = True

            self.metrics["raw_events"].append(event)

        self.metrics["events_processed"] = len(events)

    def calculate_rates(self) -> Dict[str, float]:
        """Calculate response and conversion rates."""
        rates = {}

        if self.metrics["cu1_dms_sent"] > 0:
            rates["reply_rate"] = (
                self.metrics["cu1_replies_received"] /
                self.metrics["cu1_dms_sent"] * 100
            )
        else:
            rates["reply_rate"] = 0.0

        if self.metrics["cu1_replies_received"] > 0:
            rates["demo_rate"] = (
                self.metrics["cu4_demos_scheduled"] /
                self.metrics["cu1_replies_received"] * 100
            )
        else:
            rates["demo_rate"] = 0.0

        if self.metrics["cu4_demos_scheduled"] > 0:
            rates["close_rate"] = (
                self.metrics["cu4_deals_closed"] /
                self.metrics["cu4_demos_scheduled"] * 100
            )
        else:
            rates["close_rate"] = 0.0

        return rates

    def estimate_bayesian_posterior(self,
                                   observed: int,
                                   trials: int,
                                   prior_mean: float = 0.75) -> Dict[str, float]:
        """
        Estimate Bayesian posterior for success rate.
        Uses Beta-Binomial conjugate prior.
        """
        if trials == 0:
            return {
                "posterior_mean": prior_mean,
                "confidence": 0.0,
                "n": 0,
                "note": "No data yet"
            }

        # Beta prior: alpha=3 (expecting 75% success), beta=1
        alpha_prior = 3
        beta_prior = 1

        # Posterior: Beta(alpha + successes, beta + failures)
        alpha_post = alpha_prior + observed
        beta_post = beta_prior + (trials - observed)

        # Mean of posterior Beta distribution
        posterior_mean = alpha_post / (alpha_post + beta_post)

        # Credible interval width (indicator of confidence)
        total_post = alpha_post + beta_post
        confidence = min(1.0, total_post / 30)  # Confidence saturates at n=30

        return {
            "posterior_mean": posterior_mean,
            "confidence": confidence,
            "n": trials,
            "note": f"Based on {trials} trials, {observed} successes"
        }

    def print_summary(self) -> None:
        """Print execution summary report."""
        rates = self.calculate_rates()

        print("\n" + "="*70)
        print("CC2 REAL-TIME P0 EXECUTION MONITOR")
        print("="*70)
        print(f"Timestamp: {datetime.now(timezone.utc).isoformat()}Z")
        print()

        # CU1 Metrics
        print("📤 CU1 - Outbound Execution (LinkedIn DMs)")
        print("-" * 70)
        print(f"  DMs Sent:          {self.metrics['cu1_dms_sent']}")
        print(f"  Replies Received:  {self.metrics['cu1_replies_received']}")
        print(f"  Reply Rate:        {rates['reply_rate']:.1f}%")
        print()

        # CU4 Metrics
        print("📅 CU4 - Demo & Revenue Conversion")
        print("-" * 70)
        print(f"  Demos Scheduled:   {self.metrics['cu4_demos_scheduled']}")
        print(f"  Deals Closed:      {self.metrics['cu4_deals_closed']}")
        print(f"  Total Revenue:     ${self.metrics['total_revenue']:.0f}")
        print(f"  Demo → Close Rate: {rates['close_rate']:.1f}%")
        print()

        # CU2 Metrics
        print("🔬 CU2 - Case Study & Science")
        print("-" * 70)
        baseline_status = "✅ Complete" if self.metrics["cu2_baseline_captured"] else "⏳ Pending"
        delta_status = "✅ Complete" if self.metrics["cu2_delta_verified"] else "⏳ Pending"
        print(f"  Baseline Captured: {baseline_status}")
        print(f"  Delta Calculated:  {delta_status}")
        print()

        # Statistical Gating
        print("📊 Statistical Validation (H0M Framework)")
        print("-" * 70)

        # Reply Rate Bayesian
        reply_posterior = self.estimate_bayesian_posterior(
            self.metrics["cu1_replies_received"],
            self.metrics["cu1_dms_sent"],
            prior_mean=0.75
        )
        print(f"  Reply Rate Posterior Mean: {reply_posterior['posterior_mean']:.2%}")
        print(f"  Confidence Level (n={reply_posterior['n']}): {reply_posterior['confidence']:.1%}")

        # Close Rate Bayesian
        close_posterior = self.estimate_bayesian_posterior(
            self.metrics["cu4_deals_closed"],
            self.metrics["cu4_demos_scheduled"],
            prior_mean=0.33
        )
        print(f"  Close Rate Posterior Mean: {close_posterior['posterior_mean']:.2%}")
        print(f"  Confidence Level (n={close_posterior['n']}): {close_posterior['confidence']:.1%}")
        print()

        # Status
        print("📋 Execution Status")
        print("-" * 70)
        if self.metrics["cu1_dms_sent"] == 0:
            status = "❌ NOT STARTED - Waiting for CU1 to send DMs"
        elif self.metrics["cu1_dms_sent"] < 5:
            status = f"⏳ IN PROGRESS - {self.metrics['cu1_dms_sent']}/5 DMs sent"
        elif self.metrics["cu1_dms_sent"] >= 5 and self.metrics["cu1_replies_received"] == 0:
            status = "⏳ AWAITING RESPONSES - DMs sent, waiting for replies"
        elif self.metrics["cu4_demos_scheduled"] == 0:
            status = "⏳ RESPONDING PENDING - Replies received, demos not yet scheduled"
        else:
            status = f"✅ IN EXECUTION - {self.metrics['cu4_demos_scheduled']} demos scheduled"

        print(f"  {status}")
        print()
        print("="*70)

    def run(self, follow: bool = False, stats: bool = False, summary: bool = True) -> None:
        """Run the monitor."""
        last_count = 0

        while True:
            events = self.load_events()

            if len(events) != last_count:
                self.process_events(events)

                if summary:
                    self.print_summary()

                last_count = len(events)

            if not follow:
                break

            # Wait before checking again (in follow mode)
            time.sleep(5)

def main():
    """Main entry point."""
    events_file = Path("/Users/nguythe/AiCan_2.0/bus/events.jsonl")
    monitor = P0Monitor(events_file)

    follow = "--follow" in sys.argv
    stats = "--stats" in sys.argv
    summary = "--summary" in sys.argv or (not stats)

    try:
        monitor.run(follow=follow, stats=stats, summary=summary)
    except KeyboardInterrupt:
        print("\n\nMonitor stopped.", file=sys.stderr)
        sys.exit(0)

if __name__ == "__main__":
    main()
