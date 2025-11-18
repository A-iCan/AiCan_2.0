"""
AiCan Dev Scientific Method Framework
Rapid experimentation with AI-speed iteration and zero regression guardrails

Think of it like neural network training:
- Generate many hypotheses
- Test rapidly
- Keep what works (NNP ≥ 0.70)
- Prune what doesn't (NNP < 0.40)
- Integrate middle ground (0.40 ≤ NNP < 0.70)

Framework: H0M (Hypothesis-Outcome-Measurement) + KIO (Keep-Integrate-Omit)
"""

import asyncio
import json
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any
import statistics


class ExperimentStatus(Enum):
    """Experiment lifecycle status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    VALIDATED = "validated"


class DecisionCategory(Enum):
    """KIO decision categories based on NNP score"""
    KEEP = "keep"  # NNP ≥ 0.70
    INTEGRATE = "integrate"  # 0.40 ≤ NNP < 0.70
    OMIT = "omit"  # NNP < 0.40


@dataclass
class HypothesisDefinition:
    """H0M Hypothesis structure"""
    hypothesis_id: str
    statement: str  # "If X, then Y"
    baseline_metric: float
    target_metric: float
    success_criteria: str
    measurement_method: str
    priority: str  # P0, P1, P2, P3
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class ExperimentResult:
    """Measurement outcome with statistical validation"""
    hypothesis_id: str
    measurements: List[float]
    mean: float
    std_dev: float
    median: float
    p95: float
    sample_size: int
    baseline: float
    improvement_pct: float
    statistical_significance: bool  # p < 0.05
    
    @classmethod
    def from_measurements(cls, hypothesis_id: str, measurements: List[float], baseline: float):
        """Calculate statistics from raw measurements"""
        n = len(measurements)
        mean = statistics.mean(measurements)
        std_dev = statistics.stdev(measurements) if n > 1 else 0
        median = statistics.median(measurements)
        p95 = sorted(measurements)[int(0.95 * n)] if n > 0 else 0
        improvement = ((baseline - mean) / baseline * 100) if baseline > 0 else 0
        
        # Simple t-test for statistical significance
        # In practice, use scipy.stats.ttest_ind
        sig = abs(improvement) > 10  # Simplified: >10% change considered significant
        
        return cls(
            hypothesis_id=hypothesis_id,
            measurements=measurements,
            mean=mean,
            std_dev=std_dev,
            median=median,
            p95=p95,
            sample_size=n,
            baseline=baseline,
            improvement_pct=improvement,
            statistical_significance=sig
        )


@dataclass
class NNPCalculation:
    """Net New Positive score calculation"""
    hypothesis_id: str
    positive_evidence: List[str]
    negative_evidence: List[str]
    positive_score: float
    negative_score: float
    nnp_score: float
    decision: DecisionCategory
    confidence: float
    
    @classmethod
    def calculate(cls, hypothesis_id: str, positive: List[str], negative: List[str]):
        """Calculate NNP score and determine KIO decision"""
        pos_score = len(positive) * 0.1  # Simple scoring: each piece = 0.1
        neg_score = len(negative) * 0.1
        total = pos_score + neg_score
        nnp = (pos_score - neg_score) / total if total > 0 else 0
        
        # Apply conservative multiplier for integration overhead
        nnp_adjusted = nnp * 0.90
        
        # KIO decision
        if nnp_adjusted >= 0.70:
            decision = DecisionCategory.KEEP
        elif nnp_adjusted >= 0.40:
            decision = DecisionCategory.INTEGRATE
        else:
            decision = DecisionCategory.OMIT
        
        confidence = min(total / 10.0, 1.0)  # Confidence based on evidence count
        
        return cls(
            hypothesis_id=hypothesis_id,
            positive_evidence=positive,
            negative_evidence=negative,
            positive_score=pos_score,
            negative_score=neg_score,
            nnp_score=nnp_adjusted,
            decision=decision,
            confidence=confidence
        )


@dataclass
class Experiment:
    """Complete experiment with H0M + KIO framework"""
    hypothesis: HypothesisDefinition
    status: ExperimentStatus
    result: Optional[ExperimentResult] = None
    nnp: Optional[NNPCalculation] = None
    duration_seconds: float = 0
    error_message: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None


class RapidExperimentFramework:
    """
    Rapid experimentation framework for AiCan Dev Scientific Method
    
    Features:
    - Parallel hypothesis testing
    - Statistical validation
    - NNP-based decision making
    - Regression prevention guardrails
    - Experiment tracking and persistence
    """
    
    def __init__(self, experiment_dir: Path = Path("experiments/results")):
        self.experiment_dir = experiment_dir
        self.experiment_dir.mkdir(parents=True, exist_ok=True)
        self.experiments: Dict[str, Experiment] = {}
        self.regression_baseline: Dict[str, float] = {}
    
    def register_hypothesis(
        self,
        hypothesis_id: str,
        statement: str,
        baseline_metric: float,
        target_metric: float,
        success_criteria: str,
        measurement_method: str,
        priority: str = "P1"
    ) -> Experiment:
        """Register a new hypothesis for testing"""
        hypothesis = HypothesisDefinition(
            hypothesis_id=hypothesis_id,
            statement=statement,
            baseline_metric=baseline_metric,
            target_metric=target_metric,
            success_criteria=success_criteria,
            measurement_method=measurement_method,
            priority=priority
        )
        
        experiment = Experiment(
            hypothesis=hypothesis,
            status=ExperimentStatus.PENDING
        )
        
        self.experiments[hypothesis_id] = experiment
        self._save_experiment(experiment)
        
        return experiment
    
    async def run_experiment(
        self,
        hypothesis_id: str,
        test_function: Callable,
        sample_size: int = 30,
        positive_evidence: List[str] = None,
        negative_evidence: List[str] = None
    ) -> Experiment:
        """
        Run experiment with statistical validation
        
        Args:
            hypothesis_id: Unique hypothesis identifier
            test_function: Async function that returns a measurement
            sample_size: Number of samples to collect (default: 30 for statistical significance)
            positive_evidence: List of positive evidence points
            negative_evidence: List of negative evidence points
        
        Returns:
            Completed experiment with results and NNP decision
        """
        if hypothesis_id not in self.experiments:
            raise ValueError(f"Hypothesis {hypothesis_id} not registered")
        
        experiment = self.experiments[hypothesis_id]
        experiment.status = ExperimentStatus.RUNNING
        start_time = time.time()
        
        try:
            # Collect measurements
            measurements = []
            for i in range(sample_size):
                measurement = await test_function()
                measurements.append(measurement)
            
            # Calculate statistics
            result = ExperimentResult.from_measurements(
                hypothesis_id=hypothesis_id,
                measurements=measurements,
                baseline=experiment.hypothesis.baseline_metric
            )
            experiment.result = result
            
            # Calculate NNP score
            nnp = NNPCalculation.calculate(
                hypothesis_id=hypothesis_id,
                positive=positive_evidence or [],
                negative=negative_evidence or []
            )
            experiment.nnp = nnp
            
            # Regression check
            if self._regression_detected(hypothesis_id, result.mean):
                raise ValueError(f"REGRESSION DETECTED: {hypothesis_id}")
            
            experiment.status = ExperimentStatus.COMPLETED
            experiment.completed_at = datetime.now()
            
        except Exception as e:
            experiment.status = ExperimentStatus.FAILED
            experiment.error_message = str(e)
            raise
        
        finally:
            experiment.duration_seconds = time.time() - start_time
            self._save_experiment(experiment)
        
        return experiment
    
    def run_parallel_experiments(
        self,
        experiment_configs: List[Dict[str, Any]]
    ) -> List[Experiment]:
        """
        Run multiple experiments in parallel for AI-speed iteration
        
        Args:
            experiment_configs: List of experiment configurations
        
        Returns:
            List of completed experiments
        """
        async def run_all():
            tasks = []
            for config in experiment_configs:
                task = self.run_experiment(**config)
                tasks.append(task)
            return await asyncio.gather(*tasks, return_exceptions=True)
        
        return asyncio.run(run_all())
    
    def _regression_detected(self, hypothesis_id: str, new_value: float) -> bool:
        """
        Check if new value represents regression from baseline
        
        Guardrail: Prevent worse performance than baseline
        """
        if hypothesis_id not in self.regression_baseline:
            self.regression_baseline[hypothesis_id] = new_value
            return False
        
        baseline = self.regression_baseline[hypothesis_id]
        # Allow 5% tolerance for noise
        return new_value > baseline * 1.05
    
    def _save_experiment(self, experiment: Experiment):
        """Persist experiment to disk"""
        file_path = self.experiment_dir / f"{experiment.hypothesis.hypothesis_id}.json"
        
        # Convert to dict for JSON serialization
        data = {
            "hypothesis": asdict(experiment.hypothesis),
            "status": experiment.status.value,
            "result": asdict(experiment.result) if experiment.result else None,
            "nnp": asdict(experiment.nnp) if experiment.nnp else None,
            "duration_seconds": experiment.duration_seconds,
            "error_message": experiment.error_message,
            "created_at": experiment.created_at.isoformat(),
            "completed_at": experiment.completed_at.isoformat() if experiment.completed_at else None
        }
        
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)
    
    def get_results_summary(self) -> Dict[str, Any]:
        """Get summary of all experiments"""
        total = len(self.experiments)
        completed = sum(1 for e in self.experiments.values() if e.status == ExperimentStatus.COMPLETED)
        failed = sum(1 for e in self.experiments.values() if e.status == ExperimentStatus.FAILED)
        
        keep_count = sum(
            1 for e in self.experiments.values()
            if e.nnp and e.nnp.decision == DecisionCategory.KEEP
        )
        integrate_count = sum(
            1 for e in self.experiments.values()
            if e.nnp and e.nnp.decision == DecisionCategory.INTEGRATE
        )
        omit_count = sum(
            1 for e in self.experiments.values()
            if e.nnp and e.nnp.decision == DecisionCategory.OMIT
        )
        
        return {
            "total_experiments": total,
            "completed": completed,
            "failed": failed,
            "success_rate": completed / total if total > 0 else 0,
            "decisions": {
                "keep": keep_count,
                "integrate": integrate_count,
                "omit": omit_count
            }
        }
    
    def print_results(self):
        """Print formatted results"""
        print("\n" + "=" * 80)
        print("RAPID EXPERIMENT FRAMEWORK - RESULTS SUMMARY")
        print("=" * 80)
        
        summary = self.get_results_summary()
        print(f"\n📊 Experiment Statistics:")
        print(f"   Total Experiments: {summary['total_experiments']}")
        print(f"   Completed: {summary['completed']}")
        print(f"   Failed: {summary['failed']}")
        print(f"   Success Rate: {summary['success_rate']:.1%}")
        
        print(f"\n🎯 KIO Decisions:")
        print(f"   KEEP (NNP ≥ 0.70): {summary['decisions']['keep']}")
        print(f"   INTEGRATE (0.40 ≤ NNP < 0.70): {summary['decisions']['integrate']}")
        print(f"   OMIT (NNP < 0.40): {summary['decisions']['omit']}")
        
        print(f"\n📋 Experiment Details:")
        for exp_id, exp in self.experiments.items():
            print(f"\n   {exp_id}:")
            print(f"      Status: {exp.status.value}")
            if exp.result:
                print(f"      Mean: {exp.result.mean:.2f}")
                print(f"      Improvement: {exp.result.improvement_pct:.1f}%")
            if exp.nnp:
                print(f"      NNP Score: {exp.nnp.nnp_score:.2f}")
                print(f"      Decision: {exp.nnp.decision.value.upper()}")
        
        print("\n" + "=" * 80)


# Example usage
if __name__ == "__main__":
    # Create framework
    framework = RapidExperimentFramework()
    
    # Register H1 hypothesis
    framework.register_hypothesis(
        hypothesis_id="H1_setup_script",
        statement="If we create setup script, then setup time decreases by 80%",
        baseline_metric=323,  # 5m 23s in seconds
        target_metric=60,  # < 1m target
        success_criteria="Setup time < 60 seconds with 100% verification pass",
        measurement_method="time ./scripts/setup_environment.sh",
        priority="P0"
    )
    
    # Register H4 hypothesis
    framework.register_hypothesis(
        hypothesis_id="H4_teardown_fix",
        statement="If we fix async cleanup, then errors decrease from 83 to 0",
        baseline_metric=83,  # 83 teardown errors
        target_metric=0,  # 0 errors target
        success_criteria="Test errors = 0",
        measurement_method="pytest tests/test_88_comprehensive.py --tb=no",
        priority="P1"
    )
    
    print("✅ Rapid Experiment Framework initialized")
    print(f"   Experiments registered: {len(framework.experiments)}")
    print(f"   Results directory: {framework.experiment_dir}")
