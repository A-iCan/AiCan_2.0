#!/usr/bin/env python3
"""
MergeProof Gate Orchestrator

Orchestrates all three gates (EV, Science, Audit) for PR merge decisions.
Implements CI/CD integration for GitHub PR automation.
"""

import sys
import json
import subprocess
from pathlib import Path
from typing import Tuple, Dict

class MergeProofGateOrchestrator:
    """Orchestrates MergeProof triple-gate system"""

    def __init__(self, config_path: str = "DevAge/governance/promotion_gate_config.yaml"):
        self.config_path = Path(config_path)
        self.gates_passed = {}

    def run_ev_gate(self, experiment_id: str, required_level: int) -> Tuple[bool, Dict]:
        """Run Evidence Gate"""
        result = subprocess.run(
            ["python3", "scripts/mergeproof_ev_gate.py", str(required_level)],
            capture_output=True,
            text=True
        )

        passed = result.returncode == 0
        self.gates_passed["EV"] = passed

        return passed, {
            "gate": "EV",
            "passed": passed,
            "required_level": required_level
        }

    def run_science_gate(self, experiment_id: str, metrics: Dict) -> Tuple[bool, Dict]:
        """Run Science Gate"""
        metrics_json = json.dumps(metrics)
        result = subprocess.run(
            ["python3", "scripts/mergeproof_science_gate.py", metrics_json],
            capture_output=True,
            text=True
        )

        passed = result.returncode == 0
        self.gates_passed["Science"] = passed

        return passed, {
            "gate": "Science",
            "passed": passed,
            "metrics_provided": list(metrics.keys())
        }

    def run_audit_gate(self, experiment_id: str, checks: Dict) -> Tuple[bool, Dict]:
        """Run Audit Gate (compliance checks)"""
        required_checks = {
            "no_hardcoded_values": checks.get("no_hardcoded_values", False),
            "no_mock_data": checks.get("no_mock_data", False),
            "no_secrets_in_code": checks.get("no_secrets_in_code", False),
            "has_docstrings": checks.get("has_docstrings", False),
            "follows_sop_v25_2": checks.get("follows_sop_v25_2", False)
        }

        all_passed = all(required_checks.values())
        self.gates_passed["Audit"] = all_passed

        return all_passed, {
            "gate": "Audit",
            "passed": all_passed,
            "checks": required_checks
        }

    def evaluate_all_gates(
        self,
        experiment_id: str,
        required_ev_level: int,
        metrics: Dict,
        audit_checks: Dict
    ) -> Tuple[bool, Dict]:
        """Evaluate all three gates"""
        results = {
            "experiment_id": experiment_id,
            "gates": {}
        }

        # Run all gates
        ev_passed, ev_result = self.run_ev_gate(experiment_id, required_ev_level)
        results["gates"]["EV"] = ev_result

        science_passed, science_result = self.run_science_gate(experiment_id, metrics)
        results["gates"]["Science"] = science_result

        audit_passed, audit_result = self.run_audit_gate(experiment_id, audit_checks)
        results["gates"]["Audit"] = audit_result

        # All gates must pass
        all_passed = ev_passed and science_passed and audit_passed
        results["all_gates_passed"] = all_passed
        results["decision"] = "APPROVE_MERGE" if all_passed else "BLOCK_MERGE"

        return all_passed, results

    def generate_merge_decision(self, results: Dict) -> str:
        """Generate PR comment with merge decision"""
        if results["all_gates_passed"]:
            return f"""
✅ **MergeProof Triple-Gate Analysis: APPROVED**

All three gates have passed for experiment `{results["experiment_id"]}`:

- ✅ **EV Gate (Evidence):** Level requirements met
- ✅ **Science Gate (Statistical):** Significance + improvement validated
- ✅ **Audit Gate (Compliance):** All checks passed

This PR is approved for merge per SOP v25.2 governance protocol.
"""
        else:
            failed_gates = [g for g, r in results["gates"].items() if not r["passed"]]
            return f"""
❌ **MergeProof Triple-Gate Analysis: BLOCKED**

One or more gates have failed for experiment `{results["experiment_id"]}`:

**Failed Gates:** {", ".join(failed_gates)}

This PR cannot be merged without resolving failing gates.
Please review gate details and address blockers.
"""


def main():
    """CLI interface"""
    if len(sys.argv) < 2:
        print("Usage: python3 mergeproof_gate_orchestrator.py <experiment_id> <config_json>")
        print()
        print("Config JSON format:")
        config_example = {
            "required_ev_level": 3,
            "metrics": {
                "p_value": 0.03,
                "sample_size": 50,
                "improvement_percent": 16.98,
                "regression_rate": 0.0
            },
            "audit_checks": {
                "no_hardcoded_values": True,
                "no_mock_data": True,
                "no_secrets_in_code": True,
                "has_docstrings": True,
                "follows_sop_v25_2": True
            }
        }
        print(json.dumps(config_example, indent=2))
        return 1

    try:
        experiment_id = sys.argv[1]
        config_json = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}

        orchestrator = MergeProofGateOrchestrator()

        all_passed, results = orchestrator.evaluate_all_gates(
            experiment_id=experiment_id,
            required_ev_level=config_json.get("required_ev_level", 3),
            metrics=config_json.get("metrics", {}),
            audit_checks=config_json.get("audit_checks", {})
        )

        # Print results
        print("=" * 70)
        print("MERGEPROOF TRIPLE-GATE EVALUATION")
        print("=" * 70)
        print()
        print(json.dumps(results, indent=2))
        print()
        print(orchestrator.generate_merge_decision(results))

        return 0 if all_passed else 1

    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON config: {e}")
        return 1
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
