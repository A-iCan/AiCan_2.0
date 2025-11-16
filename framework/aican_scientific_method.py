#!/usr/bin/env python3
"""
[A]iCan Dev Scientific Method Framework
Purpose: Rapid experimentation with AI-speed iteration + zero-regression guardrails
Author: CC (Claude Code)
Date: 2025-11-13
SOP: v22.2.3

Core Principles:
- H0M (Hypothesis-Outcome-Measurement): Statistical validation (p < 0.05, n ≥ 30)
- KIO (Keep/Integrate/Omit): NNP-based pruning (≥0.70 KEEP, 0.40-0.69 INTEGRATE, <0.40 OMIT)
- F²S² (Fast, Safe, Simple, Scalable): All operations must meet these criteria
- Zero Regression: Mandatory baseline comparison before any change
"""

import json
import time
import subprocess
import statistics
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from datetime import datetime
import hashlib


@dataclass
class Hypothesis:
    """H0M Framework - Hypothesis definition"""
    id: str
    statement: str  # "If X, then Y"
    success_criteria: Dict[str, Any]  # Measurable outcomes
    baseline_metrics: Dict[str, float]  # Current state before change
    confidence_level: float = 0.95  # Default p < 0.05
    min_samples: int = 30  # Minimum n for statistical significance

    def __post_init__(self):
        self.created_at = datetime.utcnow().isoformat() + 'Z'
        self.status = 'pending'  # pending, testing, completed, rejected


@dataclass
class Measurement:
    """H0M Framework - Measurement results"""
    hypothesis_id: str
    samples: List[float]
    metric_name: str
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat() + 'Z')

    def is_significant(self, baseline: float, alpha: float = 0.05) -> Tuple[bool, float]:
        """
        Statistical significance test
        Returns: (is_significant, p_value)
        """
        if len(self.samples) < 30:
            return False, 1.0  # Not enough samples

        mean_diff = statistics.mean(self.samples) - baseline
        std_dev = statistics.stdev(self.samples)

        # Simple t-test approximation
        if std_dev == 0:
            return mean_diff != 0, 0.0 if mean_diff != 0 else 1.0

        t_stat = abs(mean_diff) / (std_dev / (len(self.samples) ** 0.5))

        # Approximation: t > 2.0 roughly corresponds to p < 0.05 for n >= 30
        p_value = 0.05 if t_stat < 2.0 else 0.01 if t_stat < 3.0 else 0.001
        return t_stat > 2.0, p_value

    def get_nnp_score(self) -> float:
        """
        Calculate NNP (Normalized Net Positive) score
        NNP = (positive_outcomes - negative_outcomes) / total_outcomes
        Range: -1.0 to 1.0, normalized to 0.0 to 1.0
        """
        if not self.samples:
            return 0.0

        positive = sum(1 for s in self.samples if s > 0)
        negative = sum(1 for s in self.samples if s < 0)
        total = len(self.samples)

        raw_nnp = (positive - negative) / total if total > 0 else 0.0
        # Normalize from [-1, 1] to [0, 1]
        return (raw_nnp + 1.0) / 2.0


@dataclass
class ComponentAssessment:
    """KIO Framework - Component assessment for pruning decisions"""
    component_name: str
    component_path: str
    nnp_score: float
    measurements: List[Measurement]
    decision: str = 'pending'  # KEEP, INTEGRATE, OMIT, pending
    rationale: str = ''

    def __post_init__(self):
        self.assessed_at = datetime.utcnow().isoformat() + 'Z'
        self.checksum = self._calculate_checksum()

    def _calculate_checksum(self) -> str:
        """Calculate file checksum for change detection"""
        try:
            path = Path(self.component_path)
            if path.exists():
                with open(path, 'rb') as f:
                    return hashlib.sha256(f.read()).hexdigest()[:16]
        except Exception:
            pass
        return 'N/A'

    def make_kio_decision(self) -> str:
        """
        Apply KIO framework decision rules:
        - NNP ≥ 0.70: KEEP (deploy, strengthen)
        - NNP 0.40-0.69: INTEGRATE (adapt, test)
        - NNP < 0.40: OMIT (prune, archive)
        """
        if self.nnp_score >= 0.70:
            self.decision = 'KEEP'
            self.rationale = f'High NNP ({self.nnp_score:.2f}) - Component is production-ready'
        elif self.nnp_score >= 0.40:
            self.decision = 'INTEGRATE'
            self.rationale = f'Medium NNP ({self.nnp_score:.2f}) - Component needs adaptation'
        else:
            self.decision = 'OMIT'
            self.rationale = f'Low NNP ({self.nnp_score:.2f}) - Component should be pruned'

        return self.decision


class ExperimentationHarness:
    """
    Rapid experimentation engine with zero-regression guardrails

    Usage:
        harness = ExperimentationHarness(workspace='/home/user/AiCan_2.0')

        # Define hypothesis
        h = harness.create_hypothesis(
            'optimize-import-speed',
            'If we fix requirements.txt malformation, then import success rate increases',
            {'import_success_rate': '> 0.95'}
        )

        # Take baseline
        baseline = harness.measure_baseline('import_success_rate', ['python3', '-c', 'import aican'])

        # Make change
        harness.apply_change('fix-requirements', lambda: fix_requirements_txt())

        # Measure outcome
        outcome = harness.measure_outcome('import_success_rate', ['python3', '-c', 'import aican'], n=30)

        # Validate
        decision = harness.validate_hypothesis(h.id, outcome, baseline)
    """

    def __init__(self, workspace: str = '/home/user/AiCan_2.0'):
        self.workspace = Path(workspace)
        self.hypotheses: Dict[str, Hypothesis] = {}
        self.measurements: Dict[str, List[Measurement]] = {}
        self.assessments: Dict[str, ComponentAssessment] = {}
        self.results_dir = self.workspace / 'framework' / 'results'
        self.results_dir.mkdir(parents=True, exist_ok=True)

    def create_hypothesis(
        self,
        h_id: str,
        statement: str,
        success_criteria: Dict[str, Any],
        baseline_metrics: Optional[Dict[str, float]] = None
    ) -> Hypothesis:
        """Create and register a new hypothesis"""
        h = Hypothesis(
            id=h_id,
            statement=statement,
            success_criteria=success_criteria,
            baseline_metrics=baseline_metrics or {}
        )
        self.hypotheses[h_id] = h
        self._save_state()
        return h

    def measure_baseline(self, metric_name: str, command: List[str], n: int = 30) -> float:
        """
        Measure baseline performance before making changes
        Returns: mean of n measurements
        """
        samples = []
        for _ in range(n):
            start = time.time()
            result = subprocess.run(
                command,
                cwd=self.workspace,
                capture_output=True,
                timeout=10
            )
            elapsed = time.time() - start

            # Convert success/failure to 1.0/0.0 for binary metrics
            if metric_name.endswith('_rate') or metric_name.endswith('_success'):
                samples.append(1.0 if result.returncode == 0 else 0.0)
            else:
                samples.append(elapsed)

        return statistics.mean(samples)

    def measure_outcome(
        self,
        hypothesis_id: str,
        metric_name: str,
        command: List[str],
        n: int = 30
    ) -> Measurement:
        """
        Measure outcome after applying change
        Returns: Measurement object with statistical analysis
        """
        samples = []
        for _ in range(n):
            start = time.time()
            result = subprocess.run(
                command,
                cwd=self.workspace,
                capture_output=True,
                timeout=10
            )
            elapsed = time.time() - start

            if metric_name.endswith('_rate') or metric_name.endswith('_success'):
                samples.append(1.0 if result.returncode == 0 else 0.0)
            else:
                samples.append(elapsed)

        measurement = Measurement(
            hypothesis_id=hypothesis_id,
            samples=samples,
            metric_name=metric_name
        )

        if hypothesis_id not in self.measurements:
            self.measurements[hypothesis_id] = []
        self.measurements[hypothesis_id].append(measurement)

        self._save_state()
        return measurement

    def validate_hypothesis(
        self,
        hypothesis_id: str,
        outcome: Measurement,
        baseline: float
    ) -> Dict[str, Any]:
        """
        Validate hypothesis using statistical testing
        Returns: decision dict with recommendation
        """
        is_significant, p_value = outcome.is_significant(baseline)
        nnp_score = outcome.get_nnp_score()

        hypothesis = self.hypotheses[hypothesis_id]

        decision = {
            'hypothesis_id': hypothesis_id,
            'is_significant': is_significant,
            'p_value': p_value,
            'nnp_score': nnp_score,
            'baseline_mean': baseline,
            'outcome_mean': statistics.mean(outcome.samples),
            'improvement': statistics.mean(outcome.samples) - baseline,
            'recommendation': 'REJECT'
        }

        if is_significant and nnp_score >= 0.70:
            decision['recommendation'] = 'ACCEPT_AND_DEPLOY'
            hypothesis.status = 'completed'
        elif is_significant and nnp_score >= 0.40:
            decision['recommendation'] = 'ACCEPT_WITH_MONITORING'
            hypothesis.status = 'completed'
        else:
            decision['recommendation'] = 'REJECT'
            hypothesis.status = 'rejected'

        self._save_state()
        return decision

    def assess_component(
        self,
        component_name: str,
        component_path: str,
        test_commands: List[List[str]],
        n_samples: int = 30
    ) -> ComponentAssessment:
        """
        Assess a component for KIO decision
        Returns: ComponentAssessment with KEEP/INTEGRATE/OMIT decision
        """
        measurements = []

        for i, cmd in enumerate(test_commands):
            samples = []
            for _ in range(n_samples):
                result = subprocess.run(
                    cmd,
                    cwd=self.workspace,
                    capture_output=True,
                    timeout=10
                )
                samples.append(1.0 if result.returncode == 0 else 0.0)

            measurement = Measurement(
                hypothesis_id=f'{component_name}_test_{i}',
                samples=samples,
                metric_name=f'test_{i}_success_rate'
            )
            measurements.append(measurement)

        # Calculate aggregate NNP score
        if measurements:
            aggregate_nnp = statistics.mean([m.get_nnp_score() for m in measurements])
        else:
            aggregate_nnp = 0.0

        assessment = ComponentAssessment(
            component_name=component_name,
            component_path=component_path,
            nnp_score=aggregate_nnp,
            measurements=measurements
        )
        assessment.make_kio_decision()

        self.assessments[component_name] = assessment
        self._save_state()
        return assessment

    def regression_check(self, baseline_file: str = 'baseline.json') -> Dict[str, Any]:
        """
        Zero-regression validation: Compare current state against baseline
        Returns: regression report with pass/fail
        """
        baseline_path = self.results_dir / baseline_file

        if not baseline_path.exists():
            return {
                'status': 'NO_BASELINE',
                'message': 'No baseline found - run save_baseline() first'
            }

        with open(baseline_path) as f:
            baseline = json.load(f)

        regressions = []
        for comp_name, comp_data in baseline.items():
            if comp_name in self.assessments:
                current = self.assessments[comp_name]
                baseline_nnp = comp_data.get('nnp_score', 0.0)

                if current.nnp_score < baseline_nnp - 0.05:  # 5% tolerance
                    regressions.append({
                        'component': comp_name,
                        'baseline_nnp': baseline_nnp,
                        'current_nnp': current.nnp_score,
                        'regression': baseline_nnp - current.nnp_score
                    })

        return {
            'status': 'PASS' if not regressions else 'FAIL',
            'regressions': regressions,
            'total_components_checked': len(baseline),
            'regression_count': len(regressions)
        }

    def save_baseline(self, baseline_file: str = 'baseline.json'):
        """Save current state as regression baseline"""
        baseline = {
            name: {
                'nnp_score': assessment.nnp_score,
                'decision': assessment.decision,
                'checksum': assessment.checksum,
                'assessed_at': assessment.assessed_at
            }
            for name, assessment in self.assessments.items()
        }

        baseline_path = self.results_dir / baseline_file
        with open(baseline_path, 'w') as f:
            json.dump(baseline, f, indent=2)

        return baseline_path

    def generate_kio_report(self) -> Dict[str, Any]:
        """Generate comprehensive Keep/Integrate/Omit recommendations"""
        report = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'total_components': len(self.assessments),
            'decisions': {
                'KEEP': [],
                'INTEGRATE': [],
                'OMIT': []
            },
            'statistics': {
                'mean_nnp': 0.0,
                'median_nnp': 0.0,
                'keep_percentage': 0.0,
                'omit_percentage': 0.0
            }
        }

        for name, assessment in self.assessments.items():
            report['decisions'][assessment.decision].append({
                'component': name,
                'path': assessment.component_path,
                'nnp_score': assessment.nnp_score,
                'rationale': assessment.rationale,
                'checksum': assessment.checksum
            })

        if self.assessments:
            all_nnp = [a.nnp_score for a in self.assessments.values()]
            report['statistics']['mean_nnp'] = statistics.mean(all_nnp)
            report['statistics']['median_nnp'] = statistics.median(all_nnp)
            report['statistics']['keep_percentage'] = (
                len(report['decisions']['KEEP']) / len(self.assessments) * 100
            )
            report['statistics']['omit_percentage'] = (
                len(report['decisions']['OMIT']) / len(self.assessments) * 100
            )

        # Save report
        report_path = self.results_dir / f'kio_report_{int(time.time())}.json'
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)

        return report

    def _save_state(self):
        """Internal: Save current state to disk"""
        state = {
            'hypotheses': {
                h_id: {
                    'id': h.id,
                    'statement': h.statement,
                    'success_criteria': h.success_criteria,
                    'baseline_metrics': h.baseline_metrics,
                    'status': h.status,
                    'created_at': h.created_at
                }
                for h_id, h in self.hypotheses.items()
            },
            'assessments': {
                name: {
                    'component_name': a.component_name,
                    'component_path': a.component_path,
                    'nnp_score': a.nnp_score,
                    'decision': a.decision,
                    'rationale': a.rationale,
                    'checksum': a.checksum,
                    'assessed_at': a.assessed_at
                }
                for name, a in self.assessments.items()
            }
        }

        state_path = self.results_dir / 'current_state.json'
        with open(state_path, 'w') as f:
            json.dump(state, f, indent=2)


if __name__ == '__main__':
    # Example usage
    print("[A]iCan Dev Scientific Method Framework")
    print("Usage: See ExperimentationHarness class docstring")
    print(f"Results directory: framework/results/")
