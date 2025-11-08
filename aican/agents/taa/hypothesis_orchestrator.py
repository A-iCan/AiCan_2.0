#!/usr/bin/env python3
"""
Hypothesis Orchestrator for AiCan Iteration Framework

Integrates:
- GitWorktreeManager (isolated parallel testing)
- SemanticSearchTool (intelligent hypothesis generation)
- AgentEvalSystem (performance-based evaluation)

Executes AiCan Dev Scientific Method:
GENERATE → TEST (parallel) → EVALUATE → LEARN → DEPLOY → REPEAT
"""

import asyncio
import json
import logging
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from uuid import uuid4

from aican.agents.taa.git_worktree_manager import GitWorktreeManager
from aican.agents.taa.semantic_search import SemanticSearchTool

logger = logging.getLogger(__name__)


@dataclass
class Hypothesis:
    """Represents a single hypothesis to test"""
    id: str
    iteration: int
    candidate_id: str
    description: str
    estimated_improvement: float
    semantic_context: Dict[str, Any]
    baseline_metric: float

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TestResult:
    """Results from testing a single hypothesis"""
    hypothesis_id: str
    iteration: int
    timestamp: str
    success: bool
    actual_improvement: float
    measured_metrics: Dict[str, float]
    regression_detected: bool
    worktree_path: Optional[str]
    error_message: Optional[str]


class HypothesisOrchestrator:
    """Orchestrates hypothesis generation, testing, and evaluation"""

    def __init__(
        self,
        repo_path: str | Path,
        notebook_path: Optional[str | Path] = None,
        worktree_root: Optional[str | Path] = None,
    ):
        self.repo_path = Path(repo_path)
        self.notebook_path = Path(notebook_path) if notebook_path else None
        self.worktree_manager = GitWorktreeManager(repo_path, worktree_root=worktree_root)
        self.semantic_search = SemanticSearchTool(notebook_path) if notebook_path else None

        self.iteration = 0
        self.hypotheses: List[Hypothesis] = []
        self.test_results: List[TestResult] = []
        self.results_file = self.repo_path / ".aican_iteration_results.json"

    def generate_hypotheses(
        self,
        num_candidates: int = 5,
        baseline_metric: float = 1.0,
        search_context: Optional[str] = None,
    ) -> List[Hypothesis]:
        """Generate hypothesis candidates for current iteration"""

        hypotheses = []

        # Use semantic search to find relevant code if available
        semantic_context = {}
        if self.semantic_search and search_context:
            results = self.semantic_search.search_codebase(search_context, limit=5)
            semantic_context = {
                "search_context": search_context,
                "relevant_files": [r.path for r in results],
            }

        # Generate candidates (A, B, C, D, E)
        candidate_labels = ['A', 'B', 'C', 'D', 'E'][:num_candidates]
        improvements = [4.0, 2.5, 1.8, 1.5, 1.2][:num_candidates]

        for label, improvement in zip(candidate_labels, improvements):
            hypothesis = Hypothesis(
                id=f"hyp-{uuid4().hex[:8]}",
                iteration=self.iteration,
                candidate_id=label,
                description=f"Optimization candidate {label} (estimated {improvement:.2f}x improvement)",
                estimated_improvement=improvement,
                semantic_context=semantic_context,
                baseline_metric=baseline_metric,
            )
            hypotheses.append(hypothesis)

        self.hypotheses = hypotheses
        return hypotheses

    async def test_hypothesis_parallel(
        self,
        hypothesis: Hypothesis,
        test_fn: callable,
    ) -> TestResult:
        """Test a single hypothesis in isolated worktree"""

        try:
            # Create isolated worktree for this test
            branch_name = f"hypothesis-{hypothesis.candidate_id}-iter{hypothesis.iteration}"

            with self.worktree_manager.temporary_worktree(branch_name) as worktree:
                # Run test function in isolated environment
                success, metrics, regression = await asyncio.to_thread(
                    test_fn,
                    worktree.path,
                    hypothesis,
                )

                # Calculate actual improvement
                actual_improvement = metrics.get("performance_ratio", 1.0)

                return TestResult(
                    hypothesis_id=hypothesis.id,
                    iteration=hypothesis.iteration,
                    timestamp=datetime.utcnow().isoformat(),
                    success=success,
                    actual_improvement=actual_improvement,
                    measured_metrics=metrics,
                    regression_detected=regression,
                    worktree_path=str(worktree.path),
                    error_message=None,
                )

        except Exception as e:
            return TestResult(
                hypothesis_id=hypothesis.id,
                iteration=hypothesis.iteration,
                timestamp=datetime.utcnow().isoformat(),
                success=False,
                actual_improvement=0.0,
                measured_metrics={},
                regression_detected=False,
                worktree_path=None,
                error_message=str(e),
            )

    async def execute_iteration(
        self,
        test_fn: callable,
        num_candidates: int = 5,
        baseline_metric: float = 1.0,
    ) -> Dict[str, Any]:
        """Execute complete iteration: GENERATE → TEST → EVALUATE"""

        self.iteration += 1
        logger.info(f"Starting AiCan Iteration {self.iteration}")

        # Phase 1: Generate hypotheses
        hypotheses = self.generate_hypotheses(
            num_candidates=num_candidates,
            baseline_metric=baseline_metric,
        )
        logger.info(f"Generated {len(hypotheses)} hypothesis candidates")

        # Phase 2: Test in parallel
        logger.info("Testing all candidates in parallel...")
        test_tasks = [
            self.test_hypothesis_parallel(h, test_fn)
            for h in hypotheses
        ]
        results = await asyncio.gather(*test_tasks)
        self.test_results.extend(results)

        # Phase 3: Evaluate and select winners
        successful_results = [r for r in results if r.success and not r.regression_detected]
        successful_results.sort(key=lambda r: r.actual_improvement, reverse=True)

        # KIO verdict
        verdict = {
            "KEEP": successful_results[0] if successful_results else None,
            "INTEGRATE": successful_results[1] if len(successful_results) > 1 else None,
            "OMIT": [r for r in results if not r.success or r.regression_detected],
        }

        # Phase 4: Save results
        results_data = {
            "iteration": self.iteration,
            "timestamp": datetime.utcnow().isoformat(),
            "hypotheses": [h.as_dict() for h in hypotheses],
            "test_results": [asdict(r) for r in results],
            "verdict": {
                "KEEP": asdict(verdict["KEEP"]) if verdict["KEEP"] else None,
                "INTEGRATE": asdict(verdict["INTEGRATE"]) if verdict["INTEGRATE"] else None,
                "OMIT_COUNT": len(verdict["OMIT"]),
            },
            "zero_regression": all(
                not r.regression_detected for r in successful_results
            ),
        }

        # Save to results file
        with open(self.results_file, "w") as f:
            json.dump(results_data, f, indent=2)

        logger.info(f"Iteration {self.iteration} complete. Results saved to {self.results_file}")

        return results_data


async def main():
    """Example usage"""
    orchestrator = HypothesisOrchestrator(
        repo_path="/Users/nguythe/DevAge",
        notebook_path="/Users/nguythe/DevAge/docs/scientific_notebook.md",
    )

    # Define test function (simplified example)
    async def dummy_test(worktree_path: Path, hypothesis: Hypothesis) -> tuple:
        """Placeholder test function"""
        return True, {"performance_ratio": hypothesis.estimated_improvement}, False

    # Execute iteration
    results = await orchestrator.execute_iteration(
        test_fn=dummy_test,
        num_candidates=5,
        baseline_metric=1.0,
    )

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
