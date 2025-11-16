"""
Pytest tests for H65 Instagram Agent guardrail enforcement.

These tests validate that:
1. Content with brand compliance score >= 0.90 PASSES the guardrail
2. Content with brand compliance score < 0.90 FAILS the guardrail
3. ADSM framework correctly blocks content on guardrail failure
"""

import pytest
from unittest.mock import Mock, patch
from agents.social.instagram_agent import InstagramAgent
from aican.dev_science.hypothesis import ExperimentResult


class TestH65InstagramAgentGuardrails:
    """Test suite for H65 Instagram Agent guardrail enforcement."""

    def test_h65_guardrail_passes_with_high_compliance_score(self):
        """
        Test that content with brand compliance score >= 0.90 PASSES the guardrail.

        Expected behavior:
        - Agent generates compliant caption and hashtags
        - Brand compliance score calculated as >= 0.90 (90%)
        - H65 guardrail threshold is 0.90 (90%)
        - Guardrail PASSES
        - Content is NOT blocked
        """
        agent = InstagramAgent()

        # Generate content with good parameters (should have high compliance)
        result = agent.generate_caption(
            image_description="Product photo on white background",
            brand_id="testbrand",
            campaign_context="Spring collection launch"
        )

        # Assertions
        assert result["passed_guardrail"] is True, "Content should pass guardrail with high compliance score"
        assert result["blocked"] is False, "Content should NOT be blocked when guardrail passes"
        assert result["brand_compliance_score"] >= 0.90, f"Compliance score {result['brand_compliance_score']} should be >= 0.90"
        assert "[BLOCKED]" not in result["caption"], "Caption should not contain BLOCKED marker"
        assert len(result["hashtags"]) > 0, "Should generate hashtags"
        assert "H65 Generated" in result["caption"], "Caption should be generated"

    def test_h65_guardrail_fails_with_low_compliance_score(self):
        """
        Test that content with brand compliance score < 0.90 FAILS the guardrail.

        Expected behavior:
        - Agent generates content with prohibited terms/spammy hashtags
        - Brand compliance score calculated as < 0.90
        - H65 guardrail threshold is 0.90 (90%)
        - Guardrail FAILS
        - Content is BLOCKED
        """
        agent = InstagramAgent()

        # Mock the stub content generator to return low-compliance content
        with patch.object(agent, '_generate_stub_content') as mock_gen:
            # Return content with prohibited terms and spammy hashtags
            mock_gen.return_value = (
                "Click here to buy now! Limited time guarantee!",
                ["#like4like", "#followforfollow", "#f4f", "#spam"]
            )

            result = agent.generate_caption(
                image_description="Product",
                brand_id="test"
            )

            # Assertions
            assert result["passed_guardrail"] is False, "Content should FAIL guardrail with low compliance score"
            assert result["blocked"] is True, "Content should be BLOCKED when guardrail fails"
            assert result["brand_compliance_score"] < 0.90, f"Compliance score {result['brand_compliance_score']} should be < 0.90"
            assert "[BLOCKED]" in result["caption"], "Caption should contain BLOCKED marker"
            assert "Low Brand Compliance" in result["caption"], "Caption should explain why it was blocked"
            assert len(result["hashtags"]) == 0, "Should not return hashtags when blocked"

    def test_h65_guardrail_fails_at_threshold_boundary(self):
        """
        Test guardrail behavior at exact threshold (0.89 just below 0.90).

        Expected behavior:
        - Brand compliance score of 0.89 (89%)
        - H65 guardrail threshold is 0.90 (90%)
        - Guardrail FAILS (0.89 < 0.90)
        - Content is BLOCKED
        """
        agent = InstagramAgent()

        # Mock compliance calculation to return exactly 0.89
        with patch.object(agent, '_calculate_brand_compliance_score', return_value=0.89):
            result = agent.generate_caption(
                image_description="Test",
                brand_id="test"
            )

            # Assertions
            assert result["passed_guardrail"] is False, "0.89 compliance score should FAIL 0.90 threshold"
            assert result["blocked"] is True, "Content should be BLOCKED at 0.89 score"
            assert result["brand_compliance_score"] == 0.89, "Compliance score should be exactly 0.89"

    def test_h65_guardrail_passes_at_threshold_boundary(self):
        """
        Test guardrail behavior at exact threshold (0.90 at limit).

        Expected behavior:
        - Brand compliance score of 0.90 (90%)
        - H65 guardrail threshold is 0.90 (90%)
        - Guardrail PASSES (0.90 >= 0.90)
        - Content is NOT blocked
        """
        agent = InstagramAgent()

        # Mock compliance calculation to return exactly 0.90
        with patch.object(agent, '_calculate_brand_compliance_score', return_value=0.90):
            result = agent.generate_caption(
                image_description="Test",
                brand_id="test"
            )

            # Assertions
            assert result["passed_guardrail"] is True, "0.90 compliance score should PASS 0.90 threshold (inclusive)"
            assert result["blocked"] is False, "Content should NOT be blocked at exactly 0.90 score"
            assert result["brand_compliance_score"] == 0.90, "Compliance score should be exactly 0.90"

    def test_h65_compliance_detection_prohibited_terms(self):
        """
        Test that compliance score decreases with prohibited marketing terms.

        Expected behavior:
        - Content with terms like "guarantee", "click here", "buy now", "limited time"
        - Each term decreases brand compliance score by 0.10
        """
        agent = InstagramAgent()

        prohibited_terms = ["guarantee", "click here", "buy now", "limited time"]

        for term in prohibited_terms:
            score = agent._calculate_brand_compliance_score(
                caption=f"Check out our product {term}!",
                hashtags=["#test"],
                brand_id="test"
            )
            # Each prohibited term reduces score by 0.10, starting from 1.0
            assert score < 1.0, f"Content with '{term}' should have reduced compliance score"
            assert score <= 0.90, f"Single prohibited term '{term}' should drop score below threshold"

    def test_h65_compliance_detection_spammy_hashtags(self):
        """
        Test that spammy hashtags significantly reduce compliance score.

        Expected behavior:
        - Hashtags like #like4like, #followforfollow, #f4f
        - Each reduces score by 0.15
        - Should fail guardrail
        """
        agent = InstagramAgent()

        spammy_hashtags = [
            ["#like4like"],
            ["#followforfollow"],
            ["#f4f"],
            ["#like4like", "#followforfollow"]  # Multiple spammy tags
        ]

        for hashtag_list in spammy_hashtags:
            score = agent._calculate_brand_compliance_score(
                caption="Great product!",
                hashtags=hashtag_list,
                brand_id="test"
            )
            # Each spammy hashtag reduces score by 0.15
            assert score < 0.90, f"Spammy hashtags {hashtag_list} should fail 0.90 threshold, got {score}"

    def test_h65_compliance_detection_caption_length(self):
        """
        Test that caption length affects compliance score.

        Expected behavior:
        - Too short (<50 chars) or too long (>300 chars) reduces score by 0.05
        """
        agent = InstagramAgent()

        # Test too short
        short_caption = "Hi"
        short_score = agent._calculate_brand_compliance_score(
            caption=short_caption,
            hashtags=["#test"],
            brand_id="test"
        )
        assert short_score < 1.0, "Caption too short should reduce compliance score"

        # Test too long
        long_caption = "x" * 350
        long_score = agent._calculate_brand_compliance_score(
            caption=long_caption,
            hashtags=["#test"],
            brand_id="test"
        )
        assert long_score < 1.0, "Caption too long should reduce compliance score"

        # Test optimal length with optimal hashtag count
        optimal_caption = "x" * 100  # 100 chars, within 50-300 range
        optimal_score = agent._calculate_brand_compliance_score(
            caption=optimal_caption,
            hashtags=["#one", "#two", "#three"],  # 3 hashtags (within optimal 3-11 range)
            brand_id="test"
        )
        # Should not be penalized for length or hashtag count
        assert optimal_score == 1.0, "Optimal length caption with optimal hashtags should have perfect score"

    def test_h65_compliance_detection_hashtag_count(self):
        """
        Test that hashtag count affects compliance score.

        Expected behavior:
        - Too few (<3) or too many (>30) hashtags reduces score by 0.05
        """
        agent = InstagramAgent()

        # Test too few hashtags
        few_tags = ["#one"]
        few_score = agent._calculate_brand_compliance_score(
            caption="Good caption",
            hashtags=few_tags,
            brand_id="test"
        )
        assert few_score < 1.0, "Too few hashtags should reduce compliance score"

        # Test too many hashtags
        many_tags = [f"#tag{i}" for i in range(35)]
        many_score = agent._calculate_brand_compliance_score(
            caption="Good caption",
            hashtags=many_tags,
            brand_id="test"
        )
        assert many_score < 1.0, "Too many hashtags should reduce compliance score"

        # Test optimal count (within 3-11 range and caption length 50-300)
        optimal_tags = ["#one", "#two", "#three", "#four", "#five"]
        optimal_caption = "This is a good caption that meets the length requirements for Instagram posts."  # 80 chars
        optimal_score = agent._calculate_brand_compliance_score(
            caption=optimal_caption,
            hashtags=optimal_tags,
            brand_id="test"
        )
        assert optimal_score == 1.0, "Optimal hashtag count with optimal caption length should have perfect score"

    def test_h65_compliance_detection_emoji_overuse(self):
        """
        Test that excessive emoji usage reduces compliance score.

        Expected behavior:
        - More than 5 emojis reduces score by 0.05
        """
        agent = InstagramAgent()

        # Test excessive emojis (>5)
        emoji_caption = "Great! 😀😃😄😁😆😅😂🤣"  # 8 emojis
        emoji_score = agent._calculate_brand_compliance_score(
            caption=emoji_caption,
            hashtags=["#test"],
            brand_id="test"
        )
        assert emoji_score < 1.0, "Excessive emojis should reduce compliance score"

    def test_h65_adsm_integration_logs_metrics(self):
        """
        Test that H65 agent properly integrates with ADSM framework.

        Expected behavior:
        - Agent calls run_experiment with "H65"
        - Experiment result contains brand_compliance_score metric
        - ADSM framework logs the experiment
        """
        agent = InstagramAgent()

        with patch('agents.social.instagram_agent.run_experiment') as mock_run_exp:
            # Set up mock to return a passing result
            mock_run_exp.return_value = ExperimentResult(
                hypothesis_id="H65",
                metrics={"brand_compliance_score": 0.95},
                passed_guardrail=True,
                notes="Test"
            )

            result = agent.generate_caption(
                image_description="Test",
                brand_id="test"
            )

            # Verify run_experiment was called with correct hypothesis ID
            mock_run_exp.assert_called_once()
            call_args = mock_run_exp.call_args
            assert call_args[0][0] == "H65", "Should call run_experiment with H65 hypothesis ID"

    def test_h65_target_hashtags_parameter(self):
        """
        Test that target_hashtags parameter controls hashtag generation.

        Expected behavior:
        - Agent accepts optional target_hashtags parameter
        - Generated hashtags count matches (or is close to) target
        """
        agent = InstagramAgent()

        result = agent.generate_caption(
            image_description="Product photo",
            brand_id="testbrand",
            target_hashtags=3
        )

        assert result is not None, "Should handle target_hashtags parameter"
        if result["passed_guardrail"]:
            assert len(result["hashtags"]) <= 3, "Should respect target_hashtags limit"

    def test_h65_campaign_context_parameter(self):
        """
        Test that campaign_context parameter is properly handled.

        Expected behavior:
        - Agent accepts optional campaign_context parameter
        - Parameter is used in content generation
        """
        agent = InstagramAgent()

        result = agent.generate_caption(
            image_description="Product",
            brand_id="test",
            campaign_context="Black Friday Sale 2025"
        )

        assert result is not None, "Should handle campaign_context parameter"
        assert "caption" in result, "Should return caption with campaign_context"

    def test_h65_returns_expected_structure(self):
        """
        Test that agent returns properly structured response.

        Expected behavior:
        - Response is a dictionary
        - Contains keys: caption, hashtags, passed_guardrail, brand_compliance_score, blocked
        """
        agent = InstagramAgent()

        result = agent.generate_caption(
            image_description="Test",
            brand_id="test"
        )

        # Verify structure
        assert isinstance(result, dict), "Result should be a dictionary"
        assert "caption" in result, "Result should contain 'caption' key"
        assert "hashtags" in result, "Result should contain 'hashtags' key"
        assert "passed_guardrail" in result, "Result should contain 'passed_guardrail' key"
        assert "brand_compliance_score" in result, "Result should contain 'brand_compliance_score' key"
        assert "blocked" in result, "Result should contain 'blocked' key"

        # Verify types
        assert isinstance(result["caption"], str), "Caption should be a string"
        assert isinstance(result["hashtags"], list), "Hashtags should be a list"
        assert isinstance(result["passed_guardrail"], bool), "passed_guardrail should be boolean"
        assert isinstance(result["brand_compliance_score"], float), "brand_compliance_score should be float"
        assert isinstance(result["blocked"], bool), "blocked should be boolean"

    def test_h65_compound_violations_fail_guardrail(self):
        """
        Test that multiple compliance violations compound to fail guardrail.

        Expected behavior:
        - Multiple violations (prohibited terms + spammy hashtags + length)
        - Combined effect should definitely fail 0.90 threshold
        """
        agent = InstagramAgent()

        # Create content with multiple violations
        with patch.object(agent, '_generate_stub_content') as mock_gen:
            mock_gen.return_value = (
                # Caption: too short + prohibited terms
                "Buy now! Guarantee!",
                # Hashtags: too few + spammy
                ["#like4like", "#f4f"]
            )

            result = agent.generate_caption(
                image_description="Test",
                brand_id="test"
            )

            # Multiple violations should definitely fail
            assert result["passed_guardrail"] is False, "Multiple violations should fail guardrail"
            assert result["brand_compliance_score"] < 0.90, "Compound violations should drop score well below threshold"
            assert result["blocked"] is True, "Should block content with multiple violations"
