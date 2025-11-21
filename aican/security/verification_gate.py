"""
Verification Gate System: Prevents Hallucination Pattern Recurrence

Authority: SOP v25.2 § 0 Anti-Hallucination Protocol
Purpose: Enforce 5-gate verification before claiming success

GATES:
  1. EXISTENCE: Artifact exists (file/object in filesystem)
  2. IMPORT:    Code can be loaded (Python import works)
  3. CONFIG:    Setup is complete (environment/credentials)
  4. UNIT:      Isolated functionality works (real test data)
  5. INTEGRATN: Business objective achieved (customer visible)

Key Principle: All gates must pass sequentially. NO SKIPPING to success claims.
"""

from enum import Enum
from typing import Set, List, Optional
from datetime import datetime


class GateStatus(Enum):
    """Status of a verification gate."""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    PASSED = "passed"
    FAILED = "failed"
    BLOCKED = "blocked"


class VerificationGate:
    """
    Enforces sequential verification before claiming success.

    Prevents the hallucination pattern:
    Configuration ≠ Verification ≠ Success

    Only returns True for can_claim_success() after ALL gates pass.
    """

    def __init__(self):
        """Initialize verification gate system."""
        self.gates_passed: Set[int] = set()
        self.gates_failed: Set[int] = set()
        self.gates_blocked: Set[int] = set()
        self.gates_required: Set[int] = {1, 2, 3, 4, 5}
        self.max_gate_passed: int = 0
        self.start_time: datetime = datetime.now()
        self.completion_time: Optional[datetime] = None

        # Error tracking
        self.error_log: List[dict] = []

    def get_gate_status(self, gate_number: int) -> GateStatus:
        """Get current status of a gate."""
        if gate_number in self.gates_passed:
            return GateStatus.PASSED
        elif gate_number in self.gates_failed:
            return GateStatus.FAILED
        elif gate_number in self.gates_blocked:
            return GateStatus.BLOCKED
        else:
            return GateStatus.NOT_STARTED

    def pass_gate(self, gate_number: int, description: str = "") -> bool:
        """
        Record that a gate has passed.

        Args:
            gate_number: Gate to pass (1-5)
            description: Optional description of what passed

        Returns:
            True if gate can be passed, False if prerequisites not met
        """
        if gate_number < 1 or gate_number > 5:
            raise ValueError(f"Invalid gate number: {gate_number}")

        # Check if previous gates passed (sequential requirement)
        if gate_number > 1 and (gate_number - 1) not in self.gates_passed:
            self.error_log.append({
                "timestamp": datetime.now(),
                "error": f"Cannot pass gate {gate_number}: gate {gate_number - 1} not passed",
                "gate": gate_number
            })
            return False

        # Record passage
        self.gates_passed.add(gate_number)
        self.gates_failed.discard(gate_number)
        self.gates_blocked.discard(gate_number)
        self.max_gate_passed = max(self.max_gate_passed, gate_number)

        return True

    def fail_gate(self, gate_number: int, error: str) -> bool:
        """
        Record that a gate has failed.

        Args:
            gate_number: Gate that failed
            error: Error description

        Returns:
            False (always fails)
        """
        if gate_number < 1 or gate_number > 5:
            raise ValueError(f"Invalid gate number: {gate_number}")

        self.gates_failed.add(gate_number)
        self.gates_passed.discard(gate_number)

        self.error_log.append({
            "timestamp": datetime.now(),
            "error": error,
            "gate": gate_number
        })

        return False

    def block_gate(self, gate_number: int, reason: str) -> None:
        """
        Block a gate (e.g., requires manual intervention).

        Args:
            gate_number: Gate to block
            reason: Reason for blocking
        """
        if gate_number < 1 or gate_number > 5:
            raise ValueError(f"Invalid gate number: {gate_number}")

        self.gates_blocked.add(gate_number)

        self.error_log.append({
            "timestamp": datetime.now(),
            "blocked": reason,
            "gate": gate_number
        })

    def can_claim_success(self) -> bool:
        """
        Check if all gates have passed.

        CRITICAL: Only return True if ALL gates (1-5) are in gates_passed.
        This prevents claiming success without full verification.

        Returns:
            True only if all gates have passed
        """
        # MUST have all 5 gates passed
        return self.gates_passed == self.gates_required

    def get_status_summary(self) -> dict:
        """
        Get current verification status summary.

        Returns:
            Dict with gate statuses and readiness assessment
        """
        return {
            "gates_passed": len(self.gates_passed),
            "gates_failed": len(self.gates_failed),
            "gates_blocked": len(self.gates_blocked),
            "gates_required": len(self.gates_required),
            "passed_gates": sorted(list(self.gates_passed)),
            "failed_gates": sorted(list(self.gates_failed)),
            "blocked_gates": sorted(list(self.gates_blocked)),
            "all_gates_passed": self.can_claim_success(),
            "max_gate_reached": self.max_gate_passed,
            "errors": self.error_log,
            "started": self.start_time.isoformat(),
            "completed": self.completion_time.isoformat() if self.completion_time else None
        }

    def allow_status_claim(self, gate_number: int) -> bool:
        """
        Check if status update is allowed at current gate level.

        Prevents claiming success before gates are passed.

        Args:
            gate_number: Level of claim being made

        Returns:
            True if claim is allowed at current verification level
        """
        return gate_number <= self.max_gate_passed

    def get_readiness_message(self) -> str:
        """
        Get human-readable readiness message based on current state.

        Returns:
            String describing current verification status
        """
        if self.can_claim_success():
            return "✅ ALL GATES PASSED - SYSTEM READY FOR PRODUCTION"

        elif 4 in self.gates_passed:
            return "⚠️ Gates 1-4 passed. Gate 5 (customer verification) required."

        elif 3 in self.gates_passed:
            return (
                "⚠️ Gates 1-3 passed (infrastructure ready). "
                "Gates 4-5 (functional tests) required before execution."
            )

        elif 2 in self.gates_passed:
            return "⚠️ Gates 1-2 passed. Gate 3 (configuration) required."

        elif 1 in self.gates_passed:
            return "⚠️ Gate 1 passed (artifacts exist). Gate 2 (imports) required."

        else:
            return "❌ No gates passed. Run verification from Gate 1."


# SINGLETON INSTANCE
_verifier: Optional[VerificationGate] = None


def get_verifier() -> VerificationGate:
    """Get or create the global verification gate instance."""
    global _verifier
    if _verifier is None:
        _verifier = VerificationGate()
    return _verifier


def reset_verifier() -> None:
    """Reset the verification gate (for testing)."""
    global _verifier
    _verifier = VerificationGate()
