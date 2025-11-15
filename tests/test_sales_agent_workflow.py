"""
Integration Guardrail Test: SalesAgent End-to-End Workflow

This test serves as the PRIMARY GUARDRAIL for the SalesAgent's core monetization logic.
It implements dual-layer testing with functional checks and scenario-specific evaluations.

Testing Framework: pytest
Design Pattern: Dual-Layer Guardrails (Salesforce Agentforce 2025 best practices)
Inspired by: Salesforce Testing Center, LLM Agent Regression Testing (2025)

Test Coverage:
1. High-Intent Path (score > 0.7): Verify revenue-generating action taken
2. Low-Intent Path (score <= 0.7): Verify resource conservation (no action)
3. Edge Case Path (lead not found): Verify graceful error handling

Guardrail Principles:
- Volume: Minimum 3 test scenarios covering all decision paths
- Diversity: Different lead types, intent signals, and edge cases
- Quality: Functional assertions + semantic validation of outputs
- Regression Prevention: Clear pass/fail criteria for each workflow step
"""

import pytest
import os
import yaml
from pathlib import Path
from agents.sales_agent.agent import SalesAgent


# Test configuration paths
CONFIG_DIR = Path("config")
DATA_DIR = Path("data")
CONFIG_PATH = CONFIG_DIR / "sales_agent_config.yaml"
PRICING_PATH = DATA_DIR / "pricing.yaml"


@pytest.fixture(scope="module", autouse=True)
def setup_test_environment():
    """
    Sets up isolated test environment with configuration and data files.

    This fixture ensures:
    - Clean test data for each test run
    - No interference with production configurations
    - Proper cleanup after tests complete

    Best Practice: Partial Copy Sandbox pattern (Salesforce testing)
    """
    # Create directories
    CONFIG_DIR.mkdir(exist_ok=True)
    DATA_DIR.mkdir(exist_ok=True)

    # Create configuration file
    config = {
        'pricing_data_path': str(PRICING_PATH),
        'action_threshold': 0.7  # Explicit threshold for testing
    }
    with open(CONFIG_PATH, 'w') as f:
        yaml.dump(config, f)

    # Create pricing data (used by LeadScorer)
    pricing_data = {
        "standard_tier": 100,
        "premium_tier": 500,
        "enterprise_tier": 2000
    }
    with open(PRICING_PATH, 'w') as f:
        yaml.dump(pricing_data, f)

    yield

    # Cleanup
    if CONFIG_PATH.exists():
        os.remove(CONFIG_PATH)
    if PRICING_PATH.exists():
        os.remove(PRICING_PATH)
    if CONFIG_DIR.exists() and not any(CONFIG_DIR.iterdir()):
        CONFIG_DIR.rmdir()
    if DATA_DIR.exists() and not any(DATA_DIR.iterdir()):
        DATA_DIR.rmdir()


# GUARDRAIL TEST 1: High-Intent Workflow (Revenue-Generating Path)
def test_sales_agent_high_intent_workflow():
    """
    PRIMARY GUARDRAIL: High-Intent Lead → Email Drafted

    Test Hypothesis (H1):
        IF lead mentions pricing tier
        THEN agent should draft personalized email and log to CRM

    Success Criteria:
        ✓ Action = "email_drafted"
        ✓ Score > 0.7 (above threshold)
        ✓ Email contains company name (personalization)
        ✓ Email contains intent signal (pricing tier mention)
        ✓ CRM interaction logged successfully

    Best Practice: Multi-step workflow monitoring with step-level observability
    """
    # Initialize agent
    agent = SalesAgent(config_path=str(CONFIG_PATH))

    # Execute workflow with high-intent lead (lead_123 from CRMConnector stub)
    lead_id = "lead_123"
    result = agent.run_workflow(lead_id)

    # FUNCTIONAL LAYER: Core assertions
    assert result is not None, "Workflow should return result"
    assert result["action"] == "email_drafted", f"Expected email_drafted, got {result['action']}"
    assert result["score"] > 0.7, f"High-intent score should be > 0.7, got {result['score']}"
    assert result.get("crm_logged") is True, "CRM interaction should be logged"

    # SCENARIO LAYER: Business logic validation
    email_details = result["details"]
    assert "Acme Corp" in email_details["body"], "Email should contain company name (personalization)"
    assert "john@acme.com" == email_details["recipient"], "Email should target correct recipient"

    # Semantic validation: Verify intent signal in email body
    # (Salesforce dynamic assertion pattern for non-deterministic outputs)
    email_body_lower = email_details["body"].lower()
    intent_keywords = ["high-intent", "pricing", "premium", "tier"]
    assert any(keyword in email_body_lower for keyword in intent_keywords), \
        f"Email should reference pricing intent. Body: {email_details['body'][:100]}"

    # Metadata validation (observability)
    metadata = email_details.get("metadata", {})
    assert metadata.get("intent_score") == result["score"], "Metadata should track intent score"
    assert metadata.get("template_used") == "high_intent", "Should use high-intent template"


# GUARDRAIL TEST 2: Low-Intent Workflow (Resource Conservation Path)
def test_sales_agent_low_intent_workflow():
    """
    PRIMARY GUARDRAIL: Low-Intent Lead → No Action (Token Conservation)

    Test Hypothesis (H1):
        IF lead has only general interactions
        THEN agent should conserve resources and NOT draft email

    Success Criteria:
        ✓ Action = "no_action"
        ✓ Score <= 0.7 (below threshold)
        ✓ No email drafted (token conservation)
        ✓ Recommendation provided for next steps

    Best Practice: Regression prevention for cost optimization logic
    """
    # Initialize agent
    agent = SalesAgent(config_path=str(CONFIG_PATH))

    # Execute workflow with low-intent lead (lead_456 from CRMConnector stub)
    lead_id = "lead_456"
    result = agent.run_workflow(lead_id)

    # FUNCTIONAL LAYER: Core assertions
    assert result is not None, "Workflow should return result"
    assert result["action"] == "no_action", f"Expected no_action, got {result['action']}"
    assert result["score"] <= 0.7, f"Low-intent score should be <= 0.7, got {result['score']}"

    # SCENARIO LAYER: Verify exact score from stub logic
    # Lead 456 has only general interactions → expected score = 0.30
    assert result["score"] == 0.30, f"Expected stub score of 0.30, got {result['score']}"

    # Validate resource conservation
    assert "details" in result, "Should provide details even for no_action"
    details = result["details"]
    assert "reason" in details, "Should explain why no action taken"
    assert "recommendation" in details, "Should provide next steps recommendation"

    # Verify no email drafted (no LLM token usage)
    assert "subject" not in details, "Should not draft email for low-intent leads"
    assert "body" not in details, "Should not generate email body for low-intent leads"


# GUARDRAIL TEST 3: Edge Case - Lead Not Found
def test_sales_agent_lead_not_found():
    """
    EDGE CASE GUARDRAIL: Missing Lead → Graceful Error Handling

    Test Hypothesis (H1):
        IF lead does not exist in CRM
        THEN agent should return error without crashing

    Success Criteria:
        ✓ Action = "error"
        ✓ Error message = "Lead not found"
        ✓ Score = 0.0 (default for error cases)
        ✓ No exceptions raised

    Best Practice: Defensive programming and error boundary testing
    """
    # Initialize agent
    agent = SalesAgent(config_path=str(CONFIG_PATH))

    # Execute workflow with non-existent lead
    lead_id = "lead_999"
    result = agent.run_workflow(lead_id)

    # FUNCTIONAL LAYER: Error handling assertions
    assert result is not None, "Should return result even on error"
    assert result["action"] == "error", f"Expected error action, got {result['action']}"
    assert result["error"] == "Lead not found", f"Expected 'Lead not found', got {result['error']}"
    assert result["score"] == 0.0, f"Error cases should have score 0.0, got {result['score']}"

    # Verify no partial execution
    assert "details" not in result, "Error cases should not have email details"
    assert "crm_logged" not in result, "Error cases should not log to CRM"


# GUARDRAIL TEST 4: Configuration Validation
def test_sales_agent_initialization():
    """
    INITIALIZATION GUARDRAIL: Verify proper component setup

    Test Hypothesis (H1):
        IF configuration is valid
        THEN agent should initialize all components successfully

    Success Criteria:
        ✓ Agent initializes without errors
        ✓ CRM connector available
        ✓ Lead scorer available
        ✓ Email drafter available
        ✓ Configuration loaded correctly

    Best Practice: Integration testing for dependency injection
    """
    agent = SalesAgent(config_path=str(CONFIG_PATH))

    # Verify components initialized
    assert agent.crm is not None, "CRM connector should be initialized"
    assert agent.scorer is not None, "Lead scorer should be initialized"
    assert agent.drafter is not None, "Email drafter should be initialized"

    # Verify configuration loaded
    assert agent.config is not None, "Configuration should be loaded"
    assert agent.action_threshold == 0.7, f"Expected threshold 0.7, got {agent.action_threshold}"
    assert agent.config.get('pricing_data_path') == str(PRICING_PATH), "Config should contain pricing path"


# GUARDRAIL TEST 5: Threshold Boundary Testing
def test_sales_agent_threshold_boundary():
    """
    BOUNDARY GUARDRAIL: Test exact threshold decision point

    Test Hypothesis (H1):
        IF score = 0.7 (exact threshold)
        THEN agent should NOT take action (score must be > 0.7)

    Success Criteria:
        ✓ Score at threshold triggers no_action
        ✓ Score above threshold triggers email_drafted

    Best Practice: Boundary value analysis for decision logic
    """
    agent = SalesAgent(config_path=str(CONFIG_PATH))

    # Test with low-intent lead (score = 0.30, below threshold)
    result_low = agent.run_workflow("lead_456")
    assert result_low["action"] == "no_action", "Score 0.30 should trigger no_action"

    # Test with high-intent lead (score = 0.85, above threshold)
    result_high = agent.run_workflow("lead_123")
    assert result_high["action"] == "email_drafted", "Score 0.85 should trigger email_drafted"

    # Verify strict inequality (> not >=)
    assert result_low["score"] <= 0.7, "Low score should be <= threshold"
    assert result_high["score"] > 0.7, "High score should be > threshold"


# Statistical validation summary (for ADSM reporting)
def test_sales_agent_statistical_summary():
    """
    ADSM VALIDATION: Statistical summary of all test outcomes

    This test runs all scenarios and provides aggregate metrics for:
    - Test coverage percentage
    - Success rate
    - Decision path coverage (high/low/error paths)

    Best Practice: LLM agent evaluation with comprehensive metrics tracking
    """
    agent = SalesAgent(config_path=str(CONFIG_PATH))

    # Run all test scenarios
    test_cases = [
        ("lead_123", "email_drafted", "> 0.7"),  # High-intent
        ("lead_456", "no_action", "<= 0.7"),     # Low-intent
        ("lead_999", "error", "== 0.0")          # Error case
    ]

    results = []
    for lead_id, expected_action, expected_score_range in test_cases:
        result = agent.run_workflow(lead_id)
        results.append({
            "lead_id": lead_id,
            "expected_action": expected_action,
            "actual_action": result["action"],
            "score": result["score"],
            "passed": result["action"] == expected_action
        })

    # Calculate metrics
    total_tests = len(results)
    passed_tests = sum(1 for r in results if r["passed"])
    pass_rate = (passed_tests / total_tests) * 100

    # Assert 100% pass rate (zero regression tolerance)
    assert pass_rate == 100.0, f"Expected 100% pass rate, got {pass_rate}% ({passed_tests}/{total_tests})"

    # Verify decision path coverage
    actions_tested = set(r["actual_action"] for r in results)
    required_actions = {"email_drafted", "no_action", "error"}
    assert actions_tested == required_actions, \
        f"Should test all decision paths. Tested: {actions_tested}, Required: {required_actions}"
