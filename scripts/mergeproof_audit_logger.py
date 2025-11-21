#!/usr/bin/env python3
"""
MergeProof Audit Logger

Logs all gate evaluation events to immutable audit trail.
Compliance with SOP v25.2 Anti-Hallucination Protocol.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

class MergeProofAuditLogger:
    """Audit trail for all gate evaluations"""

    def __init__(self, log_path: str = "DevAge/eval/mergeproof_audit.log"):
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log_event(self, event_type: str, data: dict) -> None:
        """Log audit event"""
        event = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "event_type": event_type,
            "data": data
        }

        with open(self.log_path, "a") as f:
            f.write(json.dumps(event) + "\n")

    def log_ev_gate(self, experiment_id: str, current_level: int, required_level: int, passed: bool) -> None:
        """Log Evidence Gate evaluation"""
        self.log_event("EV_GATE_EVALUATION", {
            "experiment_id": experiment_id,
            "current_level": current_level,
            "required_level": required_level,
            "passed": passed
        })

    def log_science_gate(self, experiment_id: str, metrics: dict, passed: bool) -> None:
        """Log Science Gate evaluation"""
        self.log_event("SCIENCE_GATE_EVALUATION", {
            "experiment_id": experiment_id,
            "metrics": metrics,
            "passed": passed
        })

    def log_audit_gate(self, experiment_id: str, checks: dict, passed: bool) -> None:
        """Log Audit Gate evaluation"""
        self.log_event("AUDIT_GATE_EVALUATION", {
            "experiment_id": experiment_id,
            "checks": checks,
            "passed": passed
        })

    def log_promotion_decision(self, experiment_id: str, all_gates_passed: bool, reason: str = None) -> None:
        """Log final promotion decision"""
        self.log_event("PROMOTION_DECISION", {
            "experiment_id": experiment_id,
            "all_gates_passed": all_gates_passed,
            "reason": reason
        })

    def log_manual_override(self, experiment_id: str, approved_by: str, reason: str) -> None:
        """Log manual override"""
        self.log_event("MANUAL_OVERRIDE", {
            "experiment_id": experiment_id,
            "approved_by": approved_by,
            "reason": reason
        })

    def get_audit_trail(self, experiment_id: str = None) -> list:
        """Retrieve audit trail"""
        if not self.log_path.exists():
            return []

        events = []
        with open(self.log_path) as f:
            for line in f:
                event = json.loads(line)
                if experiment_id is None or event.get("data", {}).get("experiment_id") == experiment_id:
                    events.append(event)

        return events

    def validate_no_hallucinations(self, experiment_id: str) -> bool:
        """Verify no hallucination patterns in audit trail"""
        audit_trail = self.get_audit_trail(experiment_id)

        hallucination_patterns = [
            "mock_data",
            "simulated",
            "test_run",
            "dry_run",
            "fictional"
        ]

        for event in audit_trail:
            event_str = json.dumps(event).lower()
            if any(pattern in event_str for pattern in hallucination_patterns):
                return False

        return True


def main():
    """CLI interface"""
    if len(sys.argv) < 2:
        print("Usage: python3 mergeproof_audit_logger.py <command> [args]")
        print()
        print("Commands:")
        print("  log-ev <exp_id> <current> <required> <passed>")
        print("  log-science <exp_id> <json_metrics> <passed>")
        print("  log-audit <exp_id> <json_checks> <passed>")
        print("  log-decision <exp_id> <all_passed>")
        print("  get-trail <exp_id>")
        print("  validate <exp_id>")
        return 1

    logger = MergeProofAuditLogger()
    command = sys.argv[1]

    try:
        if command == "log-ev" and len(sys.argv) >= 6:
            logger.log_ev_gate(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5].lower() == "true")
            print(f"✅ Logged EV gate for {sys.argv[2]}")

        elif command == "log-science" and len(sys.argv) >= 5:
            metrics = json.loads(sys.argv[3])
            logger.log_science_gate(sys.argv[2], metrics, sys.argv[4].lower() == "true")
            print(f"✅ Logged Science gate for {sys.argv[2]}")

        elif command == "log-audit" and len(sys.argv) >= 5:
            checks = json.loads(sys.argv[3])
            logger.log_audit_gate(sys.argv[2], checks, sys.argv[4].lower() == "true")
            print(f"✅ Logged Audit gate for {sys.argv[2]}")

        elif command == "log-decision" and len(sys.argv) >= 4:
            logger.log_promotion_decision(sys.argv[2], sys.argv[3].lower() == "true")
            print(f"✅ Logged promotion decision for {sys.argv[2]}")

        elif command == "get-trail" and len(sys.argv) >= 3:
            trail = logger.get_audit_trail(sys.argv[2])
            print(json.dumps(trail, indent=2))

        elif command == "validate" and len(sys.argv) >= 3:
            is_valid = logger.validate_no_hallucinations(sys.argv[2])
            print(f"Audit trail valid (no hallucinations): {is_valid}")
            return 0 if is_valid else 1

        else:
            print(f"Error: Unknown command or invalid arguments: {command}")
            return 1

        return 0

    except Exception as e:
        print(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
