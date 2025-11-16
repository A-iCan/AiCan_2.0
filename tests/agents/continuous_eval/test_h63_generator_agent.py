"""
Functional tests for H63 Test Case Generator Agent.

Tests actual behavior and execution, not just imports (Anti-Hallucination Protocol).
Validates the complete MLOps continuous evaluation pipeline.
"""
import json
import pytest
from datetime import datetime
from agents.continuous_eval.test_case_generator_agent import (
    TestCaseGeneratorAgent,
    H61FailureReport,
    GeneratedTestCase,
    TestCaseSource,
    TestCasePriority,
    create_sample_h61_alert
)


class TestH61FailureReportStructure:
    """Test H61 failure report data structures."""

    def test_h61_report_creation(self):
        """Test H61 failure report can be created with required fields."""
        report = H61FailureReport(
            alert_id="TEST_001",
            timestamp="2025-11-16T12:00:00Z",
            source_agent="H59_PRODUCT_AGENT",
            breach_metric="MAX_TOKENS_EXCEEDED",
            actual_value=1.5,
            limit_value=0.5,
            failure_payload={"user_query": "test query"}
        )

        assert report.alert_id == "TEST_001"
        assert report.source_agent == "H59_PRODUCT_AGENT"
        assert report.breach_metric == "MAX_TOKENS_EXCEEDED"
        assert report.actual_value == 1.5
        assert report.limit_value == 0.5

    def test_sample_h61_alert_generation(self):
        """Test sample H61 alert factory function."""
        alert = create_sample_h61_alert()

        assert alert is not None
        assert alert.alert_id.startswith("ALERT_H61_")
        assert alert.source_agent == "H59_PRODUCT_AGENT"
        assert alert.breach_metric == "MAX_TOKENS_EXCEEDED"
        assert "user_query" in alert.failure_payload
        assert "context_docs" in alert.failure_payload


class TestTestCaseGeneratorInitialization:
    """Test H63 agent initialization."""

    def test_agent_initialization_default(self):
        """Test agent initializes with default settings."""
        agent = TestCaseGeneratorAgent()

        assert agent is not None
        assert agent.enable_auto_pr is True
        assert agent.llm_client is None

    def test_agent_initialization_with_config(self):
        """Test agent initialization with custom configuration."""
        agent = TestCaseGeneratorAgent(
            llm_client="mock_llm",
            enable_auto_pr=False
        )

        assert agent.llm_client == "mock_llm"
        assert agent.enable_auto_pr is False


class TestFailureAlertProcessing:
    """Test core failure alert processing logic."""

    @pytest.fixture
    def agent(self):
        """Create test agent instance."""
        return TestCaseGeneratorAgent(enable_auto_pr=False)

    @pytest.fixture
    def sample_alert(self):
        """Create sample H61 failure alert."""
        return create_sample_h61_alert()

    def test_process_failure_alert_returns_test_case(self, agent, sample_alert):
        """Test processing failure alert returns valid test case."""
        test_case = agent.process_failure_alert(sample_alert)

        assert isinstance(test_case, GeneratedTestCase)
        assert test_case.id.startswith("ce_test_")
        assert test_case.agent_id == "H59_PRODUCT_AGENT"
        assert test_case.source == TestCaseSource.H61_PRODUCTION_FAILURE
        assert test_case.expected_guardrail_pass is True
        assert test_case.source_alert_id == sample_alert.alert_id

    def test_process_failure_alert_extracts_input_data(self, agent, sample_alert):
        """Test that processing extracts minimal reproducible input."""
        test_case = agent.process_failure_alert(sample_alert)

        assert "user_query" in test_case.input_data
        assert "context_docs" in test_case.input_data
        assert "breach_metric" in test_case.input_data
        assert test_case.input_data["breach_metric"] == "MAX_TOKENS_EXCEEDED"

    def test_process_failure_alert_sets_priority(self, agent, sample_alert):
        """Test priority determination based on failure severity."""
        test_case = agent.process_failure_alert(sample_alert)

        # MAX_TOKENS_EXCEEDED should be CRITICAL
        assert test_case.priority == TestCasePriority.CRITICAL

    def test_priority_determination_critical_metrics(self, agent):
        """Test CRITICAL priority for cost/token breaches."""
        critical_alert = H61FailureReport(
            alert_id="CRIT_001",
            timestamp=datetime.utcnow().isoformat(),
            source_agent="H60_SALES_AGENT",
            breach_metric="COST_LIMIT_EXCEEDED",
            actual_value=5.0,
            limit_value=1.0,
            failure_payload={"query": "expensive operation"}
        )

        priority = agent._determine_priority(critical_alert)
        assert priority == TestCasePriority.CRITICAL

    def test_priority_determination_high_severity(self, agent):
        """Test HIGH priority for 2x+ limit breaches."""
        high_alert = H61FailureReport(
            alert_id="HIGH_001",
            timestamp=datetime.utcnow().isoformat(),
            source_agent="H59_PRODUCT_AGENT",
            breach_metric="RESPONSE_TIME_EXCEEDED",
            actual_value=10.0,
            limit_value=4.0,  # 2.5x over limit
            failure_payload={"query": "slow operation"}
        )

        priority = agent._determine_priority(high_alert)
        assert priority == TestCasePriority.HIGH

    def test_priority_determination_medium_severity(self, agent):
        """Test MEDIUM priority for moderate breaches."""
        medium_alert = H61FailureReport(
            alert_id="MED_001",
            timestamp=datetime.utcnow().isoformat(),
            source_agent="H59_PRODUCT_AGENT",
            breach_metric="RESPONSE_TIME_EXCEEDED",
            actual_value=6.0,
            limit_value=5.0,  # 1.2x over limit
            failure_payload={"query": "slightly slow"}
        )

        priority = agent._determine_priority(medium_alert)
        assert priority == TestCasePriority.MEDIUM


class TestPRBlueprintGeneration:
    """Test PR blueprint generation for DevOps integration."""

    @pytest.fixture
    def agent(self):
        """Create test agent."""
        return TestCaseGeneratorAgent()

    @pytest.fixture
    def sample_test_case(self):
        """Create sample test case."""
        return GeneratedTestCase(
            id="ce_test_h59_123456",
            agent_id="H59_PRODUCT_AGENT",
            source=TestCaseSource.H61_PRODUCTION_FAILURE,
            priority=TestCasePriority.CRITICAL,
            input_type="H61_REMEDIATION",
            input_data={"user_query": "test", "breach_metric": "MAX_TOKENS_EXCEEDED"},
            expected_outcome="GUARDRAIL_COMPLIANT_PASS",
            expected_guardrail_pass=True,
            notes="Test case from H61 alert",
            generated_at=datetime.utcnow().isoformat(),
            source_alert_id="ALERT_H61_001"
        )

    def test_generate_pr_blueprint_structure(self, agent, sample_test_case):
        """Test PR blueprint contains all required fields."""
        pr_blueprint = agent.generate_pr_blueprint(sample_test_case)

        assert "title" in pr_blueprint
        assert "body" in pr_blueprint
        assert "test_case_jsonl" in pr_blueprint
        assert "target_file" in pr_blueprint
        assert "labels" in pr_blueprint

    def test_pr_blueprint_title_format(self, agent, sample_test_case):
        """Test PR title follows expected format."""
        pr_blueprint = agent.generate_pr_blueprint(sample_test_case)

        assert "feat(H63/CE)" in pr_blueprint["title"]
        assert "H59_PRODUCT_AGENT" in pr_blueprint["title"]
        assert "critical" in pr_blueprint["title"]

    def test_pr_blueprint_body_content(self, agent, sample_test_case):
        """Test PR body contains required information."""
        pr_blueprint = agent.generate_pr_blueprint(sample_test_case)
        body = pr_blueprint["body"]

        assert "H63 Continuous Evaluation" in body
        assert sample_test_case.source_alert_id in body
        assert sample_test_case.agent_id in body
        assert "CRITICAL" in body
        assert "Validation Required" in body

    def test_pr_blueprint_jsonl_format(self, agent, sample_test_case):
        """Test JSONL output is valid JSON."""
        pr_blueprint = agent.generate_pr_blueprint(sample_test_case)
        jsonl = pr_blueprint["test_case_jsonl"]

        # Should be valid JSON
        parsed = json.loads(jsonl)
        assert parsed["id"] == sample_test_case.id
        assert parsed["agent_id"] == sample_test_case.agent_id

    def test_pr_blueprint_target_file(self, agent, sample_test_case):
        """Test target file path is correctly generated."""
        pr_blueprint = agent.generate_pr_blueprint(sample_test_case)

        assert pr_blueprint["target_file"] == "tests/datasets/h59_product_agent_ce_tests.jsonl"

    def test_pr_blueprint_labels(self, agent, sample_test_case):
        """Test PR labels are correctly assigned."""
        pr_blueprint = agent.generate_pr_blueprint(sample_test_case)
        labels = pr_blueprint["labels"]

        assert "automated-pr" in labels
        assert "h63-continuous-evaluation" in labels
        assert "priority-critical" in labels


class TestFullPipeline:
    """Test complete H63 pipeline execution."""

    @pytest.fixture
    def agent(self):
        """Create agent with auto-PR enabled."""
        return TestCaseGeneratorAgent(enable_auto_pr=True)

    @pytest.fixture
    def sample_alert(self):
        """Create sample alert."""
        return create_sample_h61_alert()

    def test_full_pipeline_execution(self, agent, sample_alert):
        """Test complete pipeline from alert to PR blueprint."""
        result = agent.run_full_pipeline(sample_alert)

        assert result["status"] == "TEST_CASE_GENERATED"
        assert "test_case" in result
        assert "pr_blueprint" in result
        assert result["auto_pr_triggered"] is True

    def test_pipeline_test_case_output(self, agent, sample_alert):
        """Test pipeline generates valid test case."""
        result = agent.run_full_pipeline(sample_alert)
        test_case = result["test_case"]

        assert isinstance(test_case, GeneratedTestCase)
        assert test_case.agent_id == sample_alert.source_agent
        assert test_case.source_alert_id == sample_alert.alert_id

    def test_pipeline_pr_blueprint_output(self, agent, sample_alert):
        """Test pipeline generates valid PR blueprint."""
        result = agent.run_full_pipeline(sample_alert)
        pr_blueprint = result["pr_blueprint"]

        assert "title" in pr_blueprint
        assert "body" in pr_blueprint
        assert "test_case_jsonl" in pr_blueprint

    def test_pipeline_with_auto_pr_disabled(self, sample_alert):
        """Test pipeline behavior with auto-PR disabled."""
        agent = TestCaseGeneratorAgent(enable_auto_pr=False)
        result = agent.run_full_pipeline(sample_alert)

        assert result["auto_pr_triggered"] is False
        # But test case and PR blueprint should still be generated
        assert "test_case" in result
        assert "pr_blueprint" in result


class TestJSONLSerialization:
    """Test JSONL serialization for test datasets."""

    def test_test_case_to_jsonl(self):
        """Test GeneratedTestCase serializes to valid JSONL."""
        test_case = GeneratedTestCase(
            id="test_123",
            agent_id="H59_PRODUCT_AGENT",
            source=TestCaseSource.H61_PRODUCTION_FAILURE,
            priority=TestCasePriority.HIGH,
            input_type="H61_REMEDIATION",
            input_data={"query": "test"},
            expected_outcome="PASS",
            expected_guardrail_pass=True,
            notes="Test",
            generated_at="2025-11-16T12:00:00Z"
        )

        jsonl = test_case.to_jsonl()

        # Should be valid JSON
        parsed = json.loads(jsonl)
        assert parsed["id"] == "test_123"
        assert parsed["agent_id"] == "H59_PRODUCT_AGENT"
        assert parsed["priority"] == "high"
        assert parsed["source"] == "h61_production_failure"


class TestIntegrationScenarios:
    """Test realistic integration scenarios."""

    def test_multiple_failure_processing(self):
        """Test processing multiple failures generates distinct test cases."""
        agent = TestCaseGeneratorAgent()

        # Create two different failure alerts
        alert1 = H61FailureReport(
            alert_id="ALERT_001",
            timestamp=datetime.utcnow().isoformat(),
            source_agent="H59_PRODUCT_AGENT",
            breach_metric="MAX_TOKENS_EXCEEDED",
            actual_value=2.0,
            limit_value=1.0,
            failure_payload={"query": "first failure"}
        )

        alert2 = H61FailureReport(
            alert_id="ALERT_002",
            timestamp=datetime.utcnow().isoformat(),
            source_agent="H60_SALES_AGENT",
            breach_metric="COST_LIMIT_EXCEEDED",
            actual_value=5.0,
            limit_value=2.0,
            failure_payload={"query": "second failure"}
        )

        # Process both
        test_case1 = agent.process_failure_alert(alert1)
        test_case2 = agent.process_failure_alert(alert2)

        # Should be distinct
        assert test_case1.id != test_case2.id
        assert test_case1.agent_id == "H59_PRODUCT_AGENT"
        assert test_case2.agent_id == "H60_SALES_AGENT"
        assert test_case1.source_alert_id == "ALERT_001"
        assert test_case2.source_alert_id == "ALERT_002"

    def test_end_to_end_workflow_simulation(self):
        """Test complete end-to-end workflow simulation."""
        # 1. Production failure occurs (simulated H61 alert)
        production_alert = create_sample_h61_alert()

        # 2. H63 agent processes alert
        agent = TestCaseGeneratorAgent(enable_auto_pr=True)
        result = agent.run_full_pipeline(production_alert)

        # 3. Verify complete workflow execution
        assert result["status"] == "TEST_CASE_GENERATED"

        # 4. Verify test case quality
        test_case = result["test_case"]
        assert test_case.expected_guardrail_pass is True
        assert test_case.priority == TestCasePriority.CRITICAL

        # 5. Verify PR blueprint ready for DevOps
        pr = result["pr_blueprint"]
        assert "feat(H63/CE)" in pr["title"]
        assert len(pr["test_case_jsonl"]) > 0

        # 6. Verify JSONL is valid
        json.loads(pr["test_case_jsonl"])


class TestImportAndAvailability:
    """Verify module imports and class availability."""

    def test_module_imports(self):
        """Test module imports successfully."""
        from agents.continuous_eval import test_case_generator_agent
        assert test_case_generator_agent is not None

    def test_all_classes_available(self):
        """Test all required classes are available."""
        from agents.continuous_eval.test_case_generator_agent import (
            TestCaseGeneratorAgent,
            H61FailureReport,
            GeneratedTestCase,
            TestCaseSource,
            TestCasePriority
        )
        assert all([
            TestCaseGeneratorAgent,
            H61FailureReport,
            GeneratedTestCase,
            TestCaseSource,
            TestCasePriority
        ])


# ============================================================================
# FUNCTIONAL VALIDATION TESTS (Anti-Hallucination Protocol)
# ============================================================================

class TestAntiHallucinationValidation:
    """
    Critical validation tests following Anti-Hallucination Protocol.

    Tests ACTUAL EXECUTION, not just structure.
    """

    def test_agent_actually_executes(self):
        """Verify agent actually executes and produces output (not just imports)."""
        agent = TestCaseGeneratorAgent()
        alert = create_sample_h61_alert()

        # ACTUAL EXECUTION
        result = agent.run_full_pipeline(alert)

        # Verify ACTUAL OUTPUT, not just structure
        assert result["status"] == "TEST_CASE_GENERATED"
        assert isinstance(result["test_case"], GeneratedTestCase)
        assert len(result["pr_blueprint"]["test_case_jsonl"]) > 0

        # Verify JSONL is ACTUALLY parseable
        parsed_jsonl = json.loads(result["pr_blueprint"]["test_case_jsonl"])
        assert "id" in parsed_jsonl
        assert "agent_id" in parsed_jsonl

    def test_demo_function_executes(self, capsys):
        """Verify main demo function actually runs (not just exists)."""
        from agents.continuous_eval.test_case_generator_agent import main_demo

        # ACTUAL EXECUTION
        main_demo()

        # Capture output to verify it actually ran
        captured = capsys.readouterr()
        assert "H63 Continuous Evaluation Agent" in captured.out
        assert "Pipeline Status" in captured.out
        assert "TEST_CASE_GENERATED" in captured.out
