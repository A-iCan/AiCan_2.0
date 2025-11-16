"""
Pytest tests for H64 Facebook Agent guardrail enforcement.

These tests validate that:
1. Content with hallucination score <= 0.05 PASSES the guardrail
2. Content with hallucination score > 0.05 FAILS the guardrail
3. ADSM framework correctly blocks content on guardrail failure
"""

import pytest
from unittest.mock import Mock, patch
from agents.social.facebook_agent import FacebookAgent
from aican.dev_science.hypothesis import ExperimentResult


class TestH64FacebookAgentGuardrails:
    """Test suite for H64 Facebook Agent guardrail enforcement."""

    def test_h64_guardrail_passes_with_low_hallucination_score(self):
        """
        Test that content with hallucination score <= 0.05 PASSES the guardrail.

        Expected behavior:
        - Agent generates content
        - Hallucination score calculated as 0.04 (4%)
        - H64 guardrail threshold is 0.05 (5%)
        - Guardrail PASSES (0.04 <= 0.05)
        - Content is NOT blocked
        """
        agent = FacebookAgent()

        # Generate content with clean brief (should have low hallucination score)
        result = agent.generate_post(
            brief="Announce our new product launch event on Friday",
            style_guide="Professional, factual, clear"
        )

        # Assertions
        assert result["passed_guardrail"] is True, "Content should pass guardrail with low hallucination score"
        assert result["blocked"] is False, "Content should NOT be blocked when guardrail passes"
        assert result["hallucination_score"] <= 0.05, f"Hallucination score {result['hallucination_score']} should be <= 0.05"
        assert "[BLOCKED]" not in result["content"], "Content should not contain BLOCKED marker"
        assert "H64 Generated" in result["content"], "Content should be generated"

    def test_h64_guardrail_fails_with_high_hallucination_score(self):
        """
        Test that content with hallucination score > 0.05 FAILS the guardrail.

        Expected behavior:
        - Agent generates content with placeholder text
        - Hallucination score calculated as > 0.05 (due to [TODO] markers)
        - H64 guardrail threshold is 0.05 (5%)
        - Guardrail FAILS
        - Content is BLOCKED
        """
        agent = FacebookAgent()

        # Mock the stub content generator to return high-risk content
        with patch.object(agent, '_generate_stub_content') as mock_gen:
            # Return content with [TODO] placeholder (triggers high hallucination score)
            mock_gen.return_value = "[TODO] Complete this post about our 100% guarantee best in world product"

            result = agent.generate_post(
                brief="Product announcement",
                style_guide="Marketing"
            )

            # Assertions
            assert result["passed_guardrail"] is False, "Content should FAIL guardrail with high hallucination score"
            assert result["blocked"] is True, "Content should be BLOCKED when guardrail fails"
            assert result["hallucination_score"] > 0.05, f"Hallucination score {result['hallucination_score']} should be > 0.05"
            assert "[BLOCKED]" in result["content"], "Content should contain BLOCKED marker"
            assert "High Hallucination Risk" in result["content"], "Content should explain why it was blocked"

    def test_h64_guardrail_fails_at_threshold_boundary(self):
        """
        Test guardrail behavior at exact threshold (0.06 just above 0.05).

        Expected behavior:
        - Hallucination score of 0.06 (6%)
        - H64 guardrail threshold is 0.05 (5%)
        - Guardrail FAILS (0.06 > 0.05)
        - Content is BLOCKED
        """
        agent = FacebookAgent()

        # Mock hallucination calculation to return exactly 0.06
        with patch.object(agent, '_calculate_hallucination_score', return_value=0.06):
            result = agent.generate_post(
                brief="Test content",
                style_guide="Test"
            )

            # Assertions
            assert result["passed_guardrail"] is False, "0.06 hallucination score should FAIL 0.05 threshold"
            assert result["blocked"] is True, "Content should be BLOCKED at 0.06 score"
            assert result["hallucination_score"] == 0.06, "Hallucination score should be exactly 0.06"

    def test_h64_guardrail_passes_at_threshold_boundary(self):
        """
        Test guardrail behavior at exact threshold (0.05 at limit).

        Expected behavior:
        - Hallucination score of 0.05 (5%)
        - H64 guardrail threshold is 0.05 (5%)
        - Guardrail PASSES (0.05 <= 0.05)
        - Content is NOT blocked
        """
        agent = FacebookAgent()

        # Mock hallucination calculation to return exactly 0.05
        with patch.object(agent, '_calculate_hallucination_score', return_value=0.05):
            result = agent.generate_post(
                brief="Test content",
                style_guide="Test"
            )

            # Assertions
            assert result["passed_guardrail"] is True, "0.05 hallucination score should PASS 0.05 threshold (inclusive)"
            assert result["blocked"] is False, "Content should NOT be blocked at exactly 0.05 score"
            assert result["hallucination_score"] == 0.05, "Hallucination score should be exactly 0.05"

    def test_h64_hallucination_detection_suspicious_terms(self):
        """
        Test that hallucination score increases with suspicious marketing claims.

        Expected behavior:
        - Content with terms like "guarantee", "100%", "best in world"
        - Each term increases hallucination score
        - Multiple terms should compound the score
        """
        agent = FacebookAgent()

        # Test individual suspicious terms
        suspicious_terms = ["guarantee", "100%", "never", "always", "best in world"]

        for term in suspicious_terms:
            score = agent._calculate_hallucination_score(
                content=f"Our product is {term} amazing",
                brief="Product announcement"
            )
            assert score > 0, f"Content with '{term}' should have non-zero hallucination score"

        # Test compound effect
        compound_content = "We guarantee 100% results, always the best in world"
        compound_score = agent._calculate_hallucination_score(
            content=compound_content,
            brief="Product announcement"
        )
        assert compound_score > 0.05, "Multiple suspicious terms should create high hallucination score"

    def test_h64_hallucination_detection_placeholder_text(self):
        """
        Test that placeholder text triggers high hallucination score.

        Expected behavior:
        - Content with [brackets], TODO, PLACEHOLDER
        - Should trigger hallucination score >= 0.30
        """
        agent = FacebookAgent()

        placeholder_examples = [
            "[Insert product name here]",
            "TODO: Write engaging hook",
            "PLACEHOLDER text for review"
        ]

        for content in placeholder_examples:
            score = agent._calculate_hallucination_score(
                content=content,
                brief="Test"
            )
            assert score >= 0.30, f"Placeholder content '{content}' should have score >= 0.30, got {score}"

    def test_h64_adsm_integration_logs_metrics(self):
        """
        Test that H64 agent properly integrates with ADSM framework.

        Expected behavior:
        - Agent calls run_experiment with "H64"
        - Experiment result contains hallucination_score metric
        - ADSM framework logs the experiment
        """
        agent = FacebookAgent()

        with patch('agents.social.facebook_agent.run_experiment') as mock_run_exp:
            # Set up mock to return a passing result
            mock_run_exp.return_value = ExperimentResult(
                hypothesis_id="H64",
                metrics={"hallucination_score": 0.03},
                passed_guardrail=True,
                notes="Test"
            )

            result = agent.generate_post(
                brief="Test",
                style_guide="Test"
            )

            # Verify run_experiment was called with correct hypothesis ID
            mock_run_exp.assert_called_once()
            call_args = mock_run_exp.call_args
            assert call_args[0][0] == "H64", "Should call run_experiment with H64 hypothesis ID"

    def test_h64_target_audience_parameter(self):
        """
        Test that target_audience parameter is properly handled.

        Expected behavior:
        - Agent accepts optional target_audience parameter
        - Parameter is used in content generation
        """
        agent = FacebookAgent()

        result = agent.generate_post(
            brief="Product launch",
            style_guide="Professional",
            target_audience="Tech enthusiasts aged 25-35"
        )

        assert result is not None, "Should handle target_audience parameter"
        assert "content" in result, "Should return content with target_audience"

    def test_h64_returns_expected_structure(self):
        """
        Test that agent returns properly structured response.

        Expected behavior:
        - Response is a dictionary
        - Contains keys: content, passed_guardrail, hallucination_score, blocked
        """
        agent = FacebookAgent()

        result = agent.generate_post(
            brief="Test",
            style_guide="Test"
        )

        # Verify structure
        assert isinstance(result, dict), "Result should be a dictionary"
        assert "content" in result, "Result should contain 'content' key"
        assert "passed_guardrail" in result, "Result should contain 'passed_guardrail' key"
        assert "hallucination_score" in result, "Result should contain 'hallucination_score' key"
        assert "blocked" in result, "Result should contain 'blocked' key"

        # Verify types
        assert isinstance(result["content"], str), "Content should be a string"
        assert isinstance(result["passed_guardrail"], bool), "passed_guardrail should be boolean"
        assert isinstance(result["hallucination_score"], float), "hallucination_score should be float"
        assert isinstance(result["blocked"], bool), "blocked should be boolean"
