"""
Pytest Configuration for TAA Quality Gate Testing

Based on PyTest-ML 2.0 (January 2025) AI-specific testing patterns.
Provides fixtures for LLM evaluation, performance testing, and quality validation.
"""

import pytest
import time
from typing import Dict, Any, List
from unittest.mock import MagicMock

from .quality_gate import (
    QualityGate,
    QualityThreshold,
    MetricType,
    create_quality_gate,
)


@pytest.fixture
def quality_gate():
    """Provide a default quality gate instance."""
    return create_quality_gate()


@pytest.fixture
def custom_quality_gate():
    """Provide a factory for custom quality gate configurations."""

    def _create_gate(thresholds: List[QualityThreshold] = None, auto_remediation: bool = False):
        return create_quality_gate(
            custom_thresholds=thresholds,
            enable_auto_remediation=auto_remediation,
        )

    return _create_gate


@pytest.fixture
def passing_measurements() -> Dict[str, float]:
    """
    Fixture providing measurements that pass all quality gates.

    Follows Google MLOps and AWS best practices:
    - Latency < 5s
    - Delivery rate >= 95%
    - Accuracy >= 95%
    - Error rate < 5%
    - Hallucination rate < 5%
    """
    return {
        "latency": 1200.0,  # 1.2s (well under 5s limit)
        "delivery_rate": 96.5,  # 96.5% (above 95% threshold)
        "accuracy": 97.0,  # 97% (above 95% threshold)
        "error_rate": 2.0,  # 2% (below 5% limit)
        "hallucination_rate": 1.5,  # 1.5% (below 5% limit)
        "coherence": 0.92,  # 92% coherence
        "relevance": 0.88,  # 88% relevance
    }


@pytest.fixture
def failing_latency_measurements() -> Dict[str, float]:
    """
    Fixture providing measurements with latency violation.

    Simulates P95 latency exceeding 5s threshold.
    """
    return {
        "latency": 6500.0,  # 6.5s (exceeds 5s limit) ✗
        "delivery_rate": 96.5,  # 96.5% ✓
        "accuracy": 97.0,  # 97% ✓
    }


@pytest.fixture
def failing_delivery_measurements() -> Dict[str, float]:
    """
    Fixture providing measurements with delivery rate violation.

    Simulates the 94.2% delivery rate failure from the directive.
    """
    return {
        "latency": 1200.0,  # 1.2s ✓
        "delivery_rate": 94.2,  # 94.2% (below 95% threshold) ✗
        "accuracy": 96.0,  # 96% ✓
    }


@pytest.fixture
def failing_hallucination_measurements() -> Dict[str, float]:
    """
    Fixture providing measurements with high hallucination rate.

    Critical for LLM quality assurance per OpenAI Evals + Salesforce SF Eval.
    """
    return {
        "latency": 1200.0,  # 1.2s ✓
        "delivery_rate": 96.5,  # 96.5% ✓
        "hallucination_rate": 8.5,  # 8.5% (exceeds 5% limit) ✗
    }


@pytest.fixture
def integrate_measurements() -> Dict[str, float]:
    """
    Fixture providing measurements in INTEGRATE range (NNP 0.40-0.69).

    Should trigger iterative improvement cycle.
    """
    return {
        "latency": 1200.0,  # ✓
        "delivery_rate": 96.0,  # ✓
        "coherence": 0.50,  # Marginal (below 0.80) but not critical
        "relevance": 0.45,  # Marginal (below 0.80) but not critical
    }


@pytest.fixture
def mock_llm_evaluator():
    """
    Mock LLM evaluator for testing LLM-specific metrics.

    Based on OpenAI Evals and Salesforce SF Eval patterns.
    """

    class MockLLMEvaluator:
        def __init__(self):
            self.call_count = 0
            self.responses = []

        def evaluate_coherence(self, text: str) -> float:
            """Evaluate text coherence (0.0-1.0)."""
            self.call_count += 1
            # Simple heuristic: longer text = more coherent
            score = min(len(text.split()) / 100.0, 1.0)
            self.responses.append({"method": "coherence", "score": score})
            return score

        def evaluate_relevance(self, query: str, response: str) -> float:
            """Evaluate response relevance to query (0.0-1.0)."""
            self.call_count += 1
            # Simple heuristic: keyword overlap
            query_words = set(query.lower().split())
            response_words = set(response.lower().split())
            overlap = len(query_words & response_words)
            score = min(overlap / max(len(query_words), 1), 1.0)
            self.responses.append({"method": "relevance", "score": score})
            return score

        def detect_hallucination(self, text: str, ground_truth: str) -> bool:
            """Detect if text contains hallucinations."""
            self.call_count += 1
            # Simple heuristic: check for contradictions
            is_hallucination = "false" in text.lower() and "true" in ground_truth.lower()
            self.responses.append({"method": "hallucination", "detected": is_hallucination})
            return is_hallucination

    return MockLLMEvaluator()


@pytest.fixture
def performance_timer():
    """
    Timer fixture for performance testing.

    Validates P95 latency < 5s requirement.
    """

    class Timer:
        def __init__(self):
            self.start_time = None
            self.end_time = None

        def start(self):
            self.start_time = time.perf_counter()

        def stop(self):
            self.end_time = time.perf_counter()

        def elapsed_ms(self) -> float:
            if self.start_time is None or self.end_time is None:
                return 0.0
            return (self.end_time - self.start_time) * 1000

        def assert_under_threshold(self, threshold_ms: float = 5000.0):
            elapsed = self.elapsed_ms()
            assert elapsed < threshold_ms, f"Performance violation: {elapsed:.2f}ms > {threshold_ms}ms"

    return Timer()


@pytest.fixture
def mlops_metadata() -> Dict[str, Any]:
    """
    Provide MLOps metadata for traceability.

    Based on Google MLOps Level 2 and AWS multi-account strategy.
    """
    return {
        "environment": "test",  # experimentation | dev | test | prod
        "model_version": "v1.0.0",
        "deployment_id": "test-deploy-001",
        "timestamp": time.time(),
        "framework": "pytest-ml-2.0",
        "sop_version": "v25.1",
    }


# PyTest-ML 2.0 style markers
def pytest_configure(config):
    """Register custom markers for AI/ML testing."""
    config.addinivalue_line("markers", "mlops: MLOps quality gate tests")
    config.addinivalue_line("markers", "llm: LLM-specific evaluation tests")
    config.addinivalue_line("markers", "performance: Performance and latency tests")
    config.addinivalue_line("markers", "critical: Critical quality metrics (blocks deployment)")
    config.addinivalue_line("markers", "nnp: NNP (Net Negative Prevention) scoring tests")
