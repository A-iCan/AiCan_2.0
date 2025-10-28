#!/usr/bin/env python3
"""
Prometheus metrics exporter for the Bridge verifier.

Usage:
  pip install prometheus_client
  python3 DevAge/bus/metrics_exporter.py --port 9091

Integration:
  - Import this module in verify_signature.py (or run as sidecar and call local socket).
  - Example usage in verify_envelope(): metrics.record_success() / metrics.record_signature_mismatch()
"""
from prometheus_client import Counter, Gauge, start_http_server
import argparse
import time

verify_verified_total = Counter("verify_verified_total", "Number of successfully verified envelopes")
verify_signature_mismatch_total = Counter("verify_signature_mismatch_total", "Number of signature mismatches")
verify_replay_detected_total = Counter("verify_replay_detected_total", "Number of detected replays")
verify_timestamp_fail_total = Counter("verify_timestamp_fail_total", "Number of timestamp freshness failures")
verify_last_success_timestamp = Gauge("verify_last_success_timestamp", "Unix timestamp of last successful verification")

def record_success():
    verify_verified_total.inc()
    verify_last_success_timestamp.set(time.time())

def record_signature_mismatch():
    verify_signature_mismatch_total.inc()

def record_replay_detected():
    verify_replay_detected_total.inc()

def record_timestamp_fail():
    verify_timestamp_fail_total.inc()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=9091)
    args = parser.parse_args()

    start_http_server(args.port)
    print(f"Metrics server running on :{args.port}")
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        print("Shutting down metrics exporter")

if __name__ == "__main__":
    main()

