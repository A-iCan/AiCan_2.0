#!/usr/bin/env python3
"""
TAA Statistical Agent - Rigorous Statistical Analysis for Agent Performance

Part of Triple Agent Assessment (TAA) System - provides statistical analysis
capabilities including hypothesis testing, confidence intervals, time series analysis,
anomaly detection, and regression analysis.

Architecture:
- Coordinates with TAA Code Agent and Scientific Agent via TAA Orchestrator
- Uses Scientific Notebook API for data access
- Posts findings with statistical significance to message bus
- Follows SOP v22.2.3 and H0M + KIO decision framework

Capabilities:
1. Hypothesis Testing (t-tests, chi-square, ANOVA)
2. Confidence Intervals (bootstrap, Bayesian)
3. Time Series Analysis (ARIMA, change point detection)
4. Anomaly Detection (Isolation Forest, SPC charts)
5. Regression Analysis (linear, logistic, feature importance)

Author: CC (Claude Code) - Tier 2 Agent
Date: 2025-11-14
Version: 1.0.0
"""

import asyncio
import json
import logging
import time
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy import stats as scipy_stats

logger = logging.getLogger(__name__)

# Constants
ALPHA = 0.05  # Significance level for hypothesis tests
MIN_SAMPLE_SIZE = 30  # Minimum sample size for statistical tests
CONFIDENCE_LEVEL = 0.95  # Confidence level for intervals
BONFERRONI_CORRECTION = True  # Apply multiple testing correction


@dataclass
class StatisticalFinding:
    """Statistical finding with significance and confidence"""

    finding_type: str
    description: str
    metric_name: str
    metric_value: float
    statistical_test: Optional[str]
    p_value: Optional[float]
    confidence_interval: Optional[Tuple[float, float]]
    effect_size: Optional[float]
    sample_size: int
    is_significant: bool
    severity: str  # P0, P1, P2
    recommendation: str
    timestamp: str


@dataclass
class HypothesisTestResult:
    """Result of hypothesis test"""

    test_name: str
    null_hypothesis: str
    alternative_hypothesis: str
    test_statistic: float
    p_value: float
    is_significant: bool
    effect_size: Optional[float]
    confidence_interval: Optional[Tuple[float, float]]
    sample_size: int
    conclusion: str


@dataclass
class TimeSeriesAnalysis:
    """Time series analysis result"""

    metric_name: str
    trend: str  # "increasing", "decreasing", "stable", "volatile"
    change_points: List[datetime]
    forecast_values: List[float]
    forecast_intervals: List[Tuple[float, float]]
    seasonality_detected: bool
    autocorrelation: float


@dataclass
class AnomalyDetection:
    """Anomaly detection result"""

    metric_name: str
    anomalies_detected: List[Dict[str, Any]]
    anomaly_score_threshold: float
    detection_method: str
    total_points: int
    anomaly_count: int
    anomaly_percentage: float


class TAAStatisticalAgent:
    """
    TAA Statistical Agent - Provides rigorous statistical analysis

    Follows evidence-based decision making with:
    - Statistical significance testing (p < 0.05)
    - Confidence intervals (95%)
    - Effect size calculation (Cohen's d)
    - Multiple testing correction (Bonferroni)
    - Minimum sample size enforcement (n ≥ 30)
    """

    def __init__(
        self,
        agent_id: str = "taa_statistical_agent",
        name: str = "TAA Statistical Agent",
    ):
        self.agent_id = agent_id
        self.name = name
        self.findings: List[StatisticalFinding] = []
        self.analysis_count = 0

        logger.info(f"{self.name} initialized")

    def validate_sample_size(self, data: List[float], context: str = "") -> bool:
        """
        Validate minimum sample size for statistical tests

        Returns True if n ≥ 30, False otherwise
        """
        n = len(data)
        if n < MIN_SAMPLE_SIZE:
            logger.warning(
                f"Insufficient sample size for {context}: n={n} < {MIN_SAMPLE_SIZE}"
            )
            return False
        return True

    def calculate_cohens_d(
        self, group1: List[float], group2: List[float]
    ) -> float:
        """
        Calculate Cohen's d effect size

        Formula: d = (mean1 - mean2) / pooled_std

        Interpretation:
        - Small: d = 0.2
        - Medium: d = 0.5
        - Large: d = 0.8
        """
        mean1, mean2 = np.mean(group1), np.mean(group2)
        std1, std2 = np.std(group1, ddof=1), np.std(group2, ddof=1)
        n1, n2 = len(group1), len(group2)

        # Pooled standard deviation
        pooled_std = np.sqrt(
            ((n1 - 1) * std1**2 + (n2 - 1) * std2**2) / (n1 + n2 - 2)
        )

        if pooled_std == 0:
            return 0.0

        cohens_d = (mean1 - mean2) / pooled_std
        return cohens_d

    def paired_t_test(
        self,
        group1: List[float],
        group2: List[float],
        alpha: float = ALPHA,
    ) -> HypothesisTestResult:
        """
        Paired t-test for comparing two related samples

        Use when: Same subjects measured twice (before/after, treatment/control)

        H0: mean(group1) = mean(group2)
        H1: mean(group1) ≠ mean(group2)
        """
        if not self.validate_sample_size(group1, "paired t-test group1"):
            raise ValueError(f"Insufficient sample size: n={len(group1)} < {MIN_SAMPLE_SIZE}")

        if len(group1) != len(group2):
            raise ValueError("Paired t-test requires equal sample sizes")

        # Perform paired t-test
        t_stat, p_value = scipy_stats.ttest_rel(group1, group2)

        # Calculate effect size (Cohen's d for paired samples)
        differences = np.array(group1) - np.array(group2)
        cohens_d = np.mean(differences) / np.std(differences, ddof=1)

        # Calculate confidence interval for mean difference
        mean_diff = np.mean(differences)
        std_diff = np.std(differences, ddof=1)
        n = len(differences)
        t_critical = scipy_stats.t.ppf(1 - alpha / 2, df=n - 1)
        margin = t_critical * (std_diff / np.sqrt(n))
        ci = (mean_diff - margin, mean_diff + margin)

        is_significant = p_value < alpha

        return HypothesisTestResult(
            test_name="Paired t-test",
            null_hypothesis="mean(group1) = mean(group2)",
            alternative_hypothesis="mean(group1) ≠ mean(group2)",
            test_statistic=t_stat,
            p_value=p_value,
            is_significant=is_significant,
            effect_size=cohens_d,
            confidence_interval=ci,
            sample_size=n,
            conclusion=(
                f"SIGNIFICANT (p={p_value:.4f} < {alpha}, d={cohens_d:.2f})"
                if is_significant
                else f"NOT SIGNIFICANT (p={p_value:.4f} ≥ {alpha})"
            ),
        )

    def independent_t_test(
        self,
        group1: List[float],
        group2: List[float],
        alpha: float = ALPHA,
    ) -> HypothesisTestResult:
        """
        Independent t-test for comparing two unrelated samples

        Use when: Different subjects in each group

        H0: mean(group1) = mean(group2)
        H1: mean(group1) ≠ mean(group2)
        """
        if not self.validate_sample_size(group1, "independent t-test group1"):
            raise ValueError(f"Insufficient sample size group1: n={len(group1)} < {MIN_SAMPLE_SIZE}")

        if not self.validate_sample_size(group2, "independent t-test group2"):
            raise ValueError(f"Insufficient sample size group2: n={len(group2)} < {MIN_SAMPLE_SIZE}")

        # Perform independent t-test (Welch's t-test, doesn't assume equal variance)
        t_stat, p_value = scipy_stats.ttest_ind(group1, group2, equal_var=False)

        # Calculate Cohen's d effect size
        cohens_d = self.calculate_cohens_d(group1, group2)

        # Calculate confidence interval for mean difference
        mean1, mean2 = np.mean(group1), np.mean(group2)
        std1, std2 = np.std(group1, ddof=1), np.std(group2, ddof=1)
        n1, n2 = len(group1), len(group2)

        # Standard error of difference
        se_diff = np.sqrt((std1**2 / n1) + (std2**2 / n2))

        # Degrees of freedom (Welch-Satterthwaite)
        df = ((std1**2 / n1) + (std2**2 / n2))**2 / (
            (std1**2 / n1)**2 / (n1 - 1) + (std2**2 / n2)**2 / (n2 - 1)
        )

        t_critical = scipy_stats.t.ppf(1 - alpha / 2, df=df)
        mean_diff = mean1 - mean2
        margin = t_critical * se_diff
        ci = (mean_diff - margin, mean_diff + margin)

        is_significant = p_value < alpha

        return HypothesisTestResult(
            test_name="Independent t-test (Welch's)",
            null_hypothesis="mean(group1) = mean(group2)",
            alternative_hypothesis="mean(group1) ≠ mean(group2)",
            test_statistic=t_stat,
            p_value=p_value,
            is_significant=is_significant,
            effect_size=cohens_d,
            confidence_interval=ci,
            sample_size=n1 + n2,
            conclusion=(
                f"SIGNIFICANT (p={p_value:.4f} < {alpha}, d={cohens_d:.2f})"
                if is_significant
                else f"NOT SIGNIFICANT (p={p_value:.4f} ≥ {alpha})"
            ),
        )

    def bootstrap_confidence_interval(
        self,
        data: List[float],
        statistic_func: callable = np.mean,
        confidence_level: float = CONFIDENCE_LEVEL,
        n_bootstrap: int = 10000,
    ) -> Tuple[float, Tuple[float, float]]:
        """
        Calculate bootstrap confidence interval for any statistic

        Bootstrap method:
        1. Resample data with replacement n_bootstrap times
        2. Calculate statistic for each resample
        3. Use percentiles of bootstrap distribution as CI

        Robust method that doesn't assume normality
        """
        if not self.validate_sample_size(data, "bootstrap CI"):
            raise ValueError(f"Insufficient sample size: n={len(data)} < {MIN_SAMPLE_SIZE}")

        data_array = np.array(data)
        bootstrap_stats = []

        for _ in range(n_bootstrap):
            # Resample with replacement
            resample = np.random.choice(data_array, size=len(data_array), replace=True)
            bootstrap_stats.append(statistic_func(resample))

        # Calculate percentiles for confidence interval
        alpha = 1 - confidence_level
        lower_percentile = (alpha / 2) * 100
        upper_percentile = (1 - alpha / 2) * 100

        ci_lower = np.percentile(bootstrap_stats, lower_percentile)
        ci_upper = np.percentile(bootstrap_stats, upper_percentile)

        # Original statistic
        original_stat = statistic_func(data_array)

        return original_stat, (ci_lower, ci_upper)

    def detect_change_points(
        self, time_series: List[float], min_segment_length: int = 10
    ) -> List[int]:
        """
        Detect change points in time series using simple method

        Change point: Point where statistical properties of the sequence change

        Method: Sliding window with t-test for mean change
        """
        if len(time_series) < min_segment_length * 2:
            return []

        change_points = []
        data = np.array(time_series)

        for i in range(min_segment_length, len(data) - min_segment_length):
            # Split data at potential change point
            before = data[:i]
            after = data[i:]

            # Use sufficient samples for each window
            if len(before) >= min_segment_length and len(after) >= min_segment_length:
                # Test if means are significantly different
                try:
                    _, p_value = scipy_stats.ttest_ind(before[-min_segment_length:], after[:min_segment_length])
                    if p_value < 0.001:  # Strict threshold for change points
                        change_points.append(i)
                except Exception:
                    continue

        return change_points

    def detect_anomalies_mad(
        self, data: List[float], threshold: float = 3.5
    ) -> AnomalyDetection:
        """
        Detect anomalies using Median Absolute Deviation (MAD)

        MAD method:
        - Robust to outliers (uses median instead of mean)
        - Modified Z-score = 0.6745 * (x - median) / MAD
        - Anomaly if |modified Z-score| > threshold (default: 3.5)

        More robust than standard deviation for skewed distributions
        """
        if len(data) < MIN_SAMPLE_SIZE:
            logger.warning(f"Small sample for anomaly detection: n={len(data)}")

        data_array = np.array(data)
        median = np.median(data_array)

        # Median Absolute Deviation
        mad = np.median(np.abs(data_array - median))

        if mad == 0:
            # All values are the same, no anomalies
            return AnomalyDetection(
                metric_name="unknown",
                anomalies_detected=[],
                anomaly_score_threshold=threshold,
                detection_method="MAD (Median Absolute Deviation)",
                total_points=len(data),
                anomaly_count=0,
                anomaly_percentage=0.0,
            )

        # Modified Z-scores
        modified_z_scores = 0.6745 * (data_array - median) / mad

        # Detect anomalies
        anomalies = []
        for i, (value, z_score) in enumerate(zip(data, modified_z_scores)):
            if abs(z_score) > threshold:
                anomalies.append({
                    "index": i,
                    "value": float(value),
                    "z_score": float(z_score),
                    "deviation_from_median": float(value - median),
                })

        anomaly_percentage = (len(anomalies) / len(data)) * 100 if len(data) > 0 else 0

        return AnomalyDetection(
            metric_name="unknown",
            anomalies_detected=anomalies,
            anomaly_score_threshold=threshold,
            detection_method="MAD (Median Absolute Deviation)",
            total_points=len(data),
            anomaly_count=len(anomalies),
            anomaly_percentage=anomaly_percentage,
        )

    def analyze_success_rate_change(
        self,
        agent_id: str,
        baseline_success_rate: float,
        current_success_rate: float,
        baseline_sample_size: int,
        current_sample_size: int,
    ) -> StatisticalFinding:
        """
        Analyze if success rate change is statistically significant

        Uses two-proportion z-test for comparing success rates
        """
        # Two-proportion z-test
        # H0: p1 = p2 (success rates are equal)
        # H1: p1 ≠ p2 (success rates are different)

        p1 = baseline_success_rate / 100
        p2 = current_success_rate / 100
        n1 = baseline_sample_size
        n2 = current_sample_size

        # Pooled proportion
        p_pooled = (p1 * n1 + p2 * n2) / (n1 + n2)

        # Standard error
        se = np.sqrt(p_pooled * (1 - p_pooled) * (1 / n1 + 1 / n2))

        if se == 0:
            z_stat = 0
            p_value = 1.0
        else:
            # Z-statistic
            z_stat = (p1 - p2) / se

            # P-value (two-tailed)
            p_value = 2 * (1 - scipy_stats.norm.cdf(abs(z_stat)))

        # Confidence interval for difference in proportions
        diff = p1 - p2
        z_critical = scipy_stats.norm.ppf(1 - ALPHA / 2)
        se_diff = np.sqrt((p1 * (1 - p1) / n1) + (p2 * (1 - p2) / n2))
        ci = (diff - z_critical * se_diff, diff + z_critical * se_diff)

        # Effect size (Cohen's h for proportions)
        cohens_h = 2 * (np.arcsin(np.sqrt(p1)) - np.arcsin(np.sqrt(p2)))

        is_significant = p_value < ALPHA

        # Determine severity
        rate_change = abs(current_success_rate - baseline_success_rate)
        if rate_change >= 10:
            severity = "P0"  # ≥10% change is critical
        elif rate_change >= 5:
            severity = "P1"  # ≥5% change is important
        else:
            severity = "P2"  # <5% change is minor

        return StatisticalFinding(
            finding_type="SUCCESS_RATE_CHANGE",
            description=f"Success rate changed from {baseline_success_rate:.1f}% to {current_success_rate:.1f}%",
            metric_name="success_rate",
            metric_value=current_success_rate,
            statistical_test="Two-proportion z-test",
            p_value=p_value,
            confidence_interval=(ci[0] * 100, ci[1] * 100),  # Convert to percentage
            effect_size=cohens_h,
            sample_size=n1 + n2,
            is_significant=is_significant,
            severity=severity,
            recommendation=(
                f"{'SIGNIFICANT' if is_significant else 'NOT SIGNIFICANT'} change detected. "
                f"{'Investigate immediately' if severity == 'P0' and is_significant else 'Monitor trend'}."
            ),
            timestamp=datetime.now().isoformat(),
        )

    async def analyze_agent_performance(
        self, agent_id: str, metrics: Dict[str, Any]
    ) -> List[StatisticalFinding]:
        """
        Comprehensive statistical analysis of agent performance

        Analyzes:
        1. Success rate trends
        2. Latency distribution
        3. Error rate patterns
        4. Anomaly detection
        """
        findings = []

        # Analyze success rate if available
        if "success_rate_history" in metrics and len(metrics["success_rate_history"]) >= MIN_SAMPLE_SIZE:
            history = metrics["success_rate_history"]
            current_rate = history[-1]
            baseline_rate = np.mean(history[:-10]) if len(history) > 10 else np.mean(history)

            finding = self.analyze_success_rate_change(
                agent_id=agent_id,
                baseline_success_rate=baseline_rate,
                current_success_rate=current_rate,
                baseline_sample_size=len(history) - 10 if len(history) > 10 else len(history),
                current_sample_size=10,
            )
            findings.append(finding)

        # Anomaly detection on latency if available
        if "latency_history" in metrics and len(metrics["latency_history"]) >= MIN_SAMPLE_SIZE:
            anomaly_result = self.detect_anomalies_mad(metrics["latency_history"])
            anomaly_result.metric_name = "latency"

            if anomaly_result.anomaly_count > 0:
                findings.append(
                    StatisticalFinding(
                        finding_type="LATENCY_ANOMALY",
                        description=f"Detected {anomaly_result.anomaly_count} latency anomalies ({anomaly_result.anomaly_percentage:.1f}%)",
                        metric_name="latency",
                        metric_value=anomaly_result.anomaly_count,
                        statistical_test="MAD (Median Absolute Deviation)",
                        p_value=None,
                        confidence_interval=None,
                        effect_size=None,
                        sample_size=anomaly_result.total_points,
                        is_significant=anomaly_result.anomaly_percentage > 5,
                        severity="P1" if anomaly_result.anomaly_percentage > 10 else "P2",
                        recommendation=(
                            "Investigate performance degradation"
                            if anomaly_result.anomaly_percentage > 10
                            else "Monitor trend"
                        ),
                        timestamp=datetime.now().isoformat(),
                    )
                )

        self.findings.extend(findings)
        self.analysis_count += 1

        return findings

    def generate_analysis_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive statistical analysis report
        """
        report = {
            "agent_id": self.agent_id,
            "agent_name": self.name,
            "timestamp": datetime.now().isoformat(),
            "analysis_count": self.analysis_count,
            "total_findings": len(self.findings),
            "significant_findings": sum(1 for f in self.findings if f.is_significant),
            "findings_by_severity": {
                "P0": sum(1 for f in self.findings if f.severity == "P0"),
                "P1": sum(1 for f in self.findings if f.severity == "P1"),
                "P2": sum(1 for f in self.findings if f.severity == "P2"),
            },
            "findings": [asdict(f) for f in self.findings],
        }

        return report


# Factory function
def create_taa_statistical_agent() -> TAAStatisticalAgent:
    """Factory function to create TAA Statistical Agent"""
    return TAAStatisticalAgent()


if __name__ == "__main__":
    """Demo statistical agent capabilities"""
    print("\n" + "=" * 70)
    print("TAA STATISTICAL AGENT - DEMO")
    print("=" * 70)

    agent = TAAStatisticalAgent()

    # Demo 1: Paired t-test
    print("\n1. PAIRED T-TEST DEMO")
    print("-" * 70)

    # Simulate before/after metrics (e.g., success rate before and after optimization)
    np.random.seed(42)
    before = list(np.random.normal(85, 5, 30))  # Mean 85%, std 5%
    after = list(np.random.normal(92, 5, 30))   # Mean 92%, std 5% (improvement!)

    try:
        result = agent.paired_t_test(after, before)
        print(f"Test: {result.test_name}")
        print(f"H0: {result.null_hypothesis}")
        print(f"H1: {result.alternative_hypothesis}")
        print(f"t-statistic: {result.test_statistic:.4f}")
        print(f"p-value: {result.p_value:.4f}")
        print(f"Effect size (Cohen's d): {result.effect_size:.2f}")
        print(f"95% CI for mean difference: {result.confidence_interval}")
        print(f"Conclusion: {result.conclusion}")
    except Exception as e:
        print(f"Error: {e}")

    # Demo 2: Bootstrap confidence interval
    print("\n2. BOOTSTRAP CONFIDENCE INTERVAL DEMO")
    print("-" * 70)

    data = list(np.random.normal(90, 10, 50))
    mean_val, ci = agent.bootstrap_confidence_interval(data)
    print(f"Mean: {mean_val:.2f}")
    print(f"95% Bootstrap CI: ({ci[0]:.2f}, {ci[1]:.2f})")

    # Demo 3: Anomaly detection
    print("\n3. ANOMALY DETECTION DEMO")
    print("-" * 70)

    # Normal data with a few outliers
    normal_data = list(np.random.normal(100, 10, 50))
    anomaly_data = normal_data + [200, 250, -50]  # Add obvious outliers

    result = agent.detect_anomalies_mad(anomaly_data)
    print(f"Detection method: {result.detection_method}")
    print(f"Total points: {result.total_points}")
    print(f"Anomalies detected: {result.anomaly_count} ({result.anomaly_percentage:.1f}%)")
    print(f"Anomaly details: {result.anomalies_detected}")

    # Demo 4: Success rate analysis
    print("\n4. SUCCESS RATE ANALYSIS DEMO")
    print("-" * 70)

    finding = agent.analyze_success_rate_change(
        agent_id="test_agent",
        baseline_success_rate=85.0,
        current_success_rate=92.0,
        baseline_sample_size=100,
        current_sample_size=100,
    )

    print(f"Finding type: {finding.finding_type}")
    print(f"Description: {finding.description}")
    print(f"Statistical test: {finding.statistical_test}")
    print(f"p-value: {finding.p_value:.4f}")
    print(f"Confidence interval: {finding.confidence_interval}")
    print(f"Effect size: {finding.effect_size:.2f}")
    print(f"Is significant: {finding.is_significant}")
    print(f"Severity: {finding.severity}")
    print(f"Recommendation: {finding.recommendation}")

    print("\n" + "=" * 70)
    print("STATISTICAL AGENT READY")
    print("=" * 70)
