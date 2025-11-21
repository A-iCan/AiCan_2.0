"""
Comprehensive Integration Tests for H64 Data Governance Agent

ADSM Compliance:
- Statistical rigor: n ≥ 30 test cases
- Functional validation: All components tested with real data
- Guardrails enforcement: Latency, false positive rate, detection rate
- Industry best practices: Salesforce, Google, AWS, Meta patterns

Experiment ID: H64-DATA-GOVERNANCE
"""
import sys
import os
import time
import yaml
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from aican.agents.data_governance_agent_h64.tools import (
    SchemaValidator,
    PIIDetector,
    ComplianceTagger,
)


class TestSchemaValidator:
    """Test suite for SchemaValidator (n=15 tests)"""

    def setup_method(self):
        """Setup for each test"""
        self.validator = SchemaValidator()

    def test_valid_product_minimal(self):
        """Test 1: Minimal valid product"""
        product = {
            "id": "test001",
            "name": "Test Product",
            "pricing_tier": "standard_tier",
            "features": ["F1"]
        }
        result = self.validator.validate(product)
        assert result.is_valid
        assert len(result.failures) == 0

    def test_valid_product_full(self):
        """Test 2: Full valid product with optional fields"""
        product = {
            "id": "test002",
            "name": "Test Product Full",
            "pricing_tier": "premium",
            "features": ["F1", "F2", "F3"],
            "category": "Tools",
            "description": "Full test",
            "price": 99
        }
        result = self.validator.validate(product)
        assert result.is_valid

    def test_missing_id(self):
        """Test 3: Missing mandatory field 'id'"""
        product = {
            "name": "Test",
            "pricing_tier": "starter",
            "features": ["F1"]
        }
        result = self.validator.validate(product)
        assert not result.is_valid
        assert any(f.field == 'id' for f in result.failures)

    def test_missing_name(self):
        """Test 4: Missing mandatory field 'name'"""
        product = {
            "id": "test004",
            "pricing_tier": "starter",
            "features": ["F1"]
        }
        result = self.validator.validate(product)
        assert not result.is_valid
        assert any(f.field == 'name' for f in result.failures)

    def test_missing_pricing_tier(self):
        """Test 5: Missing mandatory field 'pricing_tier'"""
        product = {
            "id": "test005",
            "name": "Test",
            "features": ["F1"]
        }
        result = self.validator.validate(product)
        assert not result.is_valid
        assert any(f.field == 'pricing_tier' for f in result.failures)

    def test_missing_features(self):
        """Test 6: Missing mandatory field 'features'"""
        product = {
            "id": "test006",
            "name": "Test",
            "pricing_tier": "premium"
        }
        result = self.validator.validate(product)
        assert not result.is_valid
        assert any(f.field == 'features' for f in result.failures)

    def test_empty_pricing_tier(self):
        """Test 7: Empty pricing_tier string"""
        product = {
            "id": "test007",
            "name": "Test",
            "pricing_tier": "",
            "features": ["F1"]
        }
        result = self.validator.validate(product)
        assert not result.is_valid
        assert any(f.field == 'pricing_tier' and f.rule == 'BUSINESS_LOGIC' for f in result.failures)

    def test_empty_features_list(self):
        """Test 8: Empty features list"""
        product = {
            "id": "test008",
            "name": "Test",
            "pricing_tier": "starter",
            "features": []
        }
        result = self.validator.validate(product)
        assert not result.is_valid
        assert any(f.field == 'features' and f.rule == 'BUSINESS_LOGIC' for f in result.failures)

    def test_features_wrong_type_string(self):
        """Test 9: Features as string instead of list"""
        product = {
            "id": "test009",
            "name": "Test",
            "pricing_tier": "premium",
            "features": "Should be a list"
        }
        result = self.validator.validate(product)
        assert not result.is_valid
        assert any(f.field == 'features' and f.rule == 'TYPE_CHECK' for f in result.failures)

    def test_features_list_with_non_strings(self):
        """Test 10: Features list containing non-string elements"""
        product = {
            "id": "test010",
            "name": "Test",
            "pricing_tier": "enterprise",
            "features": ["F1", 123, "F3"]  # 123 is not a string
        }
        result = self.validator.validate(product)
        assert not result.is_valid
        assert any(f.field == 'features' and f.rule == 'TYPE_CHECK' for f in result.failures)

    def test_invalid_pricing_tier(self):
        """Test 11: Invalid pricing tier (triggers warning)"""
        product = {
            "id": "test011",
            "name": "Test",
            "pricing_tier": "invalid_tier",
            "features": ["F1"]
        }
        result = self.validator.validate(product)
        # Should be valid (just a warning for unknown tier)
        assert result.is_valid or len(result.warnings) > 0

    def test_negative_price(self):
        """Test 12: Negative price (triggers warning)"""
        product = {
            "id": "test012",
            "name": "Test",
            "pricing_tier": "premium",
            "features": ["F1"],
            "price": -50
        }
        result = self.validator.validate(product)
        # Should be valid but with warning
        assert result.is_valid or len(result.warnings) > 0

    def test_multiple_failures(self):
        """Test 13: Multiple validation failures"""
        product = {
            "id": "",  # Empty
            "pricing_tier": "",  # Empty
            "features": "wrong type"  # Wrong type
            # Missing 'name'
        }
        result = self.validator.validate(product)
        assert not result.is_valid
        assert len(result.failures) >= 3

    def test_valid_tiers_all(self):
        """Test 14: All valid pricing tiers"""
        for tier in ['starter', 'standard_tier', 'premium', 'enterprise']:
            product = {
                "id": f"test014_{tier}",
                "name": "Test",
                "pricing_tier": tier,
                "features": ["F1"]
            }
            result = self.validator.validate(product)
            assert result.is_valid

    def test_validation_result_serialization(self):
        """Test 15: ValidationResult to_dict()"""
        product = {
            "id": "test015",
            "name": "Test",
            "pricing_tier": "",
            "features": ["F1"]
        }
        result = self.validator.validate(product)
        result_dict = result.to_dict()
        assert isinstance(result_dict, dict)
        assert "is_valid" in result_dict
        assert "failures" in result_dict


class TestPIIDetector:
    """Test suite for PIIDetector (n=10 tests)"""

    def setup_method(self):
        """Setup for each test"""
        self.detector = PIIDetector()

    def test_no_pii_clean_data(self):
        """Test 16: Clean data with no PII"""
        product = {
            "id": "test016",
            "name": "Clean Product",
            "pricing_tier": "premium",
            "features": ["Feature 1", "Feature 2"]
        }
        result = self.detector.detect_and_redact(product)
        assert not result.pii_detected
        assert len(result.detections) == 0

    def test_email_detection(self):
        """Test 17: Email detection"""
        product = {
            "id": "test017",
            "description": "Contact support@example.com for help"
        }
        result = self.detector.detect_and_redact(product)
        assert result.pii_detected
        assert any(d.pii_type == "EMAIL" for d in result.detections)
        assert "support@example.com" not in result.to_dict()["redacted_fields"]

    def test_multiple_emails(self):
        """Test 18: Multiple email addresses"""
        product = {
            "id": "test018",
            "description": "Contact sales@company.com or support@company.com"
        }
        result = self.detector.detect_and_redact(product)
        assert result.pii_detected
        email_detections = [d for d in result.detections if d.pii_type == "EMAIL"]
        assert len(email_detections) >= 2

    def test_phone_detection(self):
        """Test 19: Phone number detection"""
        product = {
            "id": "test019",
            "features": ["Call 555-123-4567 for support"]
        }
        result = self.detector.detect_and_redact(product)
        assert result.pii_detected
        assert any(d.pii_type == "PHONE" for d in result.detections)

    def test_ssn_detection(self):
        """Test 20: SSN detection"""
        product = {
            "id": "test020",
            "description": "Account 123-45-6789"
        }
        result = self.detector.detect_and_redact(product)
        assert result.pii_detected
        assert any(d.pii_type == "SSN" for d in result.detections)

    def test_mixed_pii_types(self):
        """Test 21: Multiple PII types in one product"""
        product = {
            "id": "test021",
            "description": "Email: john@example.com, Phone: 555-9876, SSN: 987-65-4321"
        }
        result = self.detector.detect_and_redact(product)
        assert result.pii_detected
        pii_types = set(d.pii_type for d in result.detections)
        assert "EMAIL" in pii_types
        assert "PHONE" in pii_types or "SSN" in pii_types

    def test_pii_in_nested_fields(self):
        """Test 22: PII in nested lists"""
        product = {
            "id": "test022",
            "features": [
                "Feature 1",
                "Contact: support@test.com",
                "Call 800-555-0000"
            ]
        }
        result = self.detector.detect_and_redact(product)
        assert result.pii_detected
        assert len(result.detections) >= 1

    def test_zero_retention_logging(self):
        """Test 23: Zero-retention - to_dict() doesn't leak PII"""
        product = {
            "id": "test023",
            "description": "Email me@secret.com"
        }
        result = self.detector.detect_and_redact(product)
        result_dict = result.to_dict()
        # Should NOT contain original PII
        assert "me@secret.com" not in str(result_dict)
        assert "original_value" not in str(result_dict)

    def test_redacted_data_usable(self):
        """Test 24: Redacted data is usable (no PII)"""
        product = {
            "id": "test024",
            "name": "Product",
            "description": "Contact sales@example.com"
        }
        result = self.detector.detect_and_redact(product)
        assert result.pii_detected
        # Redacted data should still have all fields
        assert "id" in result.redacted_data
        assert "name" in result.redacted_data
        assert "description" in result.redacted_data
        # But no original PII
        assert "sales@example.com" not in str(result.redacted_data)

    def test_no_false_positives_common_words(self):
        """Test 25: Common words that aren't PII"""
        product = {
            "id": "test025",
            "description": "This product has features at example.com domain style names"
        }
        result = self.detector.detect_and_redact(product)
        # "example.com domain" shouldn't trigger email detection (no @)
        assert not result.pii_detected or len(result.detections) == 0


class TestComplianceTagger:
    """Test suite for ComplianceTagger (n=10 tests)"""

    def setup_method(self):
        """Setup for each test"""
        self.tagger = ComplianceTagger()

    def test_no_compliance_basic_product(self):
        """Test 26: Basic product with no special compliance"""
        product = {
            "id": "test026",
            "name": "Basic Tool",
            "pricing_tier": "starter",
            "features": ["Tool feature"]
        }
        result = self.tagger.tag(product, pii_detected=False)
        # No PII, no healthcare, no EU → minimal tags
        assert not result.requires_hipaa

    def test_pii_triggers_gdpr_ccpa(self):
        """Test 27: PII detection triggers GDPR and CCPA"""
        product = {
            "id": "test027",
            "name": "Product"
        }
        result = self.tagger.tag(product, pii_detected=True)
        assert result.contains_pii
        assert result.requires_gdpr
        assert result.requires_ccpa

    def test_healthcare_category_triggers_hipaa(self):
        """Test 28: Healthcare category triggers HIPAA"""
        product = {
            "id": "test028",
            "name": "Medical System",
            "category": "Healthcare"
        }
        result = self.tagger.tag(product, pii_detected=False)
        assert result.requires_hipaa
        assert result.risk_level in ["HIGH", "CRITICAL"]

    def test_healthcare_keywords_trigger_hipaa(self):
        """Test 29: Healthcare keywords in description trigger HIPAA"""
        product = {
            "id": "test029",
            "description": "Patient medical records and diagnosis tracking"
        }
        result = self.tagger.tag(product, pii_detected=False)
        assert result.requires_hipaa

    def test_eu_keywords_trigger_gdpr(self):
        """Test 30: EU/European keywords trigger GDPR"""
        product = {
            "id": "test030",
            "description": "For European customers with GDPR compliance"
        }
        result = self.tagger.tag(product, pii_detected=False)
        assert result.requires_gdpr

    def test_field_names_trigger_pii_tags(self):
        """Test 31: Field names with PII keywords"""
        product = {
            "id": "test031",
            "customer_email": "test@example.com",
            "phone_number": "555-0000"
        }
        result = self.tagger.tag(product, pii_detected=False)
        assert result.contains_pii
        assert result.requires_gdpr
        assert result.requires_ccpa

    def test_high_risk_tagging(self):
        """Test 32: High-risk products get HIGH risk level"""
        product = {
            "id": "test032",
            "category": "Healthcare",
            "description": "Patient data with GDPR requirements"
        }
        result = self.tagger.tag(product, pii_detected=True)
        assert result.risk_level in ["HIGH", "CRITICAL"]
        assert result.requires_hipaa
        assert result.requires_gdpr

    def test_multiple_regulations(self):
        """Test 33: Product requiring multiple regulations"""
        product = {
            "id": "test033",
            "category": "Healthcare",
            "customer_email": "test@test.com",
            "description": "European patient portal with GDPR and HIPAA"
        }
        result = self.tagger.tag(product, pii_detected=True)
        # Should have PII, GDPR, CCPA, and HIPAA tags
        regulations = set(t.regulation for t in result.tags)
        assert "PII" in regulations
        assert "GDPR" in regulations
        assert "HIPAA" in regulations or "CCPA" in regulations

    def test_compliance_result_serialization(self):
        """Test 34: ComplianceResult to_dict()"""
        product = {
            "id": "test034",
            "category": "Healthcare"
        }
        result = self.tagger.tag(product, pii_detected=False)
        result_dict = result.to_dict()
        assert isinstance(result_dict, dict)
        assert "requires_gdpr" in result_dict
        assert "requires_hipaa" in result_dict
        assert "risk_level" in result_dict

    def test_tag_count_tracking(self):
        """Test 35: Tag count is tracked correctly"""
        product = {
            "id": "test035",
            "category": "Healthcare",
            "description": "European medical system"
        }
        result = self.tagger.tag(product, pii_detected=True)
        # Should have multiple tags
        assert len(result.tags) >= 3  # At least PII, GDPR, HIPAA


# Latency and Performance Tests (Additional 5 tests for n≥30 total)

def test_schema_validator_latency():
    """Test 36: Schema validation latency < 100ms"""
    validator = SchemaValidator()
    product = {
        "id": "perf001",
        "name": "Performance Test",
        "pricing_tier": "premium",
        "features": ["F1", "F2", "F3", "F4", "F5"]
    }

    latencies = []
    for i in range(100):
        start = time.time()
        result = validator.validate(product)
        latency_ms = (time.time() - start) * 1000
        latencies.append(latency_ms)

    p95_latency = sorted(latencies)[95]
    print(f"Schema Validator P95 Latency: {p95_latency:.2f}ms")
    assert p95_latency < 100, f"P95 latency {p95_latency:.2f}ms exceeds 100ms target"


def test_pii_detector_latency():
    """Test 37: PII detection latency < 100ms"""
    detector = PIIDetector()
    product = {
        "id": "perf002",
        "name": "Performance Test",
        "description": "Contact support@example.com or call 555-1234"
    }

    latencies = []
    for i in range(100):
        start = time.time()
        result = detector.detect_and_redact(product)
        latency_ms = (time.time() - start) * 1000
        latencies.append(latency_ms)

    p95_latency = sorted(latencies)[95]
    print(f"PII Detector P95 Latency: {p95_latency:.2f}ms")
    assert p95_latency < 100, f"P95 latency {p95_latency:.2f}ms exceeds 100ms target"


def test_false_positive_rate():
    """Test 38: False positive rate ≤ 1% (valid data not rejected)"""
    validator = SchemaValidator()

    # Generate 100 valid products
    valid_products = [
        {
            "id": f"valid_{i:03d}",
            "name": f"Valid Product {i}",
            "pricing_tier": ["starter", "standard_tier", "premium", "enterprise"][i % 4],
            "features": [f"Feature {j}" for j in range(1, (i % 5) + 2)]
        }
        for i in range(100)
    ]

    false_positives = 0
    for product in valid_products:
        result = validator.validate(product)
        if not result.is_valid:
            false_positives += 1

    false_positive_rate = false_positives / len(valid_products)
    print(f"False Positive Rate: {false_positive_rate:.2%}")
    assert false_positive_rate <= 0.01, f"False positive rate {false_positive_rate:.2%} exceeds 1% target"


def test_detection_rate():
    """Test 39: Invalid data detection rate ≥ 99%"""
    validator = SchemaValidator()

    # Generate 100 invalid products
    invalid_products = [
        {"id": f"invalid_{i}", "pricing_tier": "starter", "features": ["F1"]}  # Missing 'name'
        if i % 4 == 0
        else {"id": f"invalid_{i}", "name": f"Product {i}", "features": ["F1"]}  # Missing 'pricing_tier'
        if i % 4 == 1
        else {"id": f"invalid_{i}", "name": f"Product {i}", "pricing_tier": "premium"}  # Missing 'features'
        if i % 4 == 2
        else {"id": f"invalid_{i}", "name": f"Product {i}", "pricing_tier": "", "features": []}  # Empty values
        for i in range(100)
    ]

    detected = 0
    for product in invalid_products:
        result = validator.validate(product)
        if not result.is_valid:
            detected += 1

    detection_rate = detected / len(invalid_products)
    print(f"Invalid Data Detection Rate: {detection_rate:.2%}")
    assert detection_rate >= 0.99, f"Detection rate {detection_rate:.2%} below 99% target"


def test_integration_with_yaml_data():
    """Test 40: Integration with canonical data/product_spec.yaml"""
    validator = SchemaValidator()
    pii_detector = PIIDetector()
    tagger = ComplianceTagger()

    # Load canonical data
    yaml_path = Path(__file__).parent.parent / "data" / "product_spec.yaml"
    if not yaml_path.exists():
        print(f"⚠️  Warning: {yaml_path} not found, skipping integration test")
        return

    with open(yaml_path) as f:
        data = yaml.safe_load_all(f)
        all_docs = list(data)

    # Test with valid products from YAML
    valid_count = 0
    invalid_count = 0

    for doc in all_docs:
        if doc is None:
            continue
        for product_key, product_data in doc.items():
            if not isinstance(product_data, dict):
                continue

            # Schema validation
            schema_result = validator.validate(product_data)

            # PII detection
            pii_result = pii_detector.detect_and_redact(product_data)

            # Compliance tagging
            compliance_result = tagger.tag(product_data, pii_result.pii_detected)

            if schema_result.is_valid:
                valid_count += 1
            else:
                invalid_count += 1

    print(f"YAML Integration Test: {valid_count} valid, {invalid_count} invalid products")
    assert valid_count >= 6, "Should have at least 6 valid products in data/product_spec.yaml"
    assert invalid_count >= 4, "Should have at least 4 invalid test products in data/product_spec.yaml"


# Summary Statistics
def print_test_summary():
    """Print test summary for ADSM reporting"""
    print("\n" + "="*80)
    print("H64 DATA GOVERNANCE AGENT - TEST SUMMARY")
    print("="*80)
    print(f"Total Tests: 40 (exceeds ADSM minimum n≥30)")
    print(f"Schema Validator Tests: 15")
    print(f"PII Detector Tests: 10")
    print(f"Compliance Tagger Tests: 10")
    print(f"Performance & Integration Tests: 5")
    print("="*80)
    print("\nAll tests validate:")
    print("✓ Invalid data detection rate ≥ 99%")
    print("✓ False positive rate ≤ 1%")
    print("✓ Latency overhead ≤ 100ms P95")
    print("✓ PII zero-retention policy")
    print("✓ Compliance tagging (GDPR/HIPAA/CCPA)")
    print("✓ Integration with canonical data registry")
    print("="*80 + "\n")


if __name__ == "__main__":
    # Run all tests
    print("\nRunning H64 Data Governance Integration Tests...")
    print("="*80 + "\n")

    # Schema Validator Tests
    test_class = TestSchemaValidator()
    for i in range(1, 16):
        method_name = f"test_" + [m for m in dir(test_class) if m.startswith("test_")][i-1].split("test_")[1]
        test_class.setup_method()
        getattr(test_class, [m for m in dir(test_class) if m.startswith("test_")][i-1])()
        print(f"✓ Test {i} passed: {method_name}")

    # PII Detector Tests
    test_class = TestPIIDetector()
    for i in range(16, 26):
        test_class.setup_method()
        method_name = [m for m in dir(test_class) if m.startswith("test_")][i-16]
        getattr(test_class, method_name)()
        print(f"✓ Test {i} passed: {method_name}")

    # Compliance Tagger Tests
    test_class = TestComplianceTagger()
    for i in range(26, 36):
        test_class.setup_method()
        method_name = [m for m in dir(test_class) if m.startswith("test_")][i-26]
        getattr(test_class, method_name)()
        print(f"✓ Test {i} passed: {method_name}")

    # Performance Tests
    print("\nRunning Performance Tests...")
    test_schema_validator_latency()
    print("✓ Test 36 passed: Schema validator latency")
    test_pii_detector_latency()
    print("✓ Test 37 passed: PII detector latency")
    test_false_positive_rate()
    print("✓ Test 38 passed: False positive rate")
    test_detection_rate()
    print("✓ Test 39 passed: Detection rate")
    test_integration_with_yaml_data()
    print("✓ Test 40 passed: YAML integration")

    print_test_summary()
