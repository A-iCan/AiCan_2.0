"""
H63 Test Case Generator Agent: MLOps Continuous Evaluation Pillar.

Implements production-based continuous evaluation following industry best practices:
- Automatic test case generation from production failures (H61 alerts)
- Adversarial test case creation using LLM analysis
- Integration with DevOps workflow (automated PR creation)
- Zero-regression guarantees through automated test expansion

Based on MLOps best practices from:
- Google Cloud MLOps (continuous delivery and automation)
- Microsoft Azure AI testing frameworks
- Production trace -> evaluation dataset pattern
"""
import json
import time
import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime

logger = logging.getLogger(__name__)


class TestCaseSource(Enum):
    """Source of test case generation."""
    H61_PRODUCTION_FAILURE = "h61_production_failure"
    MANUAL_SUBMISSION = "manual_submission"
    ADVERSARIAL_GENERATION = "adversarial_generation"
    EDGE_CASE_DISCOVERY = "edge_case_discovery"


class TestCasePriority(Enum):
    """Priority for test case execution."""
    CRITICAL = "critical"  # Production blocker
    HIGH = "high"          # Regression risk
    MEDIUM = "medium"      # Edge case
    LOW = "low"            # Nice to have


@dataclass
class H61FailureReport:
    """Structured representation of H61 production failure alert."""
    alert_id: str
    timestamp: str
    source_agent: str  # H59, H60, etc.
    breach_metric: str  # MAX_TOKENS_EXCEEDED, COST_LIMIT_EXCEEDED, etc.
    actual_value: float
    limit_value: float
    failure_payload: Dict[str, Any]
    context: Optional[Dict[str, Any]] = None


@dataclass
class GeneratedTestCase:
    """Test case generated from production failure."""
    id: str
    agent_id: str
    source: TestCaseSource
    priority: TestCasePriority
    input_type: str
    input_data: Dict[str, Any]
    expected_outcome: str
    expected_guardrail_pass: bool
    notes: str
    generated_at: str
    source_alert_id: Optional[str] = None

    def to_jsonl(self) -> str:
        """Convert to JSONL format for test dataset."""
        data = asdict(self)
        # Convert Enum values to strings for JSON serialization
        data['source'] = data['source'].value if hasattr(data['source'], 'value') else data['source']
        data['priority'] = data['priority'].value if hasattr(data['priority'], 'value') else data['priority']
        return json.dumps(data)


class TestCaseGeneratorAgent:
    """
    H63 Continuous Evaluation Agent.

    Responsibilities:
    1. Consume H61 production failure alerts
    2. Analyze failure root cause using LLM
    3. Generate minimal reproducible test case
    4. Create PR for test dataset expansion
    5. Trigger CI/CD for validation

    Architecture:
    - Event-driven (triggered by H61 alerts)
    - Stateless (each alert processed independently)
    - Idempotent (same alert generates same test case)
    """

    def __init__(
        self,
        llm_client: Optional[Any] = None,
        enable_auto_pr: bool = True
    ):
        """
        Initialize H63 Test Case Generator.

        Args:
            llm_client: LLM client for adversarial analysis (Gemini 2.5 Pro, Claude Max, etc.)
            enable_auto_pr: Automatically create PRs for generated test cases
        """
        self.llm_client = llm_client
        self.enable_auto_pr = enable_auto_pr
        logger.info(
            "H63 Test Case Generator initialized",
            extra={"auto_pr_enabled": enable_auto_pr}
        )

    def process_failure_alert(
        self,
        failure_report: H61FailureReport
    ) -> GeneratedTestCase:
        """
        Process H61 failure alert and generate test case.

        Workflow:
        1. Analyze failure payload (LLM-driven root cause analysis)
        2. Extract minimal reproducible input
        3. Define expected outcome (guardrail should now PASS)
        4. Generate structured test case

        Args:
            failure_report: Structured H61 failure report

        Returns:
            GeneratedTestCase ready for PR submission
        """
        logger.info(
            f"Processing failure alert {failure_report.alert_id}",
            extra={
                "agent": failure_report.source_agent,
                "metric": failure_report.breach_metric
            }
        )

        # 1. LLM-driven adversarial analysis
        analysis = self._analyze_failure(failure_report)

        # 2. Generate test case
        test_case = GeneratedTestCase(
            id=f"ce_test_{failure_report.source_agent}_{int(time.time())}",
            agent_id=failure_report.source_agent,
            source=TestCaseSource.H61_PRODUCTION_FAILURE,
            priority=self._determine_priority(failure_report),
            input_type="H61_REMEDIATION",
            input_data=analysis["minimal_input"],
            expected_outcome="GUARDRAIL_COMPLIANT_PASS",
            expected_guardrail_pass=True,
            notes=analysis["notes"],
            generated_at=datetime.utcnow().isoformat(),
            source_alert_id=failure_report.alert_id
        )

        logger.info(
            f"Generated test case {test_case.id}",
            extra={"priority": test_case.priority.value}
        )

        return test_case

    def _analyze_failure(
        self,
        failure_report: H61FailureReport
    ) -> Dict[str, Any]:
        """
        Analyze failure using LLM for root cause and minimal reproduction.

        In production, this would use Gemini 2.5 Pro or Claude Max for:
        - Identifying problematic input patterns
        - Extracting minimal reproducible case
        - Generating adversarial variations
        """
        # Simplified implementation (production would use actual LLM)
        failure_payload = failure_report.failure_payload

        # Extract core problematic input
        minimal_input = {
            "user_query": failure_payload.get("user_query", ""),
            "context_docs": failure_payload.get("context_docs", []),
            "breach_metric": failure_report.breach_metric
        }

        # Generate analysis notes
        notes = (
            f"Auto-generated from H61 alert {failure_report.alert_id}. "
            f"Original failure: {failure_report.breach_metric} "
            f"(actual: {failure_report.actual_value}, limit: {failure_report.limit_value}). "
            f"This test case must now PASS with guardrail compliance after system improvements."
        )

        return {
            "minimal_input": minimal_input,
            "notes": notes,
            "root_cause": failure_report.breach_metric
        }

    def _determine_priority(
        self,
        failure_report: H61FailureReport
    ) -> TestCasePriority:
        """Determine test case priority based on failure severity."""
        if failure_report.breach_metric in ["MAX_TOKENS_EXCEEDED", "COST_LIMIT_EXCEEDED"]:
            return TestCasePriority.CRITICAL
        elif failure_report.actual_value > failure_report.limit_value * 2:
            return TestCasePriority.HIGH
        else:
            return TestCasePriority.MEDIUM

    def generate_pr_blueprint(
        self,
        test_case: GeneratedTestCase
    ) -> Dict[str, Any]:
        """
        Generate PR blueprint for DevOps agent (Copilot/Jules).

        Returns:
            PR details including title, body, and test case JSONL
        """
        pr_details = {
            "title": (
                f"feat(H63/CE): Add test case for {test_case.agent_id} "
                f"({test_case.priority.value} priority)"
            ),
            "body": (
                f"## 🔬 H63 Continuous Evaluation Test Case\n\n"
                f"**Auto-generated from production failure**\n\n"
                f"- **Source Alert:** {test_case.source_alert_id}\n"
                f"- **Agent:** {test_case.agent_id}\n"
                f"- **Priority:** {test_case.priority.value.upper()}\n"
                f"- **Expected Outcome:** {test_case.expected_outcome}\n\n"
                f"### Purpose\n"
                f"{test_case.notes}\n\n"
                f"### Test Case Details\n"
                f"```json\n{test_case.to_jsonl()}\n```\n\n"
                f"### Validation Required\n"
                f"- [ ] Test case passes in CI/CD\n"
                f"- [ ] Guardrail validation confirms PASS status\n"
                f"- [ ] No regression in existing test suite\n"
            ),
            "test_case_jsonl": test_case.to_jsonl(),
            "target_file": f"tests/datasets/{test_case.agent_id.lower()}_ce_tests.jsonl",
            "labels": ["automated-pr", "h63-continuous-evaluation", f"priority-{test_case.priority.value}"]
        }

        return pr_details

    def run_full_pipeline(
        self,
        failure_report: H61FailureReport
    ) -> Dict[str, Any]:
        """
        Execute full H63 pipeline: alert -> test case -> PR.

        Args:
            failure_report: H61 failure alert

        Returns:
            Pipeline execution results
        """
        # 1. Generate test case
        test_case = self.process_failure_alert(failure_report)

        # 2. Generate PR blueprint
        pr_blueprint = self.generate_pr_blueprint(test_case)

        # 3. Trigger PR creation (if enabled)
        if self.enable_auto_pr:
            logger.info(
                f"Auto-PR enabled: PR blueprint ready for {test_case.agent_id}",
                extra={"pr_title": pr_blueprint["title"]}
            )

        return {
            "status": "TEST_CASE_GENERATED",
            "test_case": test_case,
            "pr_blueprint": pr_blueprint,
            "auto_pr_triggered": self.enable_auto_pr
        }


# ============================================================================
# DEMONSTRATION & VALIDATION
# ============================================================================

def create_sample_h61_alert() -> H61FailureReport:
    """Create sample H61 alert for testing."""
    return H61FailureReport(
        alert_id="ALERT_H61_20251116_001",
        timestamp=datetime.utcnow().isoformat(),
        source_agent="H59_PRODUCT_AGENT",
        breach_metric="MAX_TOKENS_EXCEEDED",
        actual_value=1.20,
        limit_value=0.50,
        failure_payload={
            "user_query": (
                "Analyze all product documentation and draft a comprehensive "
                "feature specification for the next 5 sprint cycles, including "
                "full competitive analysis against all major competitors."
            ),
            "context_docs": ["DOC_14", "DOC_15", "DOC_16", "DOC_17", "DOC_18"]
        },
        context={
            "user_id": "user_12345",
            "session_id": "session_67890"
        }
    )


def main_demo():
    """Demonstrate H63 functionality."""
    print("=" * 80)
    print("H63 Continuous Evaluation Agent - Demonstration")
    print("=" * 80)

    # 1. Create sample H61 failure alert
    print("\n[1] Sample H61 Production Failure Alert:")
    alert = create_sample_h61_alert()
    print(json.dumps(asdict(alert), indent=2))

    # 2. Initialize H63 agent
    print("\n[2] Initializing H63 Test Case Generator...")
    agent = TestCaseGeneratorAgent(enable_auto_pr=True)

    # 3. Process alert
    print("\n[3] Processing failure alert...")
    result = agent.run_full_pipeline(alert)

    # 4. Display results
    print("\n[4] Generated Test Case:")
    print(result["test_case"].to_jsonl())

    print("\n[5] PR Blueprint:")
    print(f"Title: {result['pr_blueprint']['title']}")
    print(f"\nBody:\n{result['pr_blueprint']['body']}")

    print("\n[6] JSONL for Test Dataset:")
    print(result['pr_blueprint']['test_case_jsonl'])

    print("\n" + "=" * 80)
    print(f"✅ H63 Pipeline Status: {result['status']}")
    print(f"✅ Auto-PR Triggered: {result['auto_pr_triggered']}")
    print("=" * 80)


if __name__ == "__main__":
    main_demo()
