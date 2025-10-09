#!/usr/bin/env python3
"""
ADSM Compliance Checker - Research-First Enforcement
Validates that CC follows Agent-Driven Scientific Method before decisions
"""

import json
from pathlib import Path
from datetime import datetime, timezone

class ADSMComplianceChecker:
    """
    Enforces research-first protocol per CLAUDE.md:
    - Research before decisions
    - Evidence before agreement
    - Hypothesis before execution
    """

    def __init__(self):
        self.root = Path.home() / "DevAge"
        self.compliance_log = self.root / "s23g" / "logs" / "adsm_compliance.jsonl"
        self.compliance_log.parent.mkdir(parents=True, exist_ok=True)

    def validate_decision(self, decision_type: str, context: dict) -> dict:
        """
        Validate decision follows ADSM protocol

        Args:
            decision_type: Type of decision (integration, architecture, protocol_change, etc.)
            context: Context including evidence, research, hypothesis

        Returns:
            dict with validation result
        """
        timestamp = datetime.now(timezone.utc).isoformat()

        # Check for required ADSM components
        has_research = context.get("research_performed", False)
        has_evidence = context.get("evidence_files", []) or context.get("evidence", None)
        has_hypothesis = context.get("hypothesis", None)

        # Decision-specific validation
        if decision_type == "integration":
            # Integration decisions require research on SOLID compliance
            required = ["research_performed", "solid_compliance_check", "evidence"]
            missing = [r for r in required if not context.get(r)]

            if missing:
                result = {
                    "allowed": False,
                    "reason": f"Integration requires ADSM: missing {missing}",
                    "required_action": "Perform research on SOLID implications before integrating"
                }
            else:
                result = {"allowed": True, "reason": "ADSM compliant - research and evidence present"}

        elif decision_type == "protocol_change":
            # Protocol changes require hypothesis and testing
            required = ["hypothesis", "research_performed", "user_approval"]
            missing = [r for r in required if not context.get(r)]

            if missing:
                result = {
                    "allowed": False,
                    "reason": f"Protocol change requires ADSM + user approval: missing {missing}",
                    "required_action": "Create hypothesis, research implications, get user approval"
                }
            else:
                result = {"allowed": True, "reason": "ADSM compliant - hypothesis and approval present"}

        elif decision_type == "agreement":
            # Immediate agreement without research violates ADSM
            if not has_research and not has_evidence:
                result = {
                    "allowed": False,
                    "reason": "Agreement without research violates ADSM research-first mandate",
                    "required_action": "Research implications before agreeing (use Read/Grep or Task tool for research agent)"
                }
            else:
                result = {"allowed": True, "reason": "ADSM compliant - research performed before agreement"}

        else:
            # Default: require research or evidence
            if not has_research and not has_evidence:
                result = {
                    "allowed": False,
                    "reason": "Decision requires research or evidence (ADSM mandate)",
                    "required_action": "Gather evidence or perform research before deciding"
                }
            else:
                result = {"allowed": True, "reason": "ADSM compliant - evidence present"}

        # Log compliance check
        log_entry = {
            "timestamp": timestamp,
            "decision_type": decision_type,
            "context": context,
            "result": result
        }

        with open(self.compliance_log, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')

        return result

    def check_before_action(self, action: str, context: dict = None) -> bool:
        """
        Pre-action ADSM compliance check

        Args:
            action: Action about to be taken
            context: Action context

        Returns:
            bool: True if compliant, False if violation
        """
        context = context or {}

        # Map actions to decision types
        action_map = {
            "integrate": "integration",
            "agree": "agreement",
            "update_protocol": "protocol_change",
            "architectural_change": "protocol_change",
            "system_change": "protocol_change"
        }

        decision_type = action_map.get(action, "default")
        result = self.validate_decision(decision_type, context)

        return result["allowed"]

    def get_recent_violations(self, limit: int = 10) -> list:
        """Get recent ADSM violations for analysis"""
        violations = []

        if not self.compliance_log.exists():
            return violations

        with open(self.compliance_log) as f:
            for line in f:
                entry = json.loads(line)
                if not entry["result"]["allowed"]:
                    violations.append(entry)

        return violations[-limit:]

if __name__ == "__main__":
    # Example usage
    checker = ADSMComplianceChecker()

    # Test: Integration without research (violation from session)
    result1 = checker.validate_decision("integration", {
        "proposal": "Integrate hook_monitor into system_performance_agent",
        "research_performed": False,
        "evidence": None
    })
    print(f"Integration without research: {result1}")

    # Test: Integration with research (compliant)
    result2 = checker.validate_decision("integration", {
        "proposal": "Keep hook_monitor separate",
        "research_performed": True,
        "solid_compliance_check": True,
        "evidence": "Different scopes - SOLID violation to merge"
    })
    print(f"Integration with research: {result2}")

    # Test: Agreement without research (violation)
    result3 = checker.validate_decision("agreement", {
        "user_request": "Should X be integrated?",
        "cc_response": "Yes, I agree",
        "research_performed": False
    })
    print(f"Agreement without research: {result3}")
