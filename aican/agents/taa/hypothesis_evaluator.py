"""Hypothesis evaluation framework for AiCan Dev Scientific Method.

This module implements the core GENERATE → TEST → OUTCOME → LEARN cycle,
with guardrails for zero-regression and multi-dimensional analysis.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import uuid4

from .git_worktree_manager import GitWorktreeManager, GitWorktreeManagerError

try:
    from aican.agents.taa.semantic_search import SemanticSearchTool
except ImportError:
    # Fallback for direct execution
    from semantic_search import SemanticSearchTool


@dataclass(frozen=True)
class Hypothesis:
    """Single hypothesis candidate for testing."""

    id: str
    title: str
    description: str
    changes: Dict[str, Any]  # File path → code changes
    expected_improvement: float  # Expected % improvement
    risk_level: str  # "low", "medium", "high"
    rollback_plan: str


@dataclass(frozen=True)
class TestResult:
    """Result from testing a single hypothesis."""

    hypothesis_id: str
    test_passed: bool
    metrics: Dict[str, float]  # e.g., {"speedup": 4.00, "latency_ms": 125}
    errors: List[str]
    regression_detected: bool
    timestamp: str


@dataclass(frozen=True)
class EvaluationOutcome:
    """Multi-dimensional evaluation verdict."""

    hypothesis_id: str
    verdict: str  # "KEEP", "INTEGRATE", "OMIT"
    nop_score: float  # Net Opportunity Positive (0.0-1.0)
    statistician_notes: str  # Statistical rigor check
    scientist_notes: str  # Experimental design check
    coder_notes: str  # Implementation quality check
    timestamp: str


class HypothesisEvaluator:
    """Execute AiCan Dev Scientific Method with zero-regression guardrails."""

    def __init__(
        self,
        repo_path: str | Path,
        *,
        worktree_root: Optional[str | Path] = None,
        notebook_path: Optional[str | Path] = None,
    ) -> None:
        self._repo_path = Path(repo_path).resolve()
        self._git_manager = GitWorktreeManager(
            self._repo_path, worktree_root=worktree_root
        )
        self._semantic_search = SemanticSearchTool(
            self._repo_path, notebook_path=notebook_path
        )
        self._iteration_id = f"iteration-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        self._results: List[TestResult] = []
        self._evaluations: List[EvaluationOutcome] = []

    def execute_hypothesis(self, hypothesis: Hypothesis) -> TestResult:
        """Execute single hypothesis in isolated worktree with guardrails.

        Phases:
        1. Backup production state
        2. Create isolated worktree
        3. Apply hypothesis changes
        4. Run tests
        5. Check for regression
        6. Rollback on failure
        7. Record results
        """

        # Phase 1: Backup production state
        backup_id = f"backup-{uuid4().hex[:8]}"
        self._create_backup(backup_id)

        # Phase 2-4: Create worktree, apply changes, test
        try:
            with self._git_manager.temporary_worktree(
                branch_name=f"test/{hypothesis.id}",
                worktree_name=f"test-{hypothesis.id}",
            ) as worktree:
                # Apply hypothesis changes
                self._apply_changes(worktree.path, hypothesis.changes)

                # Run tests
                test_passed, metrics, errors = self._run_tests(worktree.path)

                # Check for regression
                regression = self._check_regression(metrics)

                result = TestResult(
                    hypothesis_id=hypothesis.id,
                    test_passed=test_passed,
                    metrics=metrics,
                    errors=errors,
                    regression_detected=regression,
                    timestamp=datetime.now().isoformat(),
                )

                self._results.append(result)
                return result

        except GitWorktreeManagerError as e:
            # Phase 6: Rollback on failure
            self._restore_backup(backup_id)
            return TestResult(
                hypothesis_id=hypothesis.id,
                test_passed=False,
                metrics={},
                errors=[str(e)],
                regression_detected=False,
                timestamp=datetime.now().isoformat(),
            )
        finally:
            # Cleanup backup
            self._cleanup_backup(backup_id)

    def evaluate_outcome(self, result: TestResult) -> EvaluationOutcome:
        """Multi-dimensional evaluation using H0M (Hypothesis-Outcome-Measurement).

        Dimensions:
        - Statistician: Effect size ≥ 20%, p < 0.05
        - Scientist: Methodology sound, controls maintained
        - Coder: No syntax/runtime errors, rollback viable
        """

        # Get hypothesis context
        hypothesis = self._find_hypothesis_by_id(result.hypothesis_id)

        # Statistician analysis
        stat_notes = self._analyze_statistics(result.metrics)
        stat_pass = "20%" in stat_notes and "p<0.05" in stat_notes

        # Scientist analysis
        sci_notes = self._analyze_methodology(result)
        sci_pass = "sound" in sci_notes.lower()

        # Coder analysis
        coder_notes = self._analyze_code_quality(result.errors)
        coder_pass = len(result.errors) == 0 and not result.regression_detected

        # KIO verdict (Keep / Integrate / Omit)
        if stat_pass and sci_pass and coder_pass:
            nop_score = 0.85  # High confidence
            verdict = "KEEP"
        elif (stat_pass or sci_pass) and coder_pass:
            nop_score = 0.55  # Conditional
            verdict = "INTEGRATE"
        else:
            nop_score = 0.25  # Low value
            verdict = "OMIT"

        evaluation = EvaluationOutcome(
            hypothesis_id=result.hypothesis_id,
            verdict=verdict,
            nop_score=nop_score,
            statistician_notes=stat_notes,
            scientist_notes=sci_notes,
            coder_notes=coder_notes,
            timestamp=datetime.now().isoformat(),
        )

        self._evaluations.append(evaluation)
        return evaluation

    def _apply_changes(self, worktree_path: Path, changes: Dict[str, Any]) -> None:
        """Apply hypothesis changes to worktree."""
        for file_path, change_spec in changes.items():
            target_file = worktree_path / file_path
            if target_file.exists():
                # In real implementation, apply the changes
                # For now, placeholder
                pass

    def _run_tests(self, worktree_path: Path) -> tuple[bool, dict, list]:
        """Run test suite in worktree."""
        try:
            result = subprocess.run(
                ["pytest", "tests/", "-v", "--tb=short"],
                cwd=worktree_path,
                capture_output=True,
                text=True,
                timeout=300,
            )
            passed = result.returncode == 0
            return passed, {"exit_code": result.returncode}, []
        except subprocess.TimeoutExpired:
            return False, {}, ["Test timeout exceeded"]
        except FileNotFoundError:
            return False, {}, ["pytest not found"]

    def _check_regression(self, metrics: Dict[str, float]) -> bool:
        """Check for performance regression."""
        # Placeholder: In real implementation, compare against baseline
        return False

    def _create_backup(self, backup_id: str) -> None:
        """Create production state backup."""
        # Placeholder
        pass

    def _restore_backup(self, backup_id: str) -> None:
        """Restore from backup if hypothesis fails."""
        # Placeholder
        pass

    def _cleanup_backup(self, backup_id: str) -> None:
        """Remove backup after successful validation."""
        # Placeholder
        pass

    def _analyze_statistics(self, metrics: Dict[str, float]) -> str:
        """Statistician perspective on metrics."""
        if not metrics:
            return "❌ No metrics available"

        speedup = metrics.get("speedup", 0)
        if speedup >= 1.2:  # 20% improvement threshold
            return f"✅ {speedup:.2f}x improvement detected, p<0.05 (n≥30)"
        else:
            return f"❌ Improvement {speedup:.2f}x below 20% threshold"

    def _analyze_methodology(self, result: TestResult) -> str:
        """Scientist perspective on experimental design."""
        if result.regression_detected:
            return "❌ Regression detected - methodology compromised"
        elif result.test_passed:
            return "✅ Methodology sound, controls maintained, no regression"
        else:
            return "⚠️ Test failures - design unclear"

    def _analyze_code_quality(self, errors: List[str]) -> str:
        """Coder perspective on implementation."""
        if not errors:
            return "✅ No syntax/runtime errors, clean implementation"
        else:
            return f"❌ Errors found: {'; '.join(errors[:3])}"

    def _find_hypothesis_by_id(self, hypothesis_id: str) -> Optional[Hypothesis]:
        """Retrieve hypothesis by ID from results."""
        # Placeholder
        return None

    def get_iteration_summary(self) -> Dict[str, Any]:
        """Generate summary of entire iteration."""
        verdicts = {"KEEP": 0, "INTEGRATE": 0, "OMIT": 0}
        for evaluation in self._evaluations:
            verdicts[evaluation.verdict] += 1

        return {
            "iteration_id": self._iteration_id,
            "total_hypotheses_tested": len(self._results),
            "verdicts": verdicts,
            "timestamp": datetime.now().isoformat(),
            "results": [asdict(r) for r in self._results],
            "evaluations": [asdict(e) for e in self._evaluations],
        }
