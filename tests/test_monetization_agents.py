"""
Phase 2 Test Suite: Core Monetization Agent Validation

Verifies that H59 (ProductAgent) and H60 (SalesAgent) can function correctly
and integrate with the TAA Quality Gate system for production deployment validation.

Test Coverage:
1. TAA Quality Gate validation (latency, email delivery, security, statistical)
2. H59 ProductAgent baseline functionality
3. H60 SalesAgent placeholder tests (awaiting implementation)
4. MLOps guardrail integration tests

Markers:
- @pytest.mark.monetization: Core business logic tests
- @pytest.mark.guardrail: MLOps control tests
- @pytest.mark.taa: TAA system tests
- @pytest.mark.unit: Fast unit tests

Author: CC (Claude Code) - Tier 2 Agent
Date: 2025-11-16
Version: 1.0.0
"""

import pytest
from aican.taa.quality_gate import QualityGate, create_quality_gate


# ============================================================================
# TAA Quality Gate Tests (P0 - Critical for Phase 2)
# ============================================================================


@pytest.mark.taa
@pytest.mark.guardrail
@pytest.mark.unit
def test_taa_latency_gate_pass():
    """
    Test that latency gate correctly passes for workflow latency under 5s.

    This test validates the FIX for the ms-to-seconds conversion bug
    identified in Phase 2 pivot.

    Reference: aican/taa/quality_gate.py:91-134
    """
    gate = create_quality_gate()

    # Test passing latency: 4.5 seconds = 4500 ms
    result = gate.check_latency_gate(4500)

    assert result is True, "Latency gate should pass for 4.5s (4500ms)"
    assert len(gate.gate_results) == 1
    assert gate.gate_results[0].passed is True
    assert gate.gate_results[0].metric_value == 4.5  # Converted to seconds
    assert gate.gate_results[0].threshold == 5.0
    assert gate.gate_results[0].severity == "P2"  # Not critical when passing


@pytest.mark.taa
@pytest.mark.guardrail
@pytest.mark.unit
def test_taa_latency_gate_fail():
    """
    Test that latency gate correctly fails for workflow latency over 5s.

    This validates the critical P0 fix for the latency quality gate bug.

    Reference: aican/taa/quality_gate.py:91-134
    """
    gate = create_quality_gate()

    # Test failing latency: 5.5 seconds = 5500 ms
    result = gate.check_latency_gate(5500)

    assert result is False, "Latency gate should fail for 5.5s (5500ms)"
    assert len(gate.gate_results) == 1
    assert gate.gate_results[0].passed is False
    assert gate.gate_results[0].metric_value == 5.5  # Converted to seconds
    assert gate.gate_results[0].threshold == 5.0
    assert gate.gate_results[0].severity == "P0"  # Critical when failing


@pytest.mark.taa
@pytest.mark.guardrail
@pytest.mark.unit
def test_taa_latency_gate_boundary():
    """
    Test latency gate boundary condition at exactly 5.0s.
    """
    gate = create_quality_gate()

    # Test boundary: exactly 5.0 seconds = 5000 ms
    result = gate.check_latency_gate(5000)

    # Should fail because threshold is strict: metric_value < threshold
    assert result is False, "Latency gate should fail at exactly 5.0s threshold"


@pytest.mark.taa
@pytest.mark.guardrail
@pytest.mark.unit
def test_taa_email_delivery_gate_pass():
    """
    Test that email delivery gate passes for success rate ≥ 95%.

    Reference: aican/taa/quality_gate.py:136-178
    """
    gate = create_quality_gate()

    # Test passing: 96/100 = 96%
    result = gate.check_email_delivery_gate(96, 100)

    assert result is True, "Email delivery gate should pass for 96% success rate"
    assert gate.gate_results[0].metric_value == 96.0
    assert gate.gate_results[0].threshold == 95.0


@pytest.mark.taa
@pytest.mark.guardrail
@pytest.mark.unit
def test_taa_email_delivery_gate_fail():
    """
    Test that email delivery gate fails for success rate < 95%.

    This validates the exact scenario from the Phase 2 pivot directive:
    Email delivery success rate of 94.2% should BLOCK deployment.

    Reference: aican/taa/quality_gate.py:136-178
    """
    gate = create_quality_gate()

    # Test failing: 94/100 = 94% (below 95% threshold)
    result = gate.check_email_delivery_gate(94, 100)

    assert result is False, "Email delivery gate should fail for 94% success rate"
    assert gate.gate_results[0].metric_value == 94.0
    assert gate.gate_results[0].threshold == 95.0
    assert gate.gate_results[0].severity == "P0"


@pytest.mark.taa
@pytest.mark.guardrail
@pytest.mark.unit
def test_taa_security_gate_zero_tolerance():
    """
    Test security gate with zero-tolerance policy (ESR = 0%).

    Reference: aican/taa/quality_gate.py:180-214
    """
    gate = create_quality_gate()

    # Test passing: 0% exploit success rate
    result_pass = gate.check_security_gate(0.0)
    assert result_pass is True

    # Test failing: Any non-zero exploit rate should fail
    gate2 = create_quality_gate()
    result_fail = gate2.check_security_gate(0.01)  # Even 1% should fail
    assert result_fail is False
    assert gate2.gate_results[0].severity == "P0"


@pytest.mark.taa
@pytest.mark.guardrail
@pytest.mark.unit
def test_taa_statistical_gate():
    """
    Test statistical validation gate (n ≥ 30, p < 0.05).

    Reference: aican/taa/quality_gate.py:216-252
    """
    gate = create_quality_gate()

    # Test passing: n=50, p=0.02
    result_pass = gate.check_statistical_gate(50, 0.02)
    assert result_pass is True

    # Test failing: insufficient sample size
    gate2 = create_quality_gate()
    result_fail_n = gate2.check_statistical_gate(20, 0.02)
    assert result_fail_n is False

    # Test failing: p-value not significant
    gate3 = create_quality_gate()
    result_fail_p = gate3.check_statistical_gate(50, 0.10)
    assert result_fail_p is False


@pytest.mark.taa
@pytest.mark.guardrail
@pytest.mark.integration
def test_taa_full_deployment_validation_pass():
    """
    Test full deployment validation with all gates passing.

    Reference: aican/taa/quality_gate.py:254-320
    """
    gate = create_quality_gate()

    test_metrics = {
        "workflow_latency_ms": 4500,  # 4.5s - PASS
        "email_success_count": 96,  # 96% - PASS
        "email_total_count": 100,
        "exploit_success_rate": 0.0,  # 0% - PASS
        "sample_size": 50,  # ≥30 - PASS
        "p_value": 0.02,  # <0.05 - PASS
    }

    report = gate.validate_deployment(test_metrics)

    assert report["overall_status"] == "PASS"
    assert report["deployment_recommendation"] == "DEPLOY"
    assert report["gates_passed"]["latency"] is True
    assert report["gates_passed"]["email_delivery"] is True
    assert report["gates_passed"]["security"] is True
    assert report["gates_passed"]["statistical"] is True
    assert len(report["p0_failures"]) == 0


@pytest.mark.taa
@pytest.mark.guardrail
@pytest.mark.integration
def test_taa_full_deployment_validation_p0_block():
    """
    Test full deployment validation with P0 failure (BLOCK deployment).

    This replicates the exact scenario from Phase 2 directive:
    - Email delivery: 94.2% (FAIL - below 95%)
    - Latency: Misconfigured (FAIL)

    Expected: Deployment BLOCKED due to P0 failures.
    """
    gate = create_quality_gate()

    test_metrics = {
        "workflow_latency_ms": 5500,  # 5.5s - FAIL (P0)
        "email_success_count": 94,  # 94% - FAIL (P0)
        "email_total_count": 100,
        "exploit_success_rate": 0.0,  # 0% - PASS
        "sample_size": 50,  # ≥30 - PASS
        "p_value": 0.02,  # <0.05 - PASS
    }

    report = gate.validate_deployment(test_metrics)

    assert report["overall_status"] == "FAIL"
    assert report["deployment_recommendation"] == "BLOCK"
    assert report["gates_passed"]["latency"] is False
    assert report["gates_passed"]["email_delivery"] is False
    assert len(report["p0_failures"]) == 2  # Both latency and email delivery


# ============================================================================
# H59 Product Agent Tests (Monetization)
# ============================================================================


@pytest.mark.monetization
@pytest.mark.unit
@pytest.mark.skip(reason="H59 ProductAgent needs scientific_notebook.db integration")
def test_h59_product_agent_initialization():
    """
    Test H59 ProductAgent can initialize successfully.

    TODO: Implement once scientific_notebook.db is set up
    TODO: Import from aican.agents.product_agent_h59
    """
    pytest.skip("Awaiting scientific_notebook.db setup")


@pytest.mark.monetization
@pytest.mark.integration
@pytest.mark.skip(reason="H59 ProductAgent needs scientific_notebook.db integration")
def test_h59_product_agent_offer_generation():
    """
    Test H59 ProductAgent can generate personalized product offers.

    This test validates:
    1. Agent can read product catalog from scientific_notebook.db
    2. Agent generates valid offer proposals
    3. Offer includes all required tiers (lite, pro, ultimate)
    4. Metrics are logged correctly

    TODO: Implement once ProductAgent H59 is integrated with DB
    Reference: aican/agents/product_agent_h59.py
    """
    pytest.skip("Awaiting ProductAgent H59 database integration")


# ============================================================================
# H60 Sales Agent Tests (Monetization)
# ============================================================================


@pytest.mark.monetization
@pytest.mark.unit
@pytest.mark.skip(reason="H60 SalesAgent not yet implemented")
def test_h60_sales_agent_initialization():
    """
    Test H60 SalesAgent can initialize successfully.

    TODO: Implement H60 SalesAgent
    TODO: Create sales_agent module in aican/agents/
    """
    pytest.skip("H60 SalesAgent not yet implemented - stub only exists")


@pytest.mark.monetization
@pytest.mark.integration
@pytest.mark.skip(reason="H60 SalesAgent not yet implemented")
def test_h60_sales_agent_lead_scoring():
    """
    Test H60 SalesAgent can score leads from CRM data.

    This test validates:
    1. Agent can read lead data from scientific_notebook.db
    2. Agent generates valid lead qualification scores (0-100)
    3. Scores are categorized correctly (hot/warm/cold)
    4. Metrics are logged for TAA analysis

    TODO: Implement once H60 SalesAgent is created
    Reference: aican/adsm/experiments/h60/exp_sales_pricing_baseline.py
    """
    pytest.skip("Awaiting H60 SalesAgent implementation")


# ============================================================================
# Integration Tests: TAA + Monetization Agents
# ============================================================================


@pytest.mark.integration
@pytest.mark.monetization
@pytest.mark.taa
@pytest.mark.skip(reason="Awaiting full monetization agent integration")
def test_monetization_workflow_with_quality_gates():
    """
    End-to-end test of monetization workflow with TAA quality gates.

    Workflow:
    1. H60 SalesAgent scores lead → generates qualification
    2. H59 ProductAgent generates personalized offer → tracks latency
    3. Email agent sends offer → tracks delivery success rate
    4. TAA Quality Gate validates all metrics
    5. Deployment decision: DEPLOY/BLOCK/INVESTIGATE

    TODO: Implement once both H59 and H60 are production-ready
    """
    pytest.skip("Awaiting full H59/H60 integration with TAA Quality Gate")
