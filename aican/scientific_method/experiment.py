"""
Experiment Executor

Rapid iteration and experimentation engine with A/B testing capabilities.

Based on:
- AWS SageMaker multi-model hosting
- Firebase A/B testing
- Google Vizier experiment management
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple
from uuid import uuid4
import concurrent.futures
import time

from .h0m import Hypothesis, Measurement, HypothesisStatus


class VariantType(Enum):
    """Type of experiment variant"""
    BASELINE = "A"  # Baseline/control variant
    TREATMENT = "B"  # Treatment/experimental variant


class ExecutionMode(Enum):
    """Execution mode for experiments"""
    PARALLEL = "parallel"  # Run A and B simultaneously
    SEQUENTIAL = "sequential"  # Run A, then B (for destructive tests)
    SHADOW = "shadow"  # Run B without affecting production (metrics only)


@dataclass
class ExperimentConfig:
    """Configuration for an experiment"""
    hypothesis: Hypothesis
    sample_size: int  # Number of samples to collect per variant
    mode: ExecutionMode = ExecutionMode.PARALLEL
    timeout_seconds: int = 300  # 5 minutes default
    max_workers: int = 4  # For parallel execution
    collect_interval_seconds: float = 0.1  # Time between sample collections
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate configuration"""
        if self.sample_size < self.hypothesis.min_samples:
            raise ValueError(
                f"Sample size ({self.sample_size}) must be >= "
                f"hypothesis minimum ({self.hypothesis.min_samples})"
            )
        if self.timeout_seconds <= 0:
            raise ValueError("Timeout must be positive")
        if self.max_workers <= 0:
            raise ValueError("Max workers must be positive")
        if self.collect_interval_seconds <= 0:
            raise ValueError("Collect interval must be positive")


@dataclass
class ExperimentResult:
    """Result from an experiment execution"""
    experiment_id: str
    hypothesis_id: str
    measurements: Dict[str, Tuple[Measurement, Measurement]]  # metric_name -> (A, B)
    execution_time_seconds: float
    samples_collected_a: int
    samples_collected_b: int
    status: str  # "completed", "failed", "timeout", "interrupted"
    error_message: Optional[str] = None
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for persistence"""
        return {
            "experiment_id": self.experiment_id,
            "hypothesis_id": self.hypothesis_id,
            "execution_time_seconds": self.execution_time_seconds,
            "samples_collected_a": self.samples_collected_a,
            "samples_collected_b": self.samples_collected_b,
            "status": self.status,
            "error_message": self.error_message,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "metadata": self.metadata,
            "measurement_count": len(self.measurements),
        }


class ExperimentExecutor:
    """
    Production-grade experiment executor with A/B testing.

    Responsibilities:
    1. Execute experiments with variant A/B testing
    2. Collect measurements ensuring n ≥ min_samples
    3. Support parallel, sequential, and shadow modes
    4. Enforce timeouts and resource limits
    5. Provide circuit breaker functionality
    """

    def __init__(self, circuit_breaker_threshold: float = 0.5):
        """
        Initialize experiment executor.

        Args:
            circuit_breaker_threshold: Error rate threshold to auto-stop (default: 0.5)
        """
        if not (0 < circuit_breaker_threshold <= 1):
            raise ValueError("Circuit breaker threshold must be between 0 and 1")
        self.circuit_breaker_threshold = circuit_breaker_threshold
        self._active_experiments: Dict[str, ExperimentResult] = {}

    def run(
        self,
        config: ExperimentConfig,
        variant_a_func: Callable[[], Dict[str, float]],
        variant_b_func: Callable[[], Dict[str, float]],
        metrics_to_collect: List[str]
    ) -> ExperimentResult:
        """
        Run an experiment with A/B testing.

        Args:
            config: ExperimentConfig with execution parameters
            variant_a_func: Function that executes variant A and returns metrics dict
            variant_b_func: Function that executes variant B and returns metrics dict
            metrics_to_collect: List of metric names to collect

        Returns:
            ExperimentResult with measurements for all metrics

        Raises:
            TimeoutError: If execution exceeds timeout
            RuntimeError: If circuit breaker trips
        """
        experiment_id = f"exp_{uuid4().hex[:16]}"
        started_at = datetime.utcnow()

        # Update hypothesis status
        config.hypothesis.status = HypothesisStatus.ACTIVE

        # Initialize result
        result = ExperimentResult(
            experiment_id=experiment_id,
            hypothesis_id=config.hypothesis.hypothesis_id,
            measurements={},
            execution_time_seconds=0.0,
            samples_collected_a=0,
            samples_collected_b=0,
            status="running",
            started_at=started_at,
            metadata=config.metadata
        )
        self._active_experiments[experiment_id] = result

        try:
            # Execute based on mode
            if config.mode == ExecutionMode.PARALLEL:
                measurements = self._run_parallel(
                    config, variant_a_func, variant_b_func, metrics_to_collect
                )
            elif config.mode == ExecutionMode.SEQUENTIAL:
                measurements = self._run_sequential(
                    config, variant_a_func, variant_b_func, metrics_to_collect
                )
            else:  # SHADOW
                measurements = self._run_shadow(
                    config, variant_a_func, variant_b_func, metrics_to_collect
                )

            # Update result
            completed_at = datetime.utcnow()
            execution_time = (completed_at - started_at).total_seconds()

            result.measurements = measurements
            result.execution_time_seconds = execution_time
            result.samples_collected_a = config.sample_size
            result.samples_collected_b = config.sample_size
            result.status = "completed"
            result.completed_at = completed_at

            # Update hypothesis status
            config.hypothesis.status = HypothesisStatus.PENDING  # Awaiting analysis

            return result

        except TimeoutError as e:
            result.status = "timeout"
            result.error_message = str(e)
            result.completed_at = datetime.utcnow()
            config.hypothesis.status = HypothesisStatus.INCONCLUSIVE
            raise

        except Exception as e:
            result.status = "failed"
            result.error_message = str(e)
            result.completed_at = datetime.utcnow()
            config.hypothesis.status = HypothesisStatus.INCONCLUSIVE
            raise RuntimeError(f"Experiment failed: {e}") from e

        finally:
            # Clean up
            if experiment_id in self._active_experiments:
                del self._active_experiments[experiment_id]

    def _run_parallel(
        self,
        config: ExperimentConfig,
        variant_a_func: Callable[[], Dict[str, float]],
        variant_b_func: Callable[[], Dict[str, float]],
        metrics_to_collect: List[str]
    ) -> Dict[str, Tuple[Measurement, Measurement]]:
        """
        Execute variants A and B in parallel.

        Returns:
            Dict mapping metric_name to (measurement_a, measurement_b)
        """
        start_time = time.time()

        # Initialize storage for samples
        samples_a: Dict[str, List[float]] = {m: [] for m in metrics_to_collect}
        samples_b: Dict[str, List[float]] = {m: [] for m in metrics_to_collect}

        errors_a = 0
        errors_b = 0

        with concurrent.futures.ThreadPoolExecutor(max_workers=config.max_workers) as executor:
            for i in range(config.sample_size):
                # Check timeout
                if time.time() - start_time > config.timeout_seconds:
                    raise TimeoutError(
                        f"Experiment exceeded timeout ({config.timeout_seconds}s)"
                    )

                # Submit both variants
                future_a = executor.submit(self._safe_execute, variant_a_func)
                future_b = executor.submit(self._safe_execute, variant_b_func)

                # Wait for results
                try:
                    metrics_a = future_a.result(timeout=config.timeout_seconds / config.sample_size)
                    if metrics_a is not None:
                        for metric in metrics_to_collect:
                            if metric in metrics_a:
                                samples_a[metric].append(metrics_a[metric])
                    else:
                        errors_a += 1
                except Exception:
                    errors_a += 1

                try:
                    metrics_b = future_b.result(timeout=config.timeout_seconds / config.sample_size)
                    if metrics_b is not None:
                        for metric in metrics_to_collect:
                            if metric in metrics_b:
                                samples_b[metric].append(metrics_b[metric])
                    else:
                        errors_b += 1
                except Exception:
                    errors_b += 1

                # Circuit breaker
                total_samples = i + 1
                error_rate_a = errors_a / total_samples
                error_rate_b = errors_b / total_samples

                if error_rate_a > self.circuit_breaker_threshold:
                    raise RuntimeError(
                        f"Circuit breaker tripped for variant A: "
                        f"error rate {error_rate_a:.2%} > threshold {self.circuit_breaker_threshold:.2%}"
                    )
                if error_rate_b > self.circuit_breaker_threshold:
                    raise RuntimeError(
                        f"Circuit breaker tripped for variant B: "
                        f"error rate {error_rate_b:.2%} > threshold {self.circuit_breaker_threshold:.2%}"
                    )

                # Throttle collection
                time.sleep(config.collect_interval_seconds)

        # Create measurement objects
        measurements = {}
        for metric in metrics_to_collect:
            if samples_a[metric] and samples_b[metric]:
                meas_a = Measurement(
                    metric_name=metric,
                    samples=samples_a[metric],
                    variant=VariantType.BASELINE.value,
                    hypothesis_id=config.hypothesis.hypothesis_id
                )
                meas_b = Measurement(
                    metric_name=metric,
                    samples=samples_b[metric],
                    variant=VariantType.TREATMENT.value,
                    hypothesis_id=config.hypothesis.hypothesis_id
                )
                measurements[metric] = (meas_a, meas_b)

        if not measurements:
            raise RuntimeError("No measurements collected for any metric")

        return measurements

    def _run_sequential(
        self,
        config: ExperimentConfig,
        variant_a_func: Callable[[], Dict[str, float]],
        variant_b_func: Callable[[], Dict[str, float]],
        metrics_to_collect: List[str]
    ) -> Dict[str, Tuple[Measurement, Measurement]]:
        """
        Execute variants A then B sequentially (for destructive tests).

        Returns:
            Dict mapping metric_name to (measurement_a, measurement_b)
        """
        start_time = time.time()

        # Run variant A
        samples_a = self._collect_samples(
            variant_a_func,
            config.sample_size,
            metrics_to_collect,
            config.timeout_seconds / 2,
            config.collect_interval_seconds,
            variant_name="A"
        )

        # Check timeout
        if time.time() - start_time > config.timeout_seconds:
            raise TimeoutError(f"Experiment exceeded timeout ({config.timeout_seconds}s)")

        # Run variant B
        samples_b = self._collect_samples(
            variant_b_func,
            config.sample_size,
            metrics_to_collect,
            config.timeout_seconds / 2,
            config.collect_interval_seconds,
            variant_name="B"
        )

        # Create measurement objects
        measurements = {}
        for metric in metrics_to_collect:
            if samples_a[metric] and samples_b[metric]:
                meas_a = Measurement(
                    metric_name=metric,
                    samples=samples_a[metric],
                    variant=VariantType.BASELINE.value,
                    hypothesis_id=config.hypothesis.hypothesis_id
                )
                meas_b = Measurement(
                    metric_name=metric,
                    samples=samples_b[metric],
                    variant=VariantType.TREATMENT.value,
                    hypothesis_id=config.hypothesis.hypothesis_id
                )
                measurements[metric] = (meas_a, meas_b)

        if not measurements:
            raise RuntimeError("No measurements collected for any metric")

        return measurements

    def _run_shadow(
        self,
        config: ExperimentConfig,
        variant_a_func: Callable[[], Dict[str, float]],
        variant_b_func: Callable[[], Dict[str, float]],
        metrics_to_collect: List[str]
    ) -> Dict[str, Tuple[Measurement, Measurement]]:
        """
        Run B in shadow mode (production uses A, but B metrics are collected).

        Returns:
            Dict mapping metric_name to (measurement_a, measurement_b)
        """
        # For shadow mode, we run both but B results don't affect production
        # Implementation is same as parallel, but calling code should only use A results
        return self._run_parallel(config, variant_a_func, variant_b_func, metrics_to_collect)

    def _collect_samples(
        self,
        func: Callable[[], Dict[str, float]],
        sample_size: int,
        metrics: List[str],
        timeout: float,
        interval: float,
        variant_name: str
    ) -> Dict[str, List[float]]:
        """
        Collect samples from a variant function.

        Returns:
            Dict mapping metric_name to list of samples
        """
        start_time = time.time()
        samples: Dict[str, List[float]] = {m: [] for m in metrics}
        errors = 0

        for i in range(sample_size):
            # Check timeout
            if time.time() - start_time > timeout:
                raise TimeoutError(f"Variant {variant_name} exceeded timeout ({timeout}s)")

            # Execute function
            result = self._safe_execute(func)
            if result is not None:
                for metric in metrics:
                    if metric in result:
                        samples[metric].append(result[metric])
            else:
                errors += 1

            # Circuit breaker
            error_rate = errors / (i + 1)
            if error_rate > self.circuit_breaker_threshold:
                raise RuntimeError(
                    f"Circuit breaker tripped for variant {variant_name}: "
                    f"error rate {error_rate:.2%} > threshold {self.circuit_breaker_threshold:.2%}"
                )

            # Throttle
            time.sleep(interval)

        return samples

    def _safe_execute(
        self,
        func: Callable[[], Dict[str, float]]
    ) -> Optional[Dict[str, float]]:
        """
        Safely execute a function, catching exceptions.

        Returns:
            Function result or None if exception
        """
        try:
            return func()
        except Exception:
            return None

    def get_active_experiments(self) -> List[ExperimentResult]:
        """
        Get list of currently active experiments.

        Returns:
            List of ExperimentResult objects for active experiments
        """
        return list(self._active_experiments.values())

    def cancel_experiment(self, experiment_id: str) -> bool:
        """
        Cancel an active experiment.

        Args:
            experiment_id: ID of experiment to cancel

        Returns:
            True if cancelled, False if not found
        """
        if experiment_id in self._active_experiments:
            result = self._active_experiments[experiment_id]
            result.status = "interrupted"
            result.error_message = "Cancelled by user"
            result.completed_at = datetime.utcnow()
            del self._active_experiments[experiment_id]
            return True
        return False
