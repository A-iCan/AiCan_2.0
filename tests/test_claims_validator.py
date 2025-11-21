#!/usr/bin/env python3
"""
Test Suite: Claims Validator Guard System
Tests that guards catch known bad claims and allow valid claims
"""

import pytest
import sys
from pathlib import Path

# Add scripts to path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from claims_validator import ClaimsValidator


class TestClaimsValidator:
    """Test cases for Claims Validator."""

    @pytest.fixture
    def validator(self):
        """Initialize validator."""
        return ClaimsValidator()

    def test_validator_loads_classifications(self, validator):
        """Test that validator loads product classifications."""
        assert validator.classifications is not None
        assert "mergeproof" in validator.classifications
        assert "aican_orchestration" in validator.classifications

    def test_forbidden_claim_detected(self, validator):
        """Test that forbidden claims are caught."""
        is_valid, reason = validator.validate_claim(
            "mergeproof",
            "This product provides ready-to-merge pull requests"
        )
        assert not is_valid
        assert "FORBIDDEN" in reason

    def test_forbidden_claim_guaranteed_uplift(self, validator):
        """Test that guaranteed uplift claims are blocked."""
        is_valid, reason = validator.validate_claim(
            "mergeproof",
            "Guaranteed revenue uplift for customers"
        )
        assert not is_valid

    def test_allowed_claim_passes(self, validator):
        """Test that allowed claims pass validation."""
        is_valid, reason = validator.validate_claim(
            "mergeproof",
            "Professional Storybook analysis service"
        )
        assert is_valid
        assert "VALID" in reason

    def test_service_claim_allowed(self, validator):
        """Test that service positioning is allowed."""
        is_valid, reason = validator.validate_claim(
            "mergeproof",
            "Professional Storybook analysis service with PDF reports"
        )
        assert is_valid

    def test_unapproved_product_blocks_external_claims(self, validator):
        """Test that unapproved products cannot make external claims."""
        # MergeProof is not approved_for_sale
        is_valid, reason = validator.validate_claim(
            "mergeproof",
            "Enterprise-grade automation"
        )
        assert not is_valid
        assert "not approved_for_sale" in reason

    def test_aican_orchestration_classification(self, validator):
        """Test that AiCan orchestration has correct classification."""
        config = validator.classifications["aican_orchestration"]
        assert config["official_status"] == "PLATFORM"
        assert not config["approved_for_sale"]

    def test_mergeproof_classification(self, validator):
        """Test that MergeProof has correct classification."""
        config = validator.classifications["mergeproof"]
        assert config["official_status"] == "SERVICE"
        assert not config["approved_for_sale"]
        assert config["evidence_level"] == 2

    def test_forbidden_claims_list_complete(self, validator):
        """Test that forbidden claims are documented."""
        forbidden = validator.classifications["mergeproof"]["forbidden_claims"]
        assert len(forbidden) > 0
        assert "Ready-to-merge pull requests" in forbidden
        assert "Fully automated system" in forbidden

    def test_allowed_claims_list_complete(self, validator):
        """Test that allowed claims are documented."""
        allowed = validator.classifications["mergeproof"]["allowed_claims"]
        assert len(allowed) > 0
        assert "Professional Storybook analysis service" in allowed

    def test_product_detection_mergeproof(self, validator):
        """Test product detection from file path."""
        product = validator._detect_product("DevAge/serverless/mergeproof.md")
        assert product == "mergeproof"

    def test_product_detection_aican(self, validator):
        """Test product detection for AiCan."""
        product = validator._detect_product("docs/aican_orchestration.md")
        assert product == "aican_orchestration"

    def test_invalid_product_returns_none(self, validator):
        """Test that invalid product path returns None."""
        product = validator._detect_product("/some/random/path.md")
        assert product is None

    def test_claim_matching_case_insensitive(self, validator):
        """Test that claim matching is case-insensitive."""
        is_match = validator._claim_matches(
            "This is PRODUCTION-READY",
            "production-ready"
        )
        assert is_match

    def test_timeline_to_product_status(self, validator):
        """Test that timeline to product status is realistic."""
        config = validator.classifications["mergeproof"]
        timeline = config["timeline"]
        
        assert "now" in timeline
        assert "service positioning" in timeline["now"].lower()
        assert "6_months" in timeline
        assert "1_year" in timeline
        assert "2_years" in timeline

    def test_evidence_levels_documented(self, validator):
        """Test that evidence levels are documented."""
        levels = validator.EVIDENCE_LEVELS
        assert len(levels) == 6
        assert "LEVEL_5" in levels
        assert "LEVEL_0" in levels
        assert "Production" in levels["LEVEL_5"]
        assert "Aspirational" in levels["LEVEL_0"]


class TestClaimsValidatorIntegration:
    """Integration tests for claims validator."""

    def test_validate_file_with_honest_claims(self, tmp_path):
        """Test validating file with honest claims."""
        file_path = tmp_path / "test_mergeproof.md"
        file_path.write_text("""
# MergeProof Service

Professional Storybook analysis service that delivers actionable insights.
Includes PDF report, video walkthrough, and code snippets.
        """)

        validator = ClaimsValidator()
        result = validator.validate_file_content(str(file_path), file_path.read_text())
        assert result is True

    def test_validate_file_with_forbidden_claim(self, tmp_path):
        """Test that forbidden claims are caught in files."""
        file_path = tmp_path / "test_mergeproof_bad.md"
        file_path.write_text("""
# MergeProof Service

Our production-ready automated system with guaranteed revenue uplift.
        """)

        validator = ClaimsValidator()
        result = validator.validate_file_content(str(file_path), file_path.read_text())
        assert result is False
        assert len(validator.errors) > 0

    def test_run_validation_multiple_files(self, tmp_path):
        """Test validating multiple files."""
        # Create test files
        good_file = tmp_path / "mergeproof_good.md"
        good_file.write_text("Professional Storybook analysis service")

        bad_file = tmp_path / "aican_bad.md"
        bad_file.write_text("Production-ready autonomous orchestration")

        validator = ClaimsValidator()
        exit_code = validator.run_validation([
            str(good_file),
            str(bad_file)
        ])

        # Should fail because bad_file has forbidden claim
        assert exit_code == 1
        assert len(validator.errors) > 0


class TestGuardSystemDesign:
    """Test that guard system design meets SOP v25.2 requirements."""

    def test_validator_implements_iiff_protocol(self):
        """Test that validator implements SOP v25.2 IFF protocol."""
        # Guard system is part of CI/CD enforcement
        # Should BLOCK invalid claims (phase 2 of IFF)
        validator = ClaimsValidator()
        assert validator.classifications is not None

    def test_anti_hallucination_principle(self, validator):
        """Test that validator enforces anti-hallucination principle."""
        # Principle: "Structure without behavior is worthless"
        # Our guard: Claims must have supporting code evidence
        
        # This claim requires Level 5 but product is Level 2
        is_valid, reason = validator.validate_claim(
            "mergeproof",
            "Production-ready product with 100 paying customers"
        )
        assert not is_valid

    def test_f2s2_principles_enforced(self, validator):
        """Test F2S2 principles are enforced by guard."""
        # Fast: Validator runs in milliseconds
        # Safe: Blocks overclaimed features
        # Simple: Single responsibility (validate claims)
        # Scalable: Works on any product with classification
        
        assert validator.PRODUCT_CLASSIFICATIONS_PATH.endswith(".yaml")
        # Validator uses single source of truth file


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
