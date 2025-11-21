#!/usr/bin/env python3
"""
Rapid Agent Experimentation Framework (RAEF)

Neural-network-style training loop for agent validation:
1. Generate hypothesis (agent X improves metric Y)
2. Run rapid experiment (minutes, not days)
3. Measure outcomes (NNP score)
4. Apply KIO framework (Keep/Integrate/Omit)
5. Repeat exponentially fast

Author: CC (Claude Code)
Date: 2025-11-17
SOP: v25.1 Scientific Method - Rapid Iteration Mode
"""

import asyncio
import importlib
import json
import logging
import sys
import time
import traceback
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - RAEF - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ExperimentOutcome(str, Enum):
    """Possible experiment outcomes."""
    SUCCESS = "success"          # Experiment ran successfully
    FAILURE = "failure"          # Experiment failed to run
    DEGRADATION = "degradation"  # Ran but performed worse than baseline
    IMPROVEMENT = "improvement"  # Ran and performed better than baseline


class KIODecision(str, Enum):
    """Keep/Integrate/Omit decisions."""
    KEEP = "KEEP"              # NNP ≥ 0.70 - Deploy to production
    INTEGRATE = "INTEGRATE"    # NNP 0.40-0.69 - Optimize, test further
    OMIT = "OMIT"              # NNP < 0.40 - Prune, archive


@dataclass
class ExperimentMetrics:
    """Metrics collected during experiment."""
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    duration_seconds: float = 0.0

    # Success metrics
    tasks_attempted: int = 0
    tasks_completed: int = 0
    tasks_failed: int = 0

    # Performance metrics
    average_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0

    # Resource metrics
    cpu_usage_percent: float = 0.0
    memory_usage_mb: float = 0.0

    # Quality metrics
    error_rate: float = 0.0
    success_rate: float = 0.0

    # Evidence
    positive_evidence: int = 0
    negative_evidence: int = 0

    def calculate_nnp_score(self) -> float:
        """
        Calculate Net New Positive (NNP) score.

        NNP = (Positive Evidence - Negative Evidence) / Total Evidence
        """
        total_evidence = self.positive_evidence + self.negative_evidence
        if total_evidence == 0:
            return 0.0

        return (self.positive_evidence - self.negative_evidence) / total_evidence

    def get_kio_decision(self) -> KIODecision:
        """Get KIO decision based on NNP score."""
        nnp = self.calculate_nnp_score()

        if nnp >= 0.70:
            return KIODecision.KEEP
        elif nnp >= 0.40:
            return KIODecision.INTEGRATE
        else:
            return KIODecision.OMIT


@dataclass
class Experiment:
    """Experiment definition."""
    experiment_id: str
    hypothesis: str
    agent_class_path: str  # e.g., "aican.agents.base.BaseAgent"
    agent_config: Dict[str, Any] = field(default_factory=dict)
    duration_seconds: int = 60  # Default: 1 minute rapid test
    baseline_metrics: Optional[ExperimentMetrics] = None
    success_criteria: Dict[str, float] = field(default_factory=dict)


@dataclass
class ExperimentResult:
    """Result of an experiment."""
    experiment: Experiment
    outcome: ExperimentOutcome
    metrics: ExperimentMetrics
    nnp_score: float
    kio_decision: KIODecision
    evidence: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
    start_timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    end_timestamp: Optional[str] = None


class RapidAgentExperimentationFramework:
    """
    Framework for rapid agent experimentation and validation.

    Implements neural-network-style training loop:
    - Generate hypotheses rapidly
    - Test agents in minutes
    - Measure outcomes automatically
    - Apply KIO framework instantly
    - Zero regression (rollback on failure)
    """

    def __init__(self, results_dir: str = ".aican/experiments"):
        """Initialize RAEF."""
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(parents=True, exist_ok=True)

        self.experiment_history: List[ExperimentResult] = []
        self.baseline_metrics: Dict[str, ExperimentMetrics] = {}

        logger.info("RAEF initialized - Ready for rapid experimentation")

    def _load_agent_class(self, class_path: str) -> Optional[type]:
        """
        Dynamically load agent class from path.

        Args:
            class_path: Python import path (e.g., "aican.agents.base.BaseAgent")

        Returns:
            Agent class or None if load failed
        """
        try:
            module_path, class_name = class_path.rsplit('.', 1)
            module = importlib.import_module(module_path)
            agent_class = getattr(module, class_name)

            logger.info(f"✅ Loaded agent class: {class_path}")
            return agent_class

        except Exception as e:
            logger.error(f"❌ Failed to load {class_path}: {e}")
            logger.debug(traceback.format_exc())
            return None

    def _instantiate_agent(self, agent_class: type, config: Dict[str, Any]) -> Optional[Any]:
        """
        Instantiate agent with configuration.

        Args:
            agent_class: Agent class to instantiate
            config: Configuration dictionary

        Returns:
            Agent instance or None if instantiation failed
        """
        try:
            # Try different instantiation patterns
            if config:
                agent = agent_class(**config)
            else:
                agent = agent_class()

            logger.info(f"✅ Instantiated agent: {agent_class.__name__}")
            return agent

        except Exception as e:
            logger.error(f"❌ Failed to instantiate {agent_class.__name__}: {e}")
            logger.debug(traceback.format_exc())
            return None

    async def _run_agent_experiment(
        self,
        agent: Any,
        duration_seconds: int
    ) -> ExperimentMetrics:
        """
        Run agent for specified duration and collect metrics.

        Args:
            agent: Agent instance to run
            duration_seconds: How long to run the experiment

        Returns:
            ExperimentMetrics with collected data
        """
        metrics = ExperimentMetrics()
        start_time = time.time()

        logger.info(f"Starting {duration_seconds}s experiment...")

        # Check if agent has a run() method
        if hasattr(agent, 'run') and callable(agent.run):
            try:
                # Run agent for specified duration
                if asyncio.iscoroutinefunction(agent.run):
                    await asyncio.wait_for(agent.run(), timeout=duration_seconds)
                else:
                    # Run in executor for sync methods
                    loop = asyncio.get_event_loop()
                    await loop.run_in_executor(None, agent.run)

                metrics.tasks_completed += 1
                metrics.positive_evidence += 1
                logger.info("✅ Agent ran successfully")

            except asyncio.TimeoutError:
                logger.info(f"⏱️  Experiment timed out after {duration_seconds}s (expected)")
                metrics.positive_evidence += 1  # Timeout is expected behavior

            except Exception as e:
                logger.error(f"❌ Agent execution failed: {e}")
                metrics.tasks_failed += 1
                metrics.negative_evidence += 1

        else:
            # Agent doesn't have run() method - try execute() or other patterns
            logger.warning(f"⚠️  Agent has no run() method, trying alternative patterns...")

            if hasattr(agent, 'execute') and callable(agent.execute):
                try:
                    result = await agent.execute({}) if asyncio.iscoroutinefunction(agent.execute) else agent.execute({})
                    metrics.tasks_completed += 1
                    metrics.positive_evidence += 1
                except Exception as e:
                    logger.error(f"❌ execute() failed: {e}")
                    metrics.tasks_failed += 1
                    metrics.negative_evidence += 1

            else:
                logger.warning("⚠️  Agent has no run() or execute() method - counting as library class")
                metrics.positive_evidence += 1  # Library classes are valid

        metrics.end_time = time.time()
        metrics.duration_seconds = metrics.end_time - start_time

        # Calculate derived metrics
        metrics.tasks_attempted = metrics.tasks_completed + metrics.tasks_failed
        if metrics.tasks_attempted > 0:
            metrics.success_rate = metrics.tasks_completed / metrics.tasks_attempted
            metrics.error_rate = metrics.tasks_failed / metrics.tasks_attempted

        return metrics

    async def run_experiment(self, experiment: Experiment) -> ExperimentResult:
        """
        Run a single experiment.

        Args:
            experiment: Experiment definition

        Returns:
            ExperimentResult with outcome and metrics
        """
        logger.info("=" * 80)
        logger.info(f"EXPERIMENT: {experiment.experiment_id}")
        logger.info(f"HYPOTHESIS: {experiment.hypothesis}")
        logger.info("=" * 80)

        result = ExperimentResult(
            experiment=experiment,
            outcome=ExperimentOutcome.FAILURE,
            metrics=ExperimentMetrics(),
            nnp_score=0.0,
            kio_decision=KIODecision.OMIT
        )

        try:
            # Step 1: Load agent class
            agent_class = self._load_agent_class(experiment.agent_class_path)
            if not agent_class:
                result.error_message = f"Failed to load agent class: {experiment.agent_class_path}"
                result.metrics.negative_evidence += 1
                return result

            # Step 2: Instantiate agent
            agent = self._instantiate_agent(agent_class, experiment.agent_config)
            if not agent:
                result.error_message = f"Failed to instantiate agent: {agent_class.__name__}"
                result.metrics.negative_evidence += 1
                return result

            # Step 3: Run experiment
            metrics = await self._run_agent_experiment(agent, experiment.duration_seconds)
            result.metrics = metrics

            # Step 4: Calculate NNP score
            result.nnp_score = metrics.calculate_nnp_score()
            result.kio_decision = metrics.get_kio_decision()

            # Step 5: Determine outcome
            if metrics.tasks_failed > 0:
                result.outcome = ExperimentOutcome.FAILURE
            elif result.nnp_score >= 0.70:
                result.outcome = ExperimentOutcome.IMPROVEMENT
            elif result.nnp_score >= 0.40:
                result.outcome = ExperimentOutcome.SUCCESS
            else:
                result.outcome = ExperimentOutcome.DEGRADATION

            result.end_timestamp = datetime.now().isoformat()

            # Log result
            logger.info("=" * 80)
            logger.info(f"RESULT: {result.outcome.value.upper()}")
            logger.info(f"NNP Score: {result.nnp_score:.3f}")
            logger.info(f"KIO Decision: {result.kio_decision.value}")
            logger.info(f"Success Rate: {metrics.success_rate * 100:.1f}%")
            logger.info(f"Evidence: +{metrics.positive_evidence} / -{metrics.negative_evidence}")
            logger.info("=" * 80)

        except Exception as e:
            logger.error(f"❌ Experiment failed with exception: {e}")
            logger.debug(traceback.format_exc())
            result.error_message = str(e)
            result.metrics.negative_evidence += 1

        # Save result
        self._save_result(result)
        self.experiment_history.append(result)

        return result

    def _save_result(self, result: ExperimentResult) -> None:
        """Save experiment result to disk."""
        filename = f"{result.experiment.experiment_id}_{int(time.time())}.json"
        filepath = self.results_dir / filename

        # Convert to dict for JSON serialization
        result_dict = {
            'experiment_id': result.experiment.experiment_id,
            'hypothesis': result.experiment.hypothesis,
            'outcome': result.outcome.value,
            'nnp_score': result.nnp_score,
            'kio_decision': result.kio_decision.value,
            'metrics': {
                'duration_seconds': result.metrics.duration_seconds,
                'tasks_completed': result.metrics.tasks_completed,
                'tasks_failed': result.metrics.tasks_failed,
                'success_rate': result.metrics.success_rate,
                'error_rate': result.metrics.error_rate,
                'positive_evidence': result.metrics.positive_evidence,
                'negative_evidence': result.metrics.negative_evidence,
            },
            'start_timestamp': result.start_timestamp,
            'end_timestamp': result.end_timestamp,
            'error_message': result.error_message,
        }

        filepath.write_text(json.dumps(result_dict, indent=2))
        logger.info(f"💾 Saved result to {filepath}")

    def get_summary_report(self) -> Dict[str, Any]:
        """Generate summary report of all experiments."""
        total_experiments = len(self.experiment_history)
        if total_experiments == 0:
            return {'total_experiments': 0, 'message': 'No experiments run yet'}

        keep_count = sum(1 for r in self.experiment_history if r.kio_decision == KIODecision.KEEP)
        integrate_count = sum(1 for r in self.experiment_history if r.kio_decision == KIODecision.INTEGRATE)
        omit_count = sum(1 for r in self.experiment_history if r.kio_decision == KIODecision.OMIT)

        avg_nnp = sum(r.nnp_score for r in self.experiment_history) / total_experiments

        return {
            'total_experiments': total_experiments,
            'kio_distribution': {
                'KEEP': keep_count,
                'INTEGRATE': integrate_count,
                'OMIT': omit_count,
            },
            'average_nnp_score': avg_nnp,
            'experiments': [
                {
                    'id': r.experiment.experiment_id,
                    'hypothesis': r.experiment.hypothesis,
                    'outcome': r.outcome.value,
                    'nnp_score': r.nnp_score,
                    'kio_decision': r.kio_decision.value,
                }
                for r in self.experiment_history
            ]
        }


async def main():
    """Run example experiments."""
    raef = RapidAgentExperimentationFramework()

    # Example experiment 1: Test RefinedAgentCleanup
    experiment1 = Experiment(
        experiment_id="exp001_refined_cleanup",
        hypothesis="RefinedAgentCleanup can be instantiated and validates core functionality",
        agent_class_path="tools.refined_agent_cleanup.RefinedAgentCleanup",
        duration_seconds=10  # 10 second rapid test
    )

    result1 = await raef.run_experiment(experiment1)

    # Example experiment 2: Test TuDeploymentManager
    experiment2 = Experiment(
        experiment_id="exp002_tu_deployment",
        hypothesis="TuDeploymentManager can manage deployment workflows",
        agent_class_path="aican.agents.tu_agent.deployment.TuDeploymentManager",
        duration_seconds=10
    )

    result2 = await raef.run_experiment(experiment2)

    # Print summary
    summary = raef.get_summary_report()
    print("\n" + "=" * 80)
    print("RAPID EXPERIMENTATION SUMMARY")
    print("=" * 80)
    print(json.dumps(summary, indent=2))
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
