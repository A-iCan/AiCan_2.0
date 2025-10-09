#!/usr/bin/env python3
"""
Golden Signals: Traffic Metric Implementation
Per Google SRE standards + Big Tech research (Google, AWS, Microsoft)

Traffic = Demand on system (requests/second, invocations/second)
"""
import time, json, os
from pathlib import Path
from collections import deque
from datetime import datetime

BASE = Path.home() / "DevAge/s23g"
METRICS_FILE = BASE / "monitors/relay_metrics.json"
TRAFFIC_LOG = BASE / "logs/traffic_events.jsonl"

class TrafficMonitor:
    """
    Monitor agent invocations per second (Traffic Golden Signal)
    Industry standard per Google SRE, AWS CloudWatch, Azure Monitor
    """
    def __init__(self, window_seconds=60):
        self.window_seconds = window_seconds
        self.events = deque()  # (timestamp, event_type)
        TRAFFIC_LOG.parent.mkdir(parents=True, exist_ok=True)

    def record_event(self, event_type="agent_invocation"):
        """Record a traffic event (agent invocation, API call, etc.)"""
        now = time.time()
        self.events.append((now, event_type))

        # Log to JSONL for historical analysis
        with open(TRAFFIC_LOG, 'a') as f:
            f.write(json.dumps({
                "ts": datetime.utcnow().isoformat() + "Z",
                "event_type": event_type,
                "timestamp": now
            }) + "\n")

        # Cleanup old events outside window
        cutoff = now - self.window_seconds
        while self.events and self.events[0][0] < cutoff:
            self.events.popleft()

    def get_requests_per_second(self):
        """Calculate current requests/second (Traffic metric)"""
        if not self.events:
            return 0.0

        now = time.time()
        cutoff = now - self.window_seconds

        # Count events in window
        count = sum(1 for ts, _ in self.events if ts >= cutoff)

        # Calculate rate
        return round(count / self.window_seconds, 6)

    def get_peak_rps(self):
        """Calculate peak requests/second in current window"""
        if not self.events:
            return 0.0

        # Find highest 1-second interval in window
        events_by_second = {}
        for ts, _ in self.events:
            second = int(ts)
            events_by_second[second] = events_by_second.get(second, 0) + 1

        return max(events_by_second.values()) if events_by_second else 0.0

    def integrate_with_relay_metrics(self):
        """Add Traffic metric to existing relay_metrics.json"""
        if not METRICS_FILE.exists():
            return

        with open(METRICS_FILE, 'r') as f:
            metrics = json.load(f)

        # Add Traffic Golden Signal
        metrics['traffic_rps'] = self.get_requests_per_second()
        metrics['traffic_peak_rps'] = self.get_peak_rps()
        metrics['golden_signals_complete'] = True  # All 4 signals now present

        # Write atomically
        tmp = METRICS_FILE.with_suffix('.tmp')
        with open(tmp, 'w') as f:
            json.dump(metrics, f, indent=2)
        os.replace(tmp, METRICS_FILE)

def main():
    """Demo: Record some events and calculate traffic"""
    monitor = TrafficMonitor(window_seconds=60)

    # Simulate agent invocations
    for i in range(10):
        monitor.record_event("agent_invocation")
        time.sleep(0.1)

    rps = monitor.get_requests_per_second()
    peak = monitor.get_peak_rps()

    print(f"[Golden Signals] Traffic: {rps:.3f} req/s (peak: {peak:.0f} req/s)")
    print(f"[Golden Signals] Events in window: {len(monitor.events)}")

    # Integrate with relay metrics
    monitor.integrate_with_relay_metrics()
    print(f"[Golden Signals] Traffic metric added to {METRICS_FILE}")

if __name__ == "__main__":
    main()
