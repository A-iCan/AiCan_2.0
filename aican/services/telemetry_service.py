#!/usr/bin/env python3
"""
Telemetry Service.
Captures operational metrics for empirical validation (Hypothesis-Driven Scientific Method).
"""
import logging
import json
from datetime import datetime
import os

logging.basicConfig(level=logging.INFO, format='[AVE-TelemetryService] %(message)s')

class TelemetryService:
    def __init__(self, output_path=None):
        if output_path is None:
             # Default path relative to the likely project root
            self.output_path = os.path.join(os.getcwd(), "DevAge/bus/telemetry.jsonl")
        else:
            self.output_path = output_path
        
        logging.info(f"Telemetry Service Initialized. Output: {self.output_path}")

    def log_event(self, event_type, metrics, metadata=None):
        """
        Logs a telemetry event to the append-only log file.
        """
        timestamp = datetime.utcnow().isoformat() + "Z"
        event = {
            "timestamp": timestamp,
            "event_type": event_type,
            "metrics": metrics,
            "metadata": metadata or {}
        }
        
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
            # Append-only logging for durability
            with open(self.output_path, 'a') as f:
                f.write(json.dumps(event) + "\n")
        except IOError as e:
            logging.error(f"Failed to write telemetry event: {e} (Path: {self.output_path})")

if __name__ == "__main__":
    ts = TelemetryService()
    ts.log_event("service_startup", {"status": 1}, {"service_name": "TelemetryService"})
    print("Sample telemetry event logged.")

