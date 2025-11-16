#!/usr/bin/env python3
"""
Truth Reconciliation System

Detects and investigates conflicting claims about system state.
Implements automated hypothesis generation and verification protocol.

Usage:
    python3 truth_reconciliation.py snapshot1.json snapshot2.json
    python3 truth_reconciliation.py --claim "domain models exist" --verify
"""

import json
import sys
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum


class ConflictType(Enum):
    """Types of conflicts between claims."""
    PASS_VS_FAIL = "pass_vs_fail"  # One says PASS, other says FAIL
    PRESENT_VS_ABSENT = "present_vs_absent"  # Resource exists vs doesn't exist
    VALUE_MISMATCH = "value_mismatch"  # Different values for same measurement
    TEMPORAL_CHANGE = "temporal_change"  # State changed between observations
    ENVIRONMENT_DIVERGENCE = "environment_divergence"  # Different environments tested


class HypothesisType(Enum):
    """Types of hypotheses for explaining conflicts."""
    GIT_BRANCH_DIFFERENCE = "git_branch_difference"
    GIT_COMMIT_DIFFERENCE = "git_commit_difference"
    WORKING_DIR_DIFFERENCE = "working_dir_difference"
    PYTHON_PATH_DIFFERENCE = "python_path_difference"
    TEMPORAL_STATE_CHANGE = "temporal_state_change"
    CACHE_STALENESS = "cache_staleness"
    MEASUREMENT_ERROR = "measurement_error"


@dataclass
class TruthClaim:
    """A claim about system state with evidence."""
    assertion: str  # What is being claimed
    status: str  # PASS, FAIL, UNKNOWN
    evidence: Dict[str, Any]  # Supporting evidence (command output, etc.)
    environment: Dict[str, Any]  # Environment where claim was verified
    timestamp: str  # When the claim was made
    confidence: float  # 0.0-1.0

    @classmethod
    def from_snapshot_check(cls, check: Dict[str, Any], env: Dict[str, Any]) -> "TruthClaim":
        """Create TruthClaim from a truth snapshot check."""
        return cls(
            assertion=check["check_name"],
            status=check["status"],
            evidence={
                "command": check["command"],
                "exit_code": check["exit_code"],
                "stdout": check["stdout"],
                "stderr": check["stderr"],
            },
            environment=env,
            timestamp=check["timestamp"],
            confidence=1.0 if check["status"] == "PASS" else 0.5,
        )


@dataclass
class Hypothesis:
    """A hypothesis explaining why claims conflict."""
    type: HypothesisType
    explanation: str
    test_command: str  # Command to verify this hypothesis
    probability: float  # 0.0-1.0 estimated likelihood
    test_result: Optional[str] = None  # Result after testing


@dataclass
class ConflictReport:
    """Report on conflicting claims."""
    conflict_type: ConflictType
    claim_a: TruthClaim
    claim_b: TruthClaim
    hypotheses: List[Hypothesis]
    recommended_action: str
    resolution: Optional[str] = None


class TruthReconciliationEngine:
    """Engine for detecting and resolving conflicting truth claims."""

    def __init__(self, verbose: bool = False):
        self.verbose = verbose

    def log(self, *args, **kwargs):
        if self.verbose:
            print(*args, **kwargs)

    def load_snapshot(self, snapshot_path: Path) -> Dict[str, Any]:
        """Load a truth snapshot JSON file."""
        with open(snapshot_path) as f:
            return json.load(f)

    def compare_snapshots(self, snapshot_a: Dict, snapshot_b: Dict) -> List[ConflictReport]:
        """Compare two truth snapshots and identify conflicts."""
        conflicts = []

        # Build index of checks by name for snapshot_a
        checks_a = {check["check_name"]: check for check in snapshot_a["checks"]}
        checks_b = {check["check_name"]: check for check in snapshot_b["checks"]}

        # Find checks present in both snapshots
        common_checks = set(checks_a.keys()) & set(checks_b.keys())

        for check_name in common_checks:
            check_a = checks_a[check_name]
            check_b = checks_b[check_name]

            # Skip if both have same status
            if check_a["status"] == check_b["status"]:
                continue

            # Conflict detected
            claim_a = TruthClaim.from_snapshot_check(check_a, snapshot_a["environment"])
            claim_b = TruthClaim.from_snapshot_check(check_b, snapshot_b["environment"])

            conflict = self.analyze_conflict(claim_a, claim_b)
            conflicts.append(conflict)

        return conflicts

    def analyze_conflict(self, claim_a: TruthClaim, claim_b: TruthClaim) -> ConflictReport:
        """Analyze a single conflict and generate hypotheses."""

        # Determine conflict type
        if claim_a.status == "PASS" and claim_b.status == "FAIL":
            conflict_type = ConflictType.PASS_VS_FAIL
        elif claim_a.status == "FAIL" and claim_b.status == "PASS":
            conflict_type = ConflictType.PASS_VS_FAIL
        else:
            conflict_type = ConflictType.VALUE_MISMATCH

        # Generate hypotheses
        hypotheses = self.generate_hypotheses(claim_a, claim_b)

        # Sort by probability (highest first)
        hypotheses.sort(key=lambda h: h.probability, reverse=True)

        # Generate recommended action
        recommended_action = self.generate_recommendation(conflict_type, hypotheses)

        return ConflictReport(
            conflict_type=conflict_type,
            claim_a=claim_a,
            claim_b=claim_b,
            hypotheses=hypotheses,
            recommended_action=recommended_action,
        )

    def generate_hypotheses(self, claim_a: TruthClaim, claim_b: TruthClaim) -> List[Hypothesis]:
        """Generate hypotheses explaining the conflict."""
        hypotheses = []

        # H1: Git branch difference
        branch_a = claim_a.environment.get("git", {}).get("branch", "unknown")
        branch_b = claim_b.environment.get("git", {}).get("branch", "unknown")

        if branch_a != branch_b and branch_a != "unknown" and branch_b != "unknown":
            hypotheses.append(Hypothesis(
                type=HypothesisType.GIT_BRANCH_DIFFERENCE,
                explanation=f"Claims were made on different git branches: '{branch_a}' vs '{branch_b}'",
                test_command=f"git checkout {branch_a} && {claim_a.evidence['command']} ; git checkout {branch_b} && {claim_b.evidence['command']}",
                probability=0.7,
            ))

        # H2: Git commit difference (even on same branch, different commits)
        commit_a = claim_a.environment.get("git", {}).get("commit_sha", "unknown")
        commit_b = claim_b.environment.get("git", {}).get("commit_sha", "unknown")

        if commit_a != commit_b and commit_a != "unknown" and commit_b != "unknown":
            hypotheses.append(Hypothesis(
                type=HypothesisType.GIT_COMMIT_DIFFERENCE,
                explanation=f"Claims were made at different git commits: {commit_a[:8]} vs {commit_b[:8]}",
                test_command=f"git show {commit_a[:8]}:{claim_a.assertion} && git show {commit_b[:8]}:{claim_b.assertion}",
                probability=0.6,
            ))

        # H3: Working directory difference
        cwd_a = claim_a.environment.get("environment", {}).get("cwd", "unknown")
        cwd_b = claim_b.environment.get("environment", {}).get("cwd", "unknown")

        if cwd_a != cwd_b and cwd_a != "unknown" and cwd_b != "unknown":
            hypotheses.append(Hypothesis(
                type=HypothesisType.WORKING_DIR_DIFFERENCE,
                explanation=f"Claims were made from different working directories: {cwd_a} vs {cwd_b}",
                test_command=f"cd {cwd_a} && {claim_a.evidence['command']} ; cd {cwd_b} && {claim_b.evidence['command']}",
                probability=0.5,
            ))

        # H4: Python path difference
        path_a = claim_a.environment.get("python", {}).get("path", [])
        path_b = claim_b.environment.get("python", {}).get("path", [])

        if path_a != path_b:
            hypotheses.append(Hypothesis(
                type=HypothesisType.PYTHON_PATH_DIFFERENCE,
                explanation="Python sys.path differs between environments",
                test_command=f"python3 -c 'import sys; print(sys.path)'",
                probability=0.4,
            ))

        # H5: Temporal state change
        try:
            time_a = datetime.fromisoformat(claim_a.timestamp)
            time_b = datetime.fromisoformat(claim_b.timestamp)
            time_diff = abs((time_b - time_a).total_seconds())

            if time_diff > 60:  # More than 1 minute apart
                hypotheses.append(Hypothesis(
                    type=HypothesisType.TEMPORAL_STATE_CHANGE,
                    explanation=f"Claims made {time_diff:.0f}s apart - state may have changed",
                    test_command=f"git log --since='{claim_a.timestamp}' --until='{claim_b.timestamp}' --oneline",
                    probability=0.3 if time_diff < 3600 else 0.6,  # Higher if > 1 hour apart
                ))
        except:
            pass  # Can't parse timestamps

        # H6: Cache staleness (if failure mentions cache or .pyc)
        stderr_a = claim_a.evidence.get("stderr", "")
        stderr_b = claim_b.evidence.get("stderr", "")

        if "pycache" in stderr_a.lower() or "pycache" in stderr_b.lower() or \
           ".pyc" in stderr_a or ".pyc" in stderr_b:
            hypotheses.append(Hypothesis(
                type=HypothesisType.CACHE_STALENESS,
                explanation="Python bytecode cache may be stale",
                test_command="find . -type d -name '__pycache__' -exec rm -rf {} + && " + claim_a.evidence['command'],
                probability=0.2,
            ))

        # If no specific hypotheses, add generic measurement error
        if not hypotheses:
            hypotheses.append(Hypothesis(
                type=HypothesisType.MEASUREMENT_ERROR,
                explanation="Unknown cause - possible measurement error or transient issue",
                test_command=claim_a.evidence['command'],
                probability=0.1,
            ))

        return hypotheses

    def generate_recommendation(self, conflict_type: ConflictType, hypotheses: List[Hypothesis]) -> str:
        """Generate recommended action based on conflict type and hypotheses."""
        if not hypotheses:
            return "Unable to determine cause. Manual investigation required."

        top_hypothesis = hypotheses[0]

        recommendations = {
            HypothesisType.GIT_BRANCH_DIFFERENCE: (
                "Verify which branch contains the expected state. "
                "Ensure all team members are on the correct branch. "
                f"Test command: {top_hypothesis.test_command}"
            ),
            HypothesisType.GIT_COMMIT_DIFFERENCE: (
                "Synchronize git commits. Run 'git pull' to update to latest commit. "
                f"Test command: {top_hypothesis.test_command}"
            ),
            HypothesisType.WORKING_DIR_DIFFERENCE: (
                "Ensure all tests run from the project root directory. "
                f"Test command: {top_hypothesis.test_command}"
            ),
            HypothesisType.PYTHON_PATH_DIFFERENCE: (
                "Verify PYTHONPATH environment variable and sys.path configuration. "
                "Ensure project root is in sys.path. "
                f"Test command: {top_hypothesis.test_command}"
            ),
            HypothesisType.TEMPORAL_STATE_CHANGE: (
                "State changed between observations. Check git log for recent commits. "
                f"Test command: {top_hypothesis.test_command}"
            ),
            HypothesisType.CACHE_STALENESS: (
                "Clear Python bytecode cache and retest. "
                f"Test command: {top_hypothesis.test_command}"
            ),
            HypothesisType.MEASUREMENT_ERROR: (
                "Rerun both tests in controlled environment. "
                "If issue persists, perform manual investigation."
            ),
        }

        return recommendations.get(
            top_hypothesis.type,
            f"Investigate top hypothesis: {top_hypothesis.explanation}"
        )

    def format_report(self, report: ConflictReport) -> str:
        """Format conflict report as human-readable text."""
        lines = []
        lines.append("=" * 80)
        lines.append("TRUTH CONFLICT DETECTED")
        lines.append("=" * 80)
        lines.append(f"Conflict Type: {report.conflict_type.value}")
        lines.append("")

        lines.append("CLAIM A:")
        lines.append(f"  Assertion: {report.claim_a.assertion}")
        lines.append(f"  Status: {report.claim_a.status}")
        lines.append(f"  Timestamp: {report.claim_a.timestamp}")
        lines.append(f"  Branch: {report.claim_a.environment.get('git', {}).get('branch', 'unknown')}")
        lines.append(f"  Commit: {report.claim_a.environment.get('git', {}).get('commit_short', 'unknown')}")
        lines.append("")

        lines.append("CLAIM B:")
        lines.append(f"  Assertion: {report.claim_b.assertion}")
        lines.append(f"  Status: {report.claim_b.status}")
        lines.append(f"  Timestamp: {report.claim_b.timestamp}")
        lines.append(f"  Branch: {report.claim_b.environment.get('git', {}).get('branch', 'unknown')}")
        lines.append(f"  Commit: {report.claim_b.environment.get('git', {}).get('commit_short', 'unknown')}")
        lines.append("")

        lines.append("HYPOTHESES (ranked by probability):")
        for i, hyp in enumerate(report.hypotheses, 1):
            lines.append(f"  {i}. [{hyp.probability:.0%}] {hyp.explanation}")
            lines.append(f"     Type: {hyp.type.value}")
            lines.append(f"     Test: {hyp.test_command}")
            if hyp.test_result:
                lines.append(f"     Result: {hyp.test_result}")
            lines.append("")

        lines.append("RECOMMENDED ACTION:")
        lines.append(f"  {report.recommended_action}")
        lines.append("=" * 80)

        return "\n".join(lines)


def main():
    """CLI entry point."""
    if len(sys.argv) < 3:
        print("Usage: python3 truth_reconciliation.py <snapshot1.json> <snapshot2.json>")
        print("   Or: python3 truth_reconciliation.py --help")
        sys.exit(1)

    if sys.argv[1] == "--help":
        print(__doc__)
        sys.exit(0)

    snapshot1_path = Path(sys.argv[1])
    snapshot2_path = Path(sys.argv[2])

    if not snapshot1_path.exists():
        print(f"Error: Snapshot not found: {snapshot1_path}")
        sys.exit(1)

    if not snapshot2_path.exists():
        print(f"Error: Snapshot not found: {snapshot2_path}")
        sys.exit(1)

    engine = TruthReconciliationEngine(verbose=True)

    print(f"Loading snapshots...")
    print(f"  A: {snapshot1_path}")
    print(f"  B: {snapshot2_path}")
    print("")

    snapshot_a = engine.load_snapshot(snapshot1_path)
    snapshot_b = engine.load_snapshot(snapshot2_path)

    conflicts = engine.compare_snapshots(snapshot_a, snapshot_b)

    if not conflicts:
        print("✅ No conflicts detected - all common checks have consistent results")
        sys.exit(0)

    print(f"⚠️  Detected {len(conflicts)} conflict(s)\n")

    for conflict in conflicts:
        report = engine.format_report(conflict)
        print(report)
        print("")

    # Generate JSON report
    json_report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "snapshot_a": str(snapshot1_path),
        "snapshot_b": str(snapshot2_path),
        "conflict_count": len(conflicts),
        "conflicts": [
            {
                "conflict_type": c.conflict_type.value,
                "assertion": c.claim_a.assertion,
                "claim_a_status": c.claim_a.status,
                "claim_b_status": c.claim_b.status,
                "top_hypothesis": c.hypotheses[0].type.value if c.hypotheses else None,
                "top_hypothesis_probability": c.hypotheses[0].probability if c.hypotheses else 0,
                "recommended_action": c.recommended_action,
            }
            for c in conflicts
        ],
    }

    json_output_path = Path(".truth") / f"conflict_report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.json"
    with open(json_output_path, "w") as f:
        json.dump(json_report, f, indent=2)

    print(f"📊 Full JSON report saved to: {json_output_path}")


if __name__ == "__main__":
    main()
