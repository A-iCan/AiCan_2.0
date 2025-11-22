"""Tests for Baseline Metrics System (P0 #2)

Tests the complete baseline metrics lifecycle:
1. Creating baselines from initial metrics
2. Recording measurements against baselines
3. Retrieving baselines for regression detection
4. Calculating metric deltas
5. Exporting/importing for persistence
"""

import pytest
from datetime import datetime, timezone
from aican.dev_science_method.baseline_metrics import (
    MetricsSnapshot,
    BaselineMetric,
    BaselineRecord,
    BaselineMetricsStore,
    get_baseline_store
)


@pytest.fixture
def metrics_store():
    """Create fresh baseline metrics store for each test"""
    return BaselineMetricsStore()


@pytest.fixture
def sample_metrics():
    """Sample metrics for testing"""
    return {
        "error_rate_percent": 1.0,
        "latency_p95_ms": 5000.0,
        "cost_per_request_dollars": 0.10,
        "success_rate_percent": 99.0,
        "validation_score_percent": 100.0
    }


@pytest.fixture
def sample_snapshot():
    """Sample metrics snapshot"""
    return MetricsSnapshot(
        error_rate_percent=1.0,
        latency_p95_ms=5000.0,
        cost_per_request_dollars=0.10,
        success_rate_percent=99.0,
        validation_score_percent=100.0
    )


class TestMetricsSnapshot:
    """Test MetricsSnapshot dataclass"""

    def test_snapshot_creation(self, sample_snapshot):
        """Test creating metrics snapshot"""
        assert sample_snapshot.error_rate_percent == 1.0
        assert sample_snapshot.latency_p95_ms == 5000.0
        assert sample_snapshot.timestamp is not None

    def test_snapshot_to_dict(self, sample_snapshot):
        """Test converting snapshot to dict (timestamp excluded)"""
        d = sample_snapshot.to_dict()
        assert "timestamp" not in d
        assert d["error_rate_percent"] == 1.0
        assert d["latency_p95_ms"] == 5000.0


class TestBaselineMetric:
    """Test BaselineMetric dataclass"""

    def test_baseline_metric_creation(self):
        """Test creating baseline metric"""
        metric = BaselineMetric(
            metric_name="error_rate_percent",
            baseline_value=1.0
        )
        assert metric.metric_name == "error_rate_percent"
        assert metric.baseline_value == 1.0
        assert metric.created_at is not None


class TestBaselineRecord:
    """Test BaselineRecord dataclass"""

    def test_baseline_record_creation(self):
        """Test creating baseline record"""
        record = BaselineRecord(
            baseline_id="baseline_001",
            workflow_type="api_request"
        )
        assert record.baseline_id == "baseline_001"
        assert record.workflow_type == "api_request"
        assert record.is_active is True

    def test_baseline_record_to_dict(self):
        """Test converting baseline to dict"""
        record = BaselineRecord(
            baseline_id="baseline_001",
            workflow_type="api_request"
        )
        d = record.to_dict()
        assert d["baseline_id"] == "baseline_001"
        assert d["workflow_type"] == "api_request"
        assert d["is_active"] is True


class TestBaselineMetricsStore:
    """Test BaselineMetricsStore functionality"""

    def test_store_creation(self, metrics_store):
        """Test creating baseline metrics store"""
        assert metrics_store is not None
        assert len(metrics_store.baselines) == 0
        assert len(metrics_store.measurement_history) == 0

    def test_create_baseline(self, metrics_store, sample_metrics):
        """Test creating baseline from initial metrics"""
        baseline = metrics_store.create_baseline(
            baseline_id="api_baseline_001",
            workflow_type="api_request",
            initial_metrics=sample_metrics
        )

        assert baseline.baseline_id == "api_baseline_001"
        assert baseline.workflow_type == "api_request"
        assert len(baseline.metrics) == 5
        assert baseline.measurement_count == 1
        assert "api_baseline_001" in metrics_store.baselines

    def test_create_baseline_with_environment(self, metrics_store, sample_metrics):
        """Test creating baseline with environment/branch"""
        baseline = metrics_store.create_baseline(
            baseline_id="api_baseline_prod",
            workflow_type="api_request",
            initial_metrics=sample_metrics,
            environment="production",
            branch="main",
            description="Production API baseline"
        )

        assert baseline.environment == "production"
        assert baseline.branch == "main"
        assert baseline.description == "Production API baseline"

    def test_get_baseline(self, metrics_store, sample_metrics):
        """Test retrieving baseline by ID"""
        metrics_store.create_baseline(
            baseline_id="test_baseline",
            workflow_type="test",
            initial_metrics=sample_metrics
        )

        baseline = metrics_store.get_baseline("test_baseline")
        assert baseline is not None
        assert baseline.baseline_id == "test_baseline"

    def test_get_baseline_not_found(self, metrics_store):
        """Test retrieving non-existent baseline"""
        baseline = metrics_store.get_baseline("nonexistent")
        assert baseline is None

    def test_find_baseline_by_workflow_type(self, metrics_store, sample_metrics):
        """Test finding baseline by workflow type"""
        metrics_store.create_baseline(
            baseline_id="api_001",
            workflow_type="api_request",
            initial_metrics=sample_metrics,
            environment="production",
            branch="main"
        )

        baseline = metrics_store.find_baseline(
            workflow_type="api_request",
            environment="production",
            branch="main"
        )
        assert baseline is not None
        assert baseline.baseline_id == "api_001"

    def test_find_baseline_with_different_environment(self, metrics_store, sample_metrics):
        """Test that find_baseline respects environment"""
        metrics_store.create_baseline(
            baseline_id="api_prod",
            workflow_type="api_request",
            initial_metrics=sample_metrics,
            environment="production"
        )

        # Should not find when looking for staging
        baseline = metrics_store.find_baseline(
            workflow_type="api_request",
            environment="staging"
        )
        assert baseline is None

    def test_record_measurement(self, metrics_store, sample_metrics, sample_snapshot):
        """Test recording measurement against baseline"""
        metrics_store.create_baseline(
            baseline_id="test_baseline",
            workflow_type="test",
            initial_metrics=sample_metrics
        )

        # Record measurement
        success = metrics_store.record_measurement(
            baseline_id="test_baseline",
            metrics_snapshot=sample_snapshot
        )

        assert success is True
        baseline = metrics_store.get_baseline("test_baseline")
        assert baseline.measurement_count == 2  # Initial + 1 recorded

    def test_record_measurement_invalid_baseline(self, metrics_store, sample_snapshot):
        """Test recording measurement for non-existent baseline"""
        success = metrics_store.record_measurement(
            baseline_id="nonexistent",
            metrics_snapshot=sample_snapshot
        )
        assert success is False

    def test_measurement_history(self, metrics_store, sample_metrics):
        """Test retrieving measurement history"""
        metrics_store.create_baseline(
            baseline_id="test_baseline",
            workflow_type="test",
            initial_metrics=sample_metrics
        )

        # Record multiple measurements
        for i in range(3):
            snapshot = MetricsSnapshot(
                error_rate_percent=1.0 + i * 0.1,
                latency_p95_ms=5000.0 + i * 100,
                cost_per_request_dollars=0.10,
                success_rate_percent=99.0,
                validation_score_percent=100.0
            )
            metrics_store.record_measurement("test_baseline", snapshot)

        history = metrics_store.get_measurement_history("test_baseline")
        assert len(history) == 3

    def test_calculate_metrics_delta_no_change(self, metrics_store, sample_metrics):
        """Test delta calculation when metrics unchanged"""
        metrics_store.create_baseline(
            baseline_id="test_baseline",
            workflow_type="test",
            initial_metrics=sample_metrics
        )

        deltas = metrics_store.calculate_metrics_delta(
            baseline_id="test_baseline",
            current_metrics=sample_metrics
        )

        # Deltas should be 0 (no change)
        for metric_name, delta in deltas.items():
            assert delta == 0.0, f"{metric_name} delta should be 0"

    def test_calculate_metrics_delta_increase(self, metrics_store, sample_metrics):
        """Test delta calculation with metric increase"""
        metrics_store.create_baseline(
            baseline_id="test_baseline",
            workflow_type="test",
            initial_metrics=sample_metrics
        )

        # 20% increase in error rate
        current_metrics = sample_metrics.copy()
        current_metrics["error_rate_percent"] = 1.2  # 1.0 * 1.2

        deltas = metrics_store.calculate_metrics_delta(
            baseline_id="test_baseline",
            current_metrics=current_metrics
        )

        assert abs(deltas["error_rate_percent"] - 20.0) < 0.01

    def test_calculate_metrics_delta_decrease(self, metrics_store, sample_metrics):
        """Test delta calculation with metric decrease"""
        metrics_store.create_baseline(
            baseline_id="test_baseline",
            workflow_type="test",
            initial_metrics=sample_metrics
        )

        # 10% decrease in latency
        current_metrics = sample_metrics.copy()
        current_metrics["latency_p95_ms"] = 4500.0  # 5000 * 0.9

        deltas = metrics_store.calculate_metrics_delta(
            baseline_id="test_baseline",
            current_metrics=current_metrics
        )

        assert abs(deltas["latency_p95_ms"] - (-10.0)) < 0.01

    def test_export_baselines(self, metrics_store, sample_metrics):
        """Test exporting baselines to JSON format"""
        metrics_store.create_baseline(
            baseline_id="baseline_001",
            workflow_type="api_request",
            initial_metrics=sample_metrics
        )

        exported = metrics_store.export_baselines()

        assert "baselines" in exported
        assert "measurement_history" in exported
        assert "exported_at" in exported
        assert "baseline_001" in exported["baselines"]

    def test_import_baselines(self, sample_metrics):
        """Test importing baselines from exported format"""
        # Create and export baselines
        store1 = BaselineMetricsStore()
        store1.create_baseline(
            baseline_id="baseline_001",
            workflow_type="api_request",
            initial_metrics=sample_metrics
        )
        exported = store1.export_baselines()

        # Import to new store
        store2 = BaselineMetricsStore()
        success = store2.import_baselines(exported)

        assert success is True
        baseline = store2.get_baseline("baseline_001")
        assert baseline is not None
        assert baseline.workflow_type == "api_request"

    def test_get_stats(self, metrics_store, sample_metrics):
        """Test getting store statistics"""
        metrics_store.create_baseline(
            baseline_id="api_001",
            workflow_type="api_request",
            initial_metrics=sample_metrics,
            environment="production"
        )
        metrics_store.create_baseline(
            baseline_id="api_002",
            workflow_type="api_request",
            initial_metrics=sample_metrics,
            environment="staging"
        )

        stats = metrics_store.get_stats()

        assert stats["total_baselines"] == 2
        assert stats["active_baselines"] == 2
        assert "api_request" in stats["workflow_types"]
        assert "production" in stats["environments"]
        assert "staging" in stats["environments"]

    def test_baseline_moving_average(self, metrics_store, sample_metrics):
        """Test that measurements update baseline via moving average"""
        # Create baseline with initial metrics
        metrics_store.create_baseline(
            baseline_id="test_baseline",
            workflow_type="test",
            initial_metrics={"error_rate_percent": 1.0}
        )

        baseline = metrics_store.get_baseline("test_baseline")
        assert baseline.metrics["error_rate_percent"].baseline_value == 1.0

        # Record measurement with higher error rate
        snapshot = MetricsSnapshot(
            error_rate_percent=3.0,
            latency_p95_ms=5000.0,
            cost_per_request_dollars=0.10,
            success_rate_percent=99.0,
            validation_score_percent=100.0
        )
        metrics_store.record_measurement("test_baseline", snapshot)

        # Baseline should be average: (1.0 + 3.0) / 2 = 2.0
        baseline = metrics_store.get_baseline("test_baseline")
        assert abs(baseline.metrics["error_rate_percent"].baseline_value - 2.0) < 0.01

    def test_singleton_instance(self):
        """Test singleton get_baseline_store() function"""
        store1 = get_baseline_store()
        store2 = get_baseline_store()

        # Should be same instance
        assert store1 is store2


class TestBaselineIntegration:
    """Integration tests for baseline system"""

    def test_complete_baseline_lifecycle(self, metrics_store, sample_metrics):
        """Test complete baseline creation, measurement, and comparison"""
        # 1. Create baseline
        baseline = metrics_store.create_baseline(
            baseline_id="api_prod_v1",
            workflow_type="api_request",
            initial_metrics=sample_metrics,
            environment="production",
            description="Initial API baseline"
        )
        assert baseline is not None

        # 2. Record measurements
        for i in range(5):
            snapshot = MetricsSnapshot(
                error_rate_percent=1.0 + (i * 0.1),
                latency_p95_ms=5000.0 + (i * 50),
                cost_per_request_dollars=0.10,
                success_rate_percent=99.0 - (i * 0.1),
                validation_score_percent=100.0
            )
            success = metrics_store.record_measurement("api_prod_v1", snapshot)
            assert success is True

        # 3. Verify baseline was updated
        updated_baseline = metrics_store.get_baseline("api_prod_v1")
        assert updated_baseline.measurement_count == 6  # Initial + 5 measurements

        # 4. Test finding baseline by workflow type
        found = metrics_store.find_baseline(
            workflow_type="api_request",
            environment="production"
        )
        assert found is not None
        assert found.baseline_id == "api_prod_v1"

        # 5. Calculate deltas for current metrics
        current = {
            "error_rate_percent": 1.5,  # Should be positive delta
            "latency_p95_ms": 5200.0,
            "cost_per_request_dollars": 0.10,
            "success_rate_percent": 98.8,
            "validation_score_percent": 100.0
        }
        deltas = metrics_store.calculate_metrics_delta(
            baseline_id="api_prod_v1",
            current_metrics=current
        )
        assert len(deltas) > 0

    def test_multiple_baselines_for_different_workflows(self, metrics_store):
        """Test managing multiple baselines for different workflow types"""
        api_metrics = {
            "error_rate_percent": 1.0,
            "latency_p95_ms": 5000.0,
            "cost_per_request_dollars": 0.10,
            "success_rate_percent": 99.0,
            "validation_score_percent": 100.0
        }

        pipeline_metrics = {
            "error_rate_percent": 0.5,
            "latency_p95_ms": 120000.0,  # Longer timeout for pipelines
            "cost_per_request_dollars": 1.00,
            "success_rate_percent": 99.5,
            "validation_score_percent": 100.0
        }

        # Create baselines for different workflows
        api_baseline = metrics_store.create_baseline(
            baseline_id="api_001",
            workflow_type="api_request",
            initial_metrics=api_metrics
        )
        pipeline_baseline = metrics_store.create_baseline(
            baseline_id="pipeline_001",
            workflow_type="data_pipeline",
            initial_metrics=pipeline_metrics
        )

        assert api_baseline.workflow_type == "api_request"
        assert pipeline_baseline.workflow_type == "data_pipeline"

        # Should find each by type
        api_found = metrics_store.find_baseline(workflow_type="api_request")
        pipeline_found = metrics_store.find_baseline(workflow_type="data_pipeline")

        assert api_found.baseline_id == "api_001"
        assert pipeline_found.baseline_id == "pipeline_001"


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
