"""Regression detector for identifying performance degradation."""


class RegressionDetector:
    """Detects performance regressions in metrics."""

    def __init__(self, baseline_threshold=0.95):
        self.baseline_threshold = baseline_threshold
        self.metrics_history = {}

    def detect_regression(self, metric_name, current_value, baseline_value):
        """Detect if current value represents a regression from baseline."""
        if baseline_value == 0:
            return False
        ratio = current_value / baseline_value
        return ratio < self.baseline_threshold

    def record_metric(self, metric_name, value):
        """Record a metric for tracking."""
        if metric_name not in self.metrics_history:
            self.metrics_history[metric_name] = []
        self.metrics_history[metric_name].append(value)

    def get_baseline(self, metric_name):
        """Get baseline for a metric."""
        if metric_name in self.metrics_history:
            return sum(self.metrics_history[metric_name]) / len(self.metrics_history[metric_name])
        return None

    def analyze_trends(self, metric_name):
        """Analyze trends in metric data."""
        if metric_name not in self.metrics_history or len(self.metrics_history[metric_name]) < 2:
            return {"trend": "insufficient_data"}

        values = self.metrics_history[metric_name]
        is_increasing = values[-1] > values[0]

        return {
            "trend": "increasing" if is_increasing else "decreasing",
            "current": values[-1],
            "baseline": values[0],
            "change_percent": ((values[-1] - values[0]) / values[0] * 100) if values[0] != 0 else 0
        }
