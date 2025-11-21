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
            "This product provides ready-to-merge PRs"
        )
        assert not is_valid
        assert "FORBIDDEN" in reason

    def test_forbidden_claim_production_ready(self, validator):
        """Test that production-ready claims are blocked."""
        is_valid, reason = validator.validate_claim(
            "mergeproof",
            "production-ready system"
        )
        assert not is_valid

    def test_allowed_claim_passes(self, validator):
        """Test that allowed claims pass validation."""
        is_valid, reason = validator.validate_claim(
            "mergeproof",
            "internal alpha service"
        )
        assert is_valid

    def test_pilot_service_allowed(self, validator):
        """Test that pilot service positioning is allowed."""
        is_valid, reason = validator.validate_claim(
            "mergeproof",
            "pilot service"
        )
        assert is_valid

    def test_mergeproof_configuration(self, validator):
        """Test that MergeProof has correct configuration."""
        config = validator.classifications["mergeproof"]
        assert config["status"] == "PILOT_SERVICE"
        assert not config["approved_for_sale"]
        assert len(config["forbidden_claims"]) > 0

    def test_aican_configuration(self, validator):
        """Test that AiCan orchestration has correct configuration."""
        config = validator.classifications["aican_orchestration"]
        assert config["status"] == "BETA"
        assert config["approved_for_sale"] is True
        assert len(config["allowed_claims"]) > 0

    def test_forbidden_claims_list_exists(self, validator):
        """Test that forbidden claims are documented."""
        forbidden = validator.classifications["mergeproof"]["forbidden_claims"]
        assert len(forbidden) > 0
        assert "ready-to-merge PRs" in forbidden or "ready-to-merge" in str(forbidden).lower()

    def test_allowed_claims_list_exists(self, validator):
        """Test that allowed claims are documented."""
        allowed = validator.classifications["mergeproof"]["allowed_claims"]
        assert len(allowed) > 0

    def test_product_detection_mergeproof(self, validator):
        """Test product detection from file path."""
        product = validator._detect_product("DevAge/serverless/mergeproof.md")
        assert product == "mergeproof"

    def test_product_detection_aican(self, validator):
        """Test product detection for AiCan."""
        product = validator._detect_product("docs/aican_orchestration_guide.md")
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

    def test_evidence_levels_documented(self, validator):
        """Test that evidence levels are documented."""
        config = validator.classifications["mergeproof"]
        evidence = config.get("evidence_level", {})
        
        assert isinstance(evidence, dict)
        assert "infrastructure" in evidence
        assert "execution" in evidence
        assert "production_readiness" in evidence


class TestClaimsValidatorIntegration:
    """Integration tests for claims validator."""

    def test_validate_file_with_allowed_claim(self, tmp_path):
        """Test validating file with allowed claims."""
        file_path = tmp_path / "test_mergeproof.md"
        file_path.write_text("""
# MergeProof Service

This is an internal alpha for test-hardening.
        """)

        validator = ClaimsValidator()
        result = validator.validate_file_content(str(file_path), file_path.read_text())
        assert result is True

    def test_validate_file_with_forbidden_claim(self, tmp_path):
        """Test that forbidden claims are caught in files."""
        file_path = tmp_path / "test_mergeproof_bad.md"
        file_path.write_text("""
# MergeProof Service

Our production-ready system.
        """)

        validator = ClaimsValidator()
        result = validator.validate_file_content(str(file_path), file_path.read_text())
        assert result is False
        assert len(validator.errors) > 0

    def test_run_validation_multiple_files(self, tmp_path):
        """Test validating multiple files."""
        # Create test files
        good_file = tmp_path / "mergeproof_good.md"
        good_file.write_text("internal alpha")

        validator = ClaimsValidator()
        exit_code = validator.run_validation([str(good_file)])

        # Should succeed
        assert exit_code == 0


class TestGuardSystemCompliance:
    """Test that guard system meets SOP v25.2 requirements."""

    def test_validator_exists(self, tmp_path):
        """Test that claims validator executable exists."""
        validator_path = Path("scripts/claims_validator.py")
        assert validator_path.exists()

    def test_yaml_classification_exists(self):
        """Test that PRODUCT_CLASSIFICATIONS.yaml exists."""
        yaml_path = Path(".claude/PRODUCT_CLASSIFICATIONS.yaml")
        assert yaml_path.exists()

    def test_validator_is_executable(self):
        """Test that validator can be imported."""
        from claims_validator import ClaimsValidator
        assert ClaimsValidator is not None

    def test_anti_hallucination_gate_blocks_false_claims(self):
        """Test that guard blocks false product claims."""
        validator = ClaimsValidator()
        
        # Unapproved product making production claim
        is_valid, _ = validator.validate_claim(
            "mergeproof",
            "production-ready system"
        )
        assert not is_valid, "Guard should block false production claims"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
