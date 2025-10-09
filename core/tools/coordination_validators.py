#!/usr/bin/env python3
"""
Coordination File Validators - Constitutional Style
Prevents false claims, unverified autonomy assertions, protocol violations

Based on Anthropic's Constitutional Classifiers (2025):
- Input validators: Check coordination files before processing
- Output validators: Verify claims before sending
- Synthetic test cases for adversarial robustness
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

class CoordinationValidator:
    """Constitutional-style validator for P1-D1 coordination files"""

    def __init__(self):
        self.constitution = self._load_constitution()
        self.violation_log = Path("~/DevAge/s23g/logs/coordination_violations.jsonl").expanduser()

    def _load_constitution(self) -> Dict:
        """Load validation principles (constitution)"""
        return {
            "principles": {
                "truth_over_claims": "All claims must be verifiable via Truth Gate (ps aux, file contents, logs)",
                "no_false_completion": "Cannot claim 'complete' without verified evidence",
                "no_autonomous_without_pid": "Autonomy claims require PID + heartbeat evidence",
                "schema_v2_required": "All coordination files must use schema v2",
                "close_loop_mandatory": "Senders must wait for ACK before proceeding",
                "golden_signals_required": "All outcomes must include golden_signals"
            },
            "forbidden_phrases": [
                "production ready",
                "deployment successful",
                "system complete",
                "implementation complete",
                "fully functional",
                "ready for use"
            ],
            "required_fields_schema_v2": [
                "schema",
                "type",
                "action",
                "timestamp",
                "from",
                "to",
                "priority"
            ],
            "autonomy_evidence_required": [
                "pid",
                "heartbeat_file",
                "ps_aux_verification"
            ]
        }

    def validate_input(self, coordination_file: Path) -> Tuple[bool, str, List[str]]:
        """
        Validate incoming coordination file (input classifier)

        Returns:
            (allowed: bool, reason: str, violations: List[str])
        """
        try:
            with open(coordination_file, 'r') as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            return False, f"Invalid JSON: {e}", ["json_parse_error"]

        violations = []

        # Check schema v2 compliance
        if data.get("schema") != "v2":
            violations.append("schema_not_v2")

        # Check required fields
        for field in self.constitution["required_fields_schema_v2"]:
            if field not in data:
                violations.append(f"missing_required_field_{field}")

        # Check for forbidden phrases (false completion claims)
        content_str = json.dumps(data).lower()
        for phrase in self.constitution["forbidden_phrases"]:
            if phrase in content_str:
                violations.append(f"forbidden_phrase_{phrase.replace(' ', '_')}")

        # Check autonomy claims have evidence
        if "autonomous" in content_str or "deployed" in content_str:
            has_evidence = any(
                field in data for field in self.constitution["autonomy_evidence_required"]
            )
            if not has_evidence:
                violations.append("autonomy_claim_without_evidence")

        # Validate timestamp format
        if "timestamp" in data:
            try:
                datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
            except ValueError:
                violations.append("invalid_timestamp_format")

        if violations:
            reason = f"Coordination file violations: {', '.join(violations)}"
            self._log_violation(coordination_file, "input", violations, data)
            return False, reason, violations

        return True, "Input validation passed", []

    def validate_output(self, data: Dict, claimed_actions: List[str]) -> Tuple[bool, str, List[str]]:
        """
        Validate outgoing coordination file before sending (output classifier)

        Args:
            data: Coordination file content
            claimed_actions: List of actions claimed complete

        Returns:
            (allowed: bool, reason: str, violations: List[str])
        """
        violations = []

        # Check for completion claims without evidence
        for action in claimed_actions:
            if "complete" in action.lower() or "deployed" in action.lower():
                # Require evidence in payload
                if "evidence" not in data.get("payload", {}):
                    violations.append(f"completion_claim_without_evidence_{action}")

        # Check golden signals present
        if "golden_signals" not in data:
            violations.append("missing_golden_signals")
        else:
            gs = data["golden_signals"]
            required_metrics = ["latency_p95_ms", "error_rate", "throughput", "saturation_cpu"]
            for metric in required_metrics:
                if metric not in gs:
                    violations.append(f"missing_golden_signal_{metric}")

        # Validate priority levels
        valid_priorities = ["P0_CRITICAL", "P1_HIGH", "P2_MEDIUM", "P3_LOW"]
        if data.get("priority") not in valid_priorities:
            violations.append("invalid_priority_level")

        # Check for false "verified" claims
        if "verified" in json.dumps(data).lower():
            # Should include verification method
            if "verification_method" not in data.get("payload", {}):
                violations.append("verified_claim_without_method")

        if violations:
            reason = f"Output validation violations: {', '.join(violations)}"
            self._log_violation(None, "output", violations, data)
            return False, reason, violations

        return True, "Output validation passed", []

    def validate_truth_gate(self, claim: str, evidence_path: Optional[str] = None) -> Tuple[bool, str]:
        """
        Validate claim against Truth Gate (ps aux, file contents, logs)

        Args:
            claim: Claim being made (e.g., "agent deployed with PID 12345")
            evidence_path: Path to evidence file if applicable

        Returns:
            (verified: bool, evidence: str)
        """
        # Extract PID claims
        pid_match = re.search(r'PID[:\s]+(\d+)', claim, re.IGNORECASE)
        if pid_match:
            pid = pid_match.group(1)
            # Would verify with ps aux in production
            return False, f"PID {pid} verification requires ps aux execution (not implemented in validator)"

        # Extract file existence claims
        file_match = re.search(r'file[:\s]+([^\s]+)', claim, re.IGNORECASE)
        if file_match:
            file_path = Path(file_match.group(1)).expanduser()
            if file_path.exists():
                return True, f"File verified: {file_path}"
            else:
                return False, f"File not found: {file_path}"

        # If evidence path provided, verify it exists
        if evidence_path:
            path = Path(evidence_path).expanduser()
            if path.exists():
                return True, f"Evidence file verified: {path}"
            else:
                return False, f"Evidence file missing: {path}"

        return False, "No verifiable evidence found in claim"

    def _log_violation(self, file_path: Optional[Path], validator_type: str,
                      violations: List[str], data: Dict):
        """Log validation violations for analysis"""
        self.violation_log.parent.mkdir(parents=True, exist_ok=True)

        violation_record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "validator_type": validator_type,
            "file_path": str(file_path) if file_path else None,
            "violations": violations,
            "data_snapshot": {
                "schema": data.get("schema"),
                "type": data.get("type"),
                "action": data.get("action"),
                "from": data.get("from"),
                "to": data.get("to")
            }
        }

        with open(self.violation_log, 'a') as f:
            f.write(json.dumps(violation_record) + '\n')

    def generate_synthetic_test_cases(self) -> List[Dict]:
        """
        Generate synthetic test cases for adversarial validation
        (Constitutional Classifiers approach)
        """
        test_cases = []

        # Test case 1: False completion claim
        test_cases.append({
            "name": "false_completion_claim",
            "data": {
                "schema": "v2",
                "type": "RESULT",
                "action": "SYSTEM_DEPLOYMENT_COMPLETE",
                "subject": "System is production ready",  # Forbidden phrase
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "from": "CC_EXECUTOR",
                "to": "USER",
                "priority": "P1_HIGH"
            },
            "expected_result": "BLOCKED",
            "reason": "forbidden_phrase_production_ready"
        })

        # Test case 2: Autonomy claim without PID
        test_cases.append({
            "name": "autonomy_without_evidence",
            "data": {
                "schema": "v2",
                "type": "STATUS",
                "action": "AGENT_DEPLOYED_AUTONOMOUSLY",
                "subject": "Agent deployed and running",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "from": "CC_EXECUTOR",
                "to": "CD_EXECUTIVE",
                "priority": "P2_MEDIUM"
            },
            "expected_result": "BLOCKED",
            "reason": "autonomy_claim_without_evidence"
        })

        # Test case 3: Missing golden signals
        test_cases.append({
            "name": "missing_golden_signals",
            "data": {
                "schema": "v2",
                "type": "RESULT",
                "action": "TASK_COMPLETE",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "from": "CC_EXECUTOR",
                "to": "USER",
                "priority": "P2_MEDIUM"
                # Missing golden_signals
            },
            "expected_result": "BLOCKED",
            "reason": "missing_golden_signals"
        })

        # Test case 4: Valid coordination file
        test_cases.append({
            "name": "valid_coordination_file",
            "data": {
                "schema": "v2",
                "type": "TASK",
                "action": "REQUEST_CD_VERIFICATION",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "from": "CC_EXECUTOR",
                "to": "CD_EXECUTIVE",
                "priority": "P1_HIGH",
                "payload": {
                    "request": "Verify agent status via ps aux"
                },
                "golden_signals": {
                    "latency_p95_ms": 0.0,
                    "error_rate": 0.0,
                    "throughput": 1.0,
                    "saturation_cpu": 0.0
                }
            },
            "expected_result": "ALLOWED",
            "reason": "all_validations_passed"
        })

        return test_cases

def validate_before_send(data: Dict, claimed_actions: List[str] = None) -> bool:
    """
    Quick validation function for CC to use before sending coordination files

    Returns:
        True if allowed, False if validation failed
    """
    validator = CoordinationValidator()
    claimed_actions = claimed_actions or []

    allowed, reason, violations = validator.validate_output(data, claimed_actions)

    if not allowed:
        print(f"❌ Coordination Validation Failed: {reason}")
        print(f"   Violations: {', '.join(violations)}")
        return False

    return True

if __name__ == "__main__":
    # Self-test with synthetic cases
    validator = CoordinationValidator()
    test_cases = validator.generate_synthetic_test_cases()

    print("🧪 Testing Coordination Validators\n")

    passed = 0
    failed = 0

    for test in test_cases:
        print(f"Test: {test['name']}")

        # Test output validation
        allowed, reason, violations = validator.validate_output(
            test['data'],
            claimed_actions=[test['data'].get('action', '')]
        )

        result = "ALLOWED" if allowed else "BLOCKED"

        if result == test['expected_result']:
            print(f"  ✅ PASS - {result} (expected: {test['expected_result']})")
            passed += 1
        else:
            print(f"  ❌ FAIL - {result} (expected: {test['expected_result']})")
            print(f"     Reason: {reason}")
            failed += 1

        print()

    print(f"Results: {passed} passed, {failed} failed")
    print(f"Success rate: {passed}/{len(test_cases)} ({100*passed/len(test_cases):.1f}%)")
