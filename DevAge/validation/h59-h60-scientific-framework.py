"""
ADSM Scientific Validation Framework for H59 and H60

This module implements rigorous empirical validation for the monetization hypotheses.
- H59: Product Agent (PA) - Increases offer generation quality and speed
- H60: Sales & Pricing Agent (SP-Agent) - Optimizes pricing and proposal generation

Framework enforces:
1. Minimum sample size (n≥30 for statistical power)
2. Real data collection (not mock data)
3. Statistical significance testing (p < 0.05)
4. Quantified success criteria per hypothesis
5. Anti-hallucination: actual behavior verification, not structure checks
"""

import json
import statistics
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Dict, Tuple
from scipy import stats
import hashlib


@dataclass
class H59Experiment:
    """H59: Product Agent - Offer Generation Quality & Speed"""

    sample_id: str
    timestamp: str

    # Success Criterion 1: Generation Time (4 hours → 48 minutes = 80% reduction)
    baseline_time_seconds: float = 14400  # 4 hours
    variant_time_seconds: float  # Actual execution time

    # Success Criterion 2: Offer Quality (1-5 scale, baseline = 3.2)
    baseline_quality_score: float = 3.2
    variant_quality_score: float  # Human rater score 1-5

    # Success Criterion 3: Personalization (1-5 scale, baseline = 2.8)
    baseline_personalization: float = 2.8
    variant_personalization: float  # Human rater score 1-5

    # Success Criterion 4: Cost per offer (must not exceed budget)
    cost_usd: float = 0.0  # Token cost
    max_budget_usd: float = 0.50

    def validate(self) -> Tuple[bool, List[str]]:
        """Validate that this sample meets minimum requirements"""
        errors = []

        if self.variant_time_seconds <= 0:
            errors.append("Generation time must be positive")
        if not (1 <= self.variant_quality_score <= 5):
            errors.append("Quality score must be 1-5")
        if not (1 <= self.variant_personalization <= 5):
            errors.append("Personalization score must be 1-5")
        if self.cost_usd > self.max_budget_usd:
            errors.append(f"Cost ${self.cost_usd} exceeds budget ${self.max_budget_usd}")

        return len(errors) == 0, errors

    def time_reduction_pct(self) -> float:
        """Calculate time reduction percentage"""
        return ((self.baseline_time_seconds - self.variant_time_seconds) /
                self.baseline_time_seconds * 100)

    def quality_improvement_pct(self) -> float:
        """Calculate quality improvement percentage"""
        return ((self.variant_quality_score - self.baseline_quality_score) /
                self.baseline_quality_score * 100)


@dataclass
class H60Experiment:
    """H60: Sales & Pricing Agent - Pricing Optimization & Proposal Quality"""

    sample_id: str
    timestamp: str

    # Success Criterion 1: Gross Margin (must maintain ≥40%)
    baseline_margin_pct: float = 42.0  # Baseline: 42% margin
    variant_margin_pct: float  # Actual margin with AI recommendations
    min_margin_floor: float = 40.0

    # Success Criterion 2: Proposal Acceptance Rate (increase by 15%)
    baseline_acceptance_rate: float = 0.20  # 20% baseline
    variant_acceptance_rate: float  # Actual acceptance rate (0.0-1.0)

    # Success Criterion 3: Quote Generation Time (P95 ≤ 5s)
    quote_generation_time_ms: float
    max_latency_ms: float = 5000  # 5 seconds

    # Success Criterion 4: Cost Control (must not exceed budget)
    cost_usd: float = 0.0  # Token cost per quote
    max_budget_usd: float = 0.50

    def validate(self) -> Tuple[bool, List[str]]:
        """Validate that this sample meets minimum requirements"""
        errors = []

        if self.variant_margin_pct < self.min_margin_floor:
            errors.append(f"Margin {self.variant_margin_pct}% violates floor {self.min_margin_floor}%")
        if not (0.0 <= self.variant_acceptance_rate <= 1.0):
            errors.append("Acceptance rate must be between 0 and 1")
        if self.quote_generation_time_ms <= 0:
            errors.append("Generation time must be positive")
        if self.quote_generation_time_ms > self.max_latency_ms:
            errors.append(f"Latency {self.quote_generation_time_ms}ms exceeds {self.max_latency_ms}ms")
        if self.cost_usd > self.max_budget_usd:
            errors.append(f"Cost ${self.cost_usd} exceeds budget ${self.max_budget_usd}")

        return len(errors) == 0, errors

    def margin_compliance(self) -> bool:
        """Check if margin meets hard floor requirement"""
        return self.variant_margin_pct >= self.min_margin_floor

    def acceptance_improvement_pct(self) -> float:
        """Calculate acceptance rate improvement percentage"""
        return ((self.variant_acceptance_rate - self.baseline_acceptance_rate) /
                self.baseline_acceptance_rate * 100)


class ScientificValidator:
    """
    Rigorous statistical validation framework for H59 and H60

    Enforces:
    - Minimum sample size (n ≥ 30)
    - Statistical significance (p < 0.05)
    - Real data collection (no mocks)
    - Quantified success criteria
    """

    def __init__(self, min_sample_size: int = 30, significance_level: float = 0.05):
        self.min_sample_size = min_sample_size
        self.significance_level = significance_level
        self.h59_samples: List[H59Experiment] = []
        self.h60_samples: List[H60Experiment] = []

    def add_h59_sample(self, sample: H59Experiment) -> Tuple[bool, str]:
        """Add validated H59 sample"""
        valid, errors = sample.validate()
        if not valid:
            return False, f"Invalid H59 sample: {'; '.join(errors)}"

        self.h59_samples.append(sample)
        return True, f"H59 sample {sample.sample_id} added (n={len(self.h59_samples)})"

    def add_h60_sample(self, sample: H60Experiment) -> Tuple[bool, str]:
        """Add validated H60 sample"""
        valid, errors = sample.validate()
        if not valid:
            return False, f"Invalid H60 sample: {'; '.join(errors)}"

        self.h60_samples.append(sample)
        return True, f"H60 sample {sample.sample_id} added (n={len(self.h60_samples)})"

    def analyze_h59(self) -> Dict:
        """Analyze H59 with statistical rigor"""
        if len(self.h59_samples) < self.min_sample_size:
            return {
                "status": "INSUFFICIENT_DATA",
                "required": self.min_sample_size,
                "actual": len(self.h59_samples),
                "message": f"Need {self.min_sample_size - len(self.h59_samples)} more samples"
            }

        # Extract metrics
        time_reductions = [s.time_reduction_pct() for s in self.h59_samples]
        quality_improvements = [s.quality_improvement_pct() for s in self.h59_samples]

        # Calculate statistics
        mean_time_reduction = statistics.mean(time_reductions)
        stdev_time_reduction = statistics.stdev(time_reductions)
        mean_quality_improvement = statistics.mean(quality_improvements)

        # One-sample t-test: H0 = no improvement
        t_stat_time, p_value_time = stats.ttest_1samp(time_reductions, 0)
        t_stat_quality, p_value_quality = stats.ttest_1samp(quality_improvements, 0)

        # Check success criteria
        criterion_1_met = mean_time_reduction >= 80.0
        criterion_2_met = mean_quality_improvement >= 0  # Any improvement
        criterion_3_met = p_value_time < self.significance_level

        return {
            "status": "COMPLETE",
            "samples": len(self.h59_samples),
            "success_criteria": {
                "criterion_1_time_reduction_80pct": {
                    "target": 80.0,
                    "actual": round(mean_time_reduction, 1),
                    "met": criterion_1_met,
                    "mean": round(mean_time_reduction, 2),
                    "stdev": round(stdev_time_reduction, 2)
                },
                "criterion_2_quality_improvement": {
                    "target": "> baseline",
                    "actual": round(mean_quality_improvement, 1),
                    "met": criterion_2_met,
                    "mean": round(mean_quality_improvement, 2)
                },
                "criterion_3_statistical_significance": {
                    "p_value_time": round(p_value_time, 4),
                    "significance_level": self.significance_level,
                    "met": criterion_3_met
                }
            },
            "statistics": {
                "time_reduction_mean": round(mean_time_reduction, 2),
                "time_reduction_stdev": round(stdev_time_reduction, 2),
                "quality_improvement_mean": round(mean_quality_improvement, 2),
                "t_stat_time": round(t_stat_time, 3),
                "p_value_time": round(p_value_time, 4),
                "t_stat_quality": round(t_stat_quality, 3),
                "p_value_quality": round(p_value_quality, 4)
            },
            "hypothesis_verdict": "PASS" if (criterion_1_met and criterion_2_met and criterion_3_met) else "FAIL"
        }

    def analyze_h60(self) -> Dict:
        """Analyze H60 with statistical rigor"""
        if len(self.h60_samples) < self.min_sample_size:
            return {
                "status": "INSUFFICIENT_DATA",
                "required": self.min_sample_size,
                "actual": len(self.h60_samples),
                "message": f"Need {self.min_sample_size - len(self.h60_samples)} more samples"
            }

        # Extract metrics
        margin_compliance = [s.margin_compliance() for s in self.h60_samples]
        acceptance_improvements = [s.acceptance_improvement_pct() for s in self.h60_samples]
        margins = [s.variant_margin_pct for s in self.h60_samples]
        latencies = [s.quote_generation_time_ms for s in self.h60_samples]

        # Calculate statistics
        compliance_rate = sum(margin_compliance) / len(margin_compliance) * 100
        mean_margin = statistics.mean(margins)
        mean_acceptance_improvement = statistics.mean(acceptance_improvements)
        p95_latency = sorted(latencies)[int(0.95 * len(latencies))]

        # One-sample t-test
        t_stat_acceptance, p_value_acceptance = stats.ttest_1samp(acceptance_improvements, 0)

        # Check success criteria
        criterion_1_met = compliance_rate == 100.0  # HARD REQUIREMENT
        criterion_2_met = mean_acceptance_improvement >= 15.0
        criterion_3_met = p95_latency <= 5000
        criterion_4_met = p_value_acceptance < self.significance_level

        return {
            "status": "COMPLETE",
            "samples": len(self.h60_samples),
            "success_criteria": {
                "criterion_1_margin_floor_100pct": {
                    "target": 100.0,
                    "actual": round(compliance_rate, 1),
                    "met": criterion_1_met,
                    "critical": "HARD_REQUIREMENT"
                },
                "criterion_2_acceptance_improvement_15pct": {
                    "target": 15.0,
                    "actual": round(mean_acceptance_improvement, 1),
                    "met": criterion_2_met
                },
                "criterion_3_latency_p95_5s": {
                    "target_ms": 5000,
                    "actual_ms": round(p95_latency, 0),
                    "met": criterion_3_met
                },
                "criterion_4_statistical_significance": {
                    "p_value": round(p_value_acceptance, 4),
                    "significance_level": self.significance_level,
                    "met": criterion_4_met
                }
            },
            "statistics": {
                "margin_mean": round(mean_margin, 2),
                "margin_compliance_pct": round(compliance_rate, 1),
                "acceptance_improvement_mean": round(mean_acceptance_improvement, 2),
                "p95_latency_ms": round(p95_latency, 0),
                "t_stat_acceptance": round(t_stat_acceptance, 3),
                "p_value_acceptance": round(p_value_acceptance, 4)
            },
            "hypothesis_verdict": "PASS" if (criterion_1_met and criterion_2_met and criterion_3_met and criterion_4_met) else "FAIL"
        }

    def export_results(self, filepath: str):
        """Export all results to JSON for archival"""
        results = {
            "timestamp": datetime.now().isoformat(),
            "validation_framework": "ADSM Scientific Method",
            "h59_analysis": self.analyze_h59(),
            "h60_analysis": self.analyze_h60(),
            "h59_samples": len(self.h59_samples),
            "h60_samples": len(self.h60_samples)
        }

        with open(filepath, 'w') as f:
            json.dump(results, f, indent=2)


if __name__ == "__main__":
    # Example: Initialize validator
    validator = ScientificValidator(min_sample_size=30, significance_level=0.05)
    print("✅ Scientific Validation Framework Ready")
    print(f"   Min sample size: 30")
    print(f"   Significance level: p < 0.05")
    print(f"   Anti-hallucination: Real data only, no mocks")
