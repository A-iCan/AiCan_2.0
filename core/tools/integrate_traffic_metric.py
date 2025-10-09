#!/usr/bin/env python3
"""
Integrate Traffic Golden Signal into Production Relay Monitoring

Per H₀M OUTCOME_LOCK_H0M_TRAFFIC_1759774557.json: APPROVED
- Traffic monitoring validated with zero regression
- Adds spike detection capability
- All gates passed: latency < 60ms, error < 0.5%, CPU < 1.2

This script integrates Traffic metric into relay_metrics.json schema.
"""
import sys, json, time
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))
from golden_signals_traffic import TrafficMonitor
from safety.atomic_json import atomic_write, atomic_read

BASE = Path.home() / "DevAge/s23g"
METRICS_FILE = BASE / "monitors/relay_metrics.json"
INTEGRATION_LOG = BASE / "logs/traffic_integration.jsonl"

# Global traffic monitor instance
traffic_monitor = None

def initialize_traffic_monitoring():
    """Initialize global Traffic monitor with 60-second window"""
    global traffic_monitor
    traffic_monitor = TrafficMonitor(window_seconds=60)

    # Log initialization
    INTEGRATION_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(INTEGRATION_LOG, 'a') as f:
        f.write(json.dumps({
            "ts": datetime.utcnow().isoformat() + "Z",
            "event": "traffic_monitor_initialized",
            "window_seconds": 60,
            "h0m_experiment": "OUTCOME_LOCK_H0M_TRAFFIC_1759774557",
            "decision": "APPROVED"
        }) + "\n")

    return traffic_monitor

def record_agent_invocation(agent_name=None):
    """Record agent invocation for Traffic metric"""
    global traffic_monitor
    if traffic_monitor is None:
        traffic_monitor = initialize_traffic_monitoring()

    event_type = f"agent_{agent_name}" if agent_name else "agent_invocation"
    traffic_monitor.record_event(event_type)

def update_relay_metrics_with_traffic():
    """Add Traffic metrics to relay_metrics.json (production integration)"""
    global traffic_monitor
    if traffic_monitor is None:
        traffic_monitor = initialize_traffic_monitoring()

    # Read current metrics
    if not METRICS_FILE.exists():
        print(f"[Traffic] Warning: {METRICS_FILE} not found, skipping integration")
        return False

    metrics = atomic_read(str(METRICS_FILE))

    # Add Traffic Golden Signal metrics
    metrics['traffic_rps'] = traffic_monitor.get_requests_per_second()
    metrics['traffic_peak_rps'] = traffic_monitor.get_peak_rps()
    metrics['golden_signals_complete'] = True  # All 4 signals now present (L,T,E,S)

    # Write atomically
    atomic_write(str(METRICS_FILE), metrics)

    # Log integration
    with open(INTEGRATION_LOG, 'a') as f:
        f.write(json.dumps({
            "ts": datetime.utcnow().isoformat() + "Z",
            "event": "traffic_metrics_integrated",
            "traffic_rps": metrics['traffic_rps'],
            "traffic_peak_rps": metrics['traffic_peak_rps'],
            "existing_latency": metrics.get('latency_p95_ms'),
            "existing_errors": metrics.get('error_rate'),
            "existing_saturation": metrics.get('saturation_cpu')
        }) + "\n")

    return True

def demo_integration():
    """Demo: Record some events and integrate Traffic metrics"""
    print("[Traffic Integration] Initializing Traffic monitor...")
    initialize_traffic_monitoring()

    print("[Traffic Integration] Simulating 20 agent invocations...")
    for i in range(20):
        record_agent_invocation(f"test_agent_{i % 3}")
        time.sleep(0.05)

    print("[Traffic Integration] Current Traffic metrics:")
    print(f"  RPS: {traffic_monitor.get_requests_per_second():.3f}")
    print(f"  Peak RPS: {traffic_monitor.get_peak_rps():.0f}")

    print(f"\n[Traffic Integration] Integrating into {METRICS_FILE}...")
    success = update_relay_metrics_with_traffic()

    if success:
        updated = atomic_read(str(METRICS_FILE))
        print(f"[Traffic Integration] ✅ Success!")
        print(f"  Golden Signals Complete: {updated.get('golden_signals_complete')}")
        print(f"  Traffic RPS: {updated.get('traffic_rps')}")
        print(f"  Traffic Peak RPS: {updated.get('traffic_peak_rps')}")
        print(f"\n[Traffic Integration] Integration log: {INTEGRATION_LOG}")
    else:
        print(f"[Traffic Integration] ❌ Integration failed")

    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(demo_integration())
