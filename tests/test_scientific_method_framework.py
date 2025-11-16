#!/usr/bin/env python3
"""
Tests for Scientific Method Framework
======================================

Tests the comprehensive scientific method framework with H0M + KIO + adversarial validation

Author: CC (Claude Code) - Tier 2 Agent
Date: 2025-11-16
Version: 1.0.0
"""

import json
import tempfile
from pathlib import Path

import pytest


# =============================================================================
# TEST: Regression Prevention Guardrail
# =============================================================================

def test_regression_guardrail_baseline_capture():
    """Test baseline metric capture"""
    from framework.regression_prevention_guardrail import (
        RegressionPreventionGuardrail,
        GuardrailMode
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        guardrail = RegressionPreventionGuardrail(
            workspace=tmpdir,
            mode=GuardrailMode.APPLY
        )

        # Capture baseline
        baselines = guardrail.capture_baseline(
            component_name='test_component',
            metrics={
                'latency': (100.0, 'ms'),
                'throughput': (50.0, 'rps'),
                'error_rate': (0.01, 'percentage')
            },
            tolerance=0.10  # 10%
        )

        assert len(baselines) == 3
        assert 'latency' in baselines
        assert baselines['latency'].baseline_value == 100.0
        assert baselines['latency'].tolerance == 0.10

        # Verify saved to disk
        baseline_file = Path(tmpdir) / 'framework' / 'baselines' / 'test_component_baseline.json'
        assert baseline_file.exists()


def test_regression_guardrail_no_violations():
    """Test regression check with no violations (metrics improved)"""
    from framework.regression_prevention_guardrail import (
        RegressionPreventionGuardrail,
        GuardrailMode
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        guardrail = RegressionPreventionGuardrail(
            workspace=tmpdir,
            mode=GuardrailMode.APPLY
        )

        # Capture baseline
        guardrail.capture_baseline(
            component_name='test_no_regression',
            metrics={
                'latency': (100.0, 'ms'),
                'throughput': (50.0, 'rps')
            },
            tolerance=0.05
        )

        # Check regression (all metrics improved)
        result = guardrail.check_regression(
            component_name='test_no_regression',
            current_metrics={
                'latency': 95.0,  # Improved (lower is better)
                'throughput': 52.0  # Improved (higher is better)
            }
        )

        assert result.passed is True
        assert result.deployment_allowed is True
        assert len(result.violations) == 0


def test_regression_guardrail_with_violations():
    """Test regression check with violations (metrics degraded)"""
    from framework.regression_prevention_guardrail import (
        RegressionPreventionGuardrail,
        GuardrailMode,
        ViolationSeverity
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        guardrail = RegressionPreventionGuardrail(
            workspace=tmpdir,
            mode=GuardrailMode.APPLY
        )

        # Capture baseline
        guardrail.capture_baseline(
            component_name='test_with_regression',
            metrics={
                'latency': (100.0, 'ms'),
                'throughput': (50.0, 'rps')
            },
            tolerance=0.05
        )

        # Check regression (metrics degraded)
        result = guardrail.check_regression(
            component_name='test_with_regression',
            current_metrics={
                'latency': 120.0,  # Degraded +20% (lower is better)
                'throughput': 40.0  # Degraded -20% (higher is better)
            }
        )

        assert result.passed is False
        assert result.deployment_allowed is False
        assert len(result.violations) == 2

        # Check violation details
        latency_violation = [v for v in result.violations if v.metric_name == 'latency'][0]
        assert latency_violation.severity == ViolationSeverity.CRITICAL
        assert latency_violation.degradation_pct > 15.0

        throughput_violation = [v for v in result.violations if v.metric_name == 'throughput'][0]
        assert throughput_violation.severity == ViolationSeverity.CRITICAL
        assert throughput_violation.degradation_pct > 15.0


def test_regression_guardrail_monitor_mode():
    """Test monitor mode allows deployment despite violations"""
    from framework.regression_prevention_guardrail import (
        RegressionPreventionGuardrail,
        GuardrailMode
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        guardrail = RegressionPreventionGuardrail(
            workspace=tmpdir,
            mode=GuardrailMode.MONITOR  # Monitor mode
        )

        # Capture baseline
        guardrail.capture_baseline(
            component_name='test_monitor_mode',
            metrics={'latency': (100.0, 'ms')},
            tolerance=0.05
        )

        # Check regression (degraded but monitor mode)
        result = guardrail.check_regression(
            component_name='test_monitor_mode',
            current_metrics={'latency': 150.0}  # +50% degradation
        )

        assert result.passed is False  # Violations detected
        assert result.deployment_allowed is True  # But deployment allowed (monitor mode)
        assert len(result.violations) == 1


# =============================================================================
# TEST: Comprehensive Assessment
# =============================================================================

def test_comprehensive_assessment_component_analysis():
    """Test comprehensive assessment generates component analysis"""
    from framework.comprehensive_assessment_2025_11_16 import (
        assess_recent_pr_merges,
        ComponentCategory
    )

    components = assess_recent_pr_merges()

    assert len(components) > 0

    # Check H64 component (should be KEEP)
    h64 = [c for c in components if 'H64' in c.name][0]
    assert h64.category == ComponentCategory.AGENT
    assert h64.kio_decision == 'KEEP'
    assert h64.nnp_score >= 0.70
    assert h64.functional_test_count == 40  # n≥30
    assert h64.verification_level.value == 'production'


def test_comprehensive_assessment_hallucination_detection():
    """Test hallucination detection finds false claims"""
    from framework.comprehensive_assessment_2025_11_16 import detect_hallucinations

    hallucinations = detect_hallucinations()

    assert len(hallucinations) > 0

    # Check critical hallucinations found
    critical_hallucinations = [h for h in hallucinations if h.severity == 'CRITICAL']
    assert len(critical_hallucinations) >= 2

    # Check for specific known hallucinations
    hallucination_claims = [h.claim for h in hallucinations]
    assert any('100% operational' in claim for claim in hallucination_claims)
    assert any('dependencies' in claim.lower() or 'pydantic' in claim.lower() for claim in hallucination_claims)


def test_industry_alignment_checker():
    """Test industry best practices alignment checker"""
    from framework.comprehensive_assessment_2025_11_16 import IndustryAlignmentChecker

    # Test on scientific method framework (should have high alignment)
    framework_path = '/home/user/AiCan_2.0/framework/scientific_method.py'

    if Path(framework_path).exists():
        alignment = IndustryAlignmentChecker.comprehensive_alignment_check(framework_path)

        assert 'google' in alignment
        assert 'meta' in alignment
        assert 'aws' in alignment
        assert 'microsoft' in alignment
        assert 'salesforce' in alignment

        # Calculate score
        score = IndustryAlignmentChecker.calculate_alignment_score(alignment)
        assert 0.0 <= score <= 1.0


def test_nnp_calculator():
    """Test NNP score calculation and KIO decision logic"""
    from framework.comprehensive_assessment_2025_11_16 import NNPCalculator

    # High quality component (should be KEEP)
    nnp_high = NNPCalculator.calculate_nnp(
        utility_score=0.90,
        implementation_score=0.85,
        test_coverage_score=0.90,
        industry_alignment_score=0.80,
        regression_risk_score=0.10
    )

    assert nnp_high >= 0.70
    assert NNPCalculator.kio_decision(nnp_high) == 'KEEP'

    # Medium quality component (should be INTEGRATE)
    nnp_medium = NNPCalculator.calculate_nnp(
        utility_score=0.60,
        implementation_score=0.55,
        test_coverage_score=0.50,
        industry_alignment_score=0.50,
        regression_risk_score=0.30
    )

    assert 0.40 <= nnp_medium < 0.70
    assert NNPCalculator.kio_decision(nnp_medium) == 'INTEGRATE'

    # Low quality component (should be OMIT)
    nnp_low = NNPCalculator.calculate_nnp(
        utility_score=0.30,
        implementation_score=0.25,
        test_coverage_score=0.20,
        industry_alignment_score=0.20,
        regression_risk_score=0.70
    )

    assert nnp_low < 0.40
    assert NNPCalculator.kio_decision(nnp_low) == 'OMIT'


def test_comprehensive_report_generation():
    """Test full comprehensive report generation"""
    from framework.comprehensive_assessment_2025_11_16 import generate_comprehensive_report

    report = generate_comprehensive_report()

    assert report.total_components > 0
    assert len(report.components_assessed) > 0
    assert len(report.hallucinations_found) > 0
    assert 'KEEP' in report.kio_summary
    assert 'INTEGRATE' in report.kio_summary
    assert 'OMIT' in report.kio_summary
    assert 0.0 <= report.industry_alignment_score <= 1.0
    assert len(report.recommendations) >= 10
    assert 'EXECUTIVE SUMMARY' in report.executive_summary


# =============================================================================
# TEST: Adversarial Claim Validator
# =============================================================================

def test_adversarial_validator_agent_operational():
    """Test adversarial validation of 'agent operational' claim"""
    from framework.comprehensive_assessment_2025_11_16 import AdversarialValidator

    # Test with H64 (should pass structural checks)
    h64_path = '/home/user/AiCan_2.0/aican/agents/data_governance_agent_h64.py'

    if Path(h64_path).exists():
        is_valid, evidence = AdversarialValidator.validate_claim_agent_operational(
            'H64_data_governance',
            h64_path
        )

        assert isinstance(is_valid, bool)
        assert isinstance(evidence, list)
        assert len(evidence) > 0


def test_adversarial_validator_tests_pass():
    """Test adversarial validation of 'tests pass' claim"""
    from framework.comprehensive_assessment_2025_11_16 import AdversarialValidator

    # Test with H62 test file
    h62_test_path = '/home/user/AiCan_2.0/tests/test_codebase_pruner.py'

    if Path(h62_test_path).exists():
        is_valid, evidence = AdversarialValidator.validate_claim_tests_pass(
            6,  # Claimed test count
            h62_test_path
        )

        assert isinstance(is_valid, bool)
        assert isinstance(evidence, list)


def test_adversarial_validator_100_percent_claim():
    """Test adversarial validation of '100% operational' claim"""
    from framework.comprehensive_assessment_2025_11_16 import AdversarialValidator

    # Should ALWAYS fail (historical false claim pattern)
    is_valid, evidence = AdversarialValidator.validate_claim_100_percent_operational(
        ['comp1', 'comp2', 'comp3']
    )

    assert is_valid is False
    assert len(evidence) > 0
    assert any('CRITICAL CLAIM' in e for e in evidence)
    assert any('2025-11-14' in e for e in evidence)  # Historical reference


# =============================================================================
# TEST: Report Persistence
# =============================================================================

def test_assessment_report_saved_to_disk():
    """Test that assessment report is saved to JSON"""
    report_path = Path('/home/user/AiCan_2.0/framework/results/comprehensive_assessment_2025_11_16.json')

    assert report_path.exists(), "Assessment report should be generated on module execution"

    with open(report_path, 'r') as f:
        report_data = json.load(f)

    assert 'assessment_date' in report_data
    assert 'total_components' in report_data
    assert 'kio_summary' in report_data
    assert 'industry_alignment_score' in report_data
    assert 'components' in report_data
    assert 'hallucinations' in report_data
    assert 'recommendations' in report_data


# =============================================================================
# PYTEST MAIN
# =============================================================================

if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
