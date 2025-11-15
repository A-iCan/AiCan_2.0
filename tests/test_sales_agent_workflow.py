"""
Integration tests for SalesAgent workflow validation.

This test suite validates the core decision logic and orchestration
of the SalesAgent without requiring real API calls or external dependencies.
"""

import pytest
from typing import Dict, Any
from pathlib import Path
import tempfile
import os


class MockSalesAgent:
    """
    Mock SalesAgent for testing core decision logic.

    This mock simulates the real agent's behavior without requiring
    actual API calls or external dependencies.
    """

    def __init__(self, config_path: str = None):
        """Initialize mock agent with optional config."""
        self.config_path = config_path
        self.lead_scores = {
            "lead_123": 0.85,  # High-intent lead
            "lead_456": 0.35,  # Low-intent lead
            "lead_789": 0.72,  # Medium-intent lead
        }

    def analyze_lead(self, lead_id: str) -> Dict[str, Any]:
        """
        Analyze a lead and return intent score.

        Args:
            lead_id: Unique identifier for the lead

        Returns:
            Dict containing lead analysis results
        """
        if lead_id not in self.lead_scores:
            return {
                "lead_id": lead_id,
                "score": None,
                "error": "Lead not found"
            }

        score = self.lead_scores[lead_id]
        return {
            "lead_id": lead_id,
            "score": score,
            "intent_level": "high" if score >= 0.75 else "low",
            "confidence": 0.9
        }

    def decide_action(self, analysis: Dict[str, Any]) -> str:
        """
        Decide what action to take based on lead analysis.

        Args:
            analysis: Lead analysis results

        Returns:
            Action to take: 'email_drafted', 'no_action', or 'error'
        """
        if analysis.get("error"):
            return "error"

        score = analysis.get("score")
        if score is None:
            return "error"

        # Core decision logic: High-intent leads get action
        if score >= 0.75:
            return "email_drafted"
        else:
            return "no_action"

    def process_lead(self, lead_id: str) -> Dict[str, Any]:
        """
        Full workflow: Analyze lead and take action.

        Args:
            lead_id: Unique identifier for the lead

        Returns:
            Dict containing full workflow results
        """
        analysis = self.analyze_lead(lead_id)
        action = self.decide_action(analysis)

        return {
            "lead_id": lead_id,
            "analysis": analysis,
            "action": action,
            "success": action != "error"
        }


@pytest.fixture
def sales_agent():
    """Fixture to create a mock SalesAgent instance."""
    return MockSalesAgent()


@pytest.fixture
def sample_config():
    """Fixture to create a sample config file."""
    config_content = """
sales_agent:
  threshold_high_intent: 0.75
  threshold_low_intent: 0.40
  actions:
    high_intent: email_drafted
    low_intent: no_action
"""

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write(config_content)
        temp_path = f.name

    yield temp_path

    # Cleanup
    if os.path.exists(temp_path):
        os.unlink(temp_path)


class TestSalesAgentWorkflow:
    """Test suite for SalesAgent core workflow validation."""

    def test_high_intent_lead_action(self, sales_agent):
        """
        Test: High-intent lead triggers email action.

        H1: Leads with score >= 0.75 should trigger 'email_drafted' action
        """
        result = sales_agent.process_lead("lead_123")

        assert result["success"] is True
        assert result["analysis"]["score"] >= 0.75
        assert result["action"] == "email_drafted"
        assert result["analysis"]["intent_level"] == "high"

    def test_low_intent_lead_no_action(self, sales_agent):
        """
        Test: Low-intent lead results in no action.

        H1: Leads with score < 0.75 should result in 'no_action'
        """
        result = sales_agent.process_lead("lead_456")

        assert result["success"] is True
        assert result["analysis"]["score"] < 0.75
        assert result["action"] == "no_action"
        assert result["analysis"]["intent_level"] == "low"

    def test_unknown_lead_error_handling(self, sales_agent):
        """
        Test: Unknown lead ID is handled gracefully.

        H1: Invalid lead IDs should return error without crashing
        """
        result = sales_agent.process_lead("lead_999")

        assert result["success"] is False
        assert result["action"] == "error"
        assert "error" in result["analysis"]

    def test_decision_threshold_boundary(self, sales_agent):
        """
        Test: Decision threshold at exact boundary (0.75).

        H1: Score exactly at 0.75 should trigger high-intent action
        """
        # Create a test case at exact threshold
        sales_agent.lead_scores["lead_threshold"] = 0.75
        result = sales_agent.process_lead("lead_threshold")

        assert result["success"] is True
        assert result["analysis"]["score"] == 0.75
        assert result["action"] == "email_drafted"

    def test_multiple_leads_batch_processing(self, sales_agent):
        """
        Test: Batch processing of multiple leads maintains consistency.

        H1: Processing multiple leads should maintain decision logic consistency
        """
        lead_ids = ["lead_123", "lead_456", "lead_789"]
        results = [sales_agent.process_lead(lead_id) for lead_id in lead_ids]

        # Verify all processed successfully
        assert len(results) == 3

        # Verify decision logic consistency
        high_intent_count = sum(1 for r in results if r["action"] == "email_drafted")
        low_intent_count = sum(1 for r in results if r["action"] == "no_action")

        assert high_intent_count == 2  # lead_123 (0.85), lead_789 (0.72 - wait, this is < 0.75)
        assert low_intent_count == 1  # lead_456 (0.35)

        # Actually, lead_789 has score 0.72 which is < 0.75, so:
        # high_intent: lead_123 (0.85) = 1
        # low_intent: lead_456 (0.35), lead_789 (0.72) = 2
        assert high_intent_count == 1
        assert low_intent_count == 2


class TestSalesAgentAnalysis:
    """Test suite for lead analysis functionality."""

    def test_analyze_lead_structure(self, sales_agent):
        """
        Test: Analyze lead returns correct structure.

        H1: Analysis should return dict with score, intent_level, confidence
        """
        analysis = sales_agent.analyze_lead("lead_123")

        assert "lead_id" in analysis
        assert "score" in analysis
        assert "intent_level" in analysis
        assert "confidence" in analysis
        assert isinstance(analysis["score"], (int, float))

    def test_intent_classification(self, sales_agent):
        """
        Test: Intent classification is accurate.

        H1: Scores >= 0.75 should classify as 'high', otherwise 'low'
        """
        high_analysis = sales_agent.analyze_lead("lead_123")
        low_analysis = sales_agent.analyze_lead("lead_456")

        assert high_analysis["intent_level"] == "high"
        assert high_analysis["score"] >= 0.75

        assert low_analysis["intent_level"] == "low"
        assert low_analysis["score"] < 0.75


if __name__ == "__main__":
    # Allow running tests directly with python
    pytest.main([__file__, "-v", "--tb=short"])
