"""
SchemaValidator Tool (H64): Enforces canonical data schema for product agents.

Implements Salesforce Einstein Trust Layer schema validation pattern:
- Mandatory field checks (existence)
- Type validation (features = list, pricing_tier = str)
- Business rule enforcement (non-empty values, valid formats)

Author: CC (Claude Code)
Created: 2025-11-16
Experiment: H64-DATA-GOVERNANCE
"""
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ValidationFailure:
    """Individual validation failure detail"""
    field: str
    rule: str
    expected: str
    actual: str
    severity: str  # "ERROR" or "WARNING"


@dataclass
class ValidationResult:
    """Schema validation result"""
    is_valid: bool
    product_id: str
    failures: List[ValidationFailure] = field(default_factory=list)
    warnings: List[ValidationFailure] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def add_failure(self, field: str, rule: str, expected: str, actual: str, severity: str = "ERROR"):
        """Add a validation failure"""
        failure = ValidationFailure(field, rule, expected, actual, severity)
        if severity == "ERROR":
            self.failures.append(failure)
            self.is_valid = False
        else:
            self.warnings.append(failure)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging"""
        return {
            "is_valid": self.is_valid,
            "product_id": self.product_id,
            "failures": [
                {
                    "field": f.field,
                    "rule": f.rule,
                    "expected": f.expected,
                    "actual": f.actual,
                    "severity": f.severity
                }
                for f in self.failures
            ],
            "warnings": [
                {
                    "field": w.field,
                    "rule": w.rule,
                    "expected": w.expected,
                    "actual": w.actual,
                    "severity": w.severity
                }
                for w in self.warnings
            ],
            "timestamp": self.timestamp,
            "failure_count": len(self.failures),
            "warning_count": len(self.warnings)
        }


class SchemaValidator:
    """
    Validates product data against canonical schema.

    Implements three validation layers:
    1. Existence Check: Mandatory fields must be present
    2. Type Check: Fields must have correct data types
    3. Business Logic Check: Values must meet business rules
    """

    # Schema definition (canonical for all product agents)
    MANDATORY_FIELDS = ['id', 'name', 'pricing_tier', 'features']
    OPTIONAL_FIELDS = ['category', 'description', 'price']

    VALID_PRICING_TIERS = [
        'starter',
        'standard_tier',
        'premium',
        'enterprise'
    ]

    def __init__(self):
        """Initialize schema validator"""
        print("[SchemaValidator] Initialized with canonical product schema")

    def validate(self, product_data: Dict[str, Any]) -> ValidationResult:
        """
        Validate product data against schema.

        Args:
            product_data: Product dictionary to validate

        Returns:
            ValidationResult with is_valid flag and failure details
        """
        product_id = product_data.get('id', 'UNKNOWN')
        result = ValidationResult(is_valid=True, product_id=product_id)

        # Layer 1: Existence Check
        self._validate_existence(product_data, result)

        # Layer 2: Type Check
        self._validate_types(product_data, result)

        # Layer 3: Business Logic Check
        self._validate_business_rules(product_data, result)

        return result

    def _validate_existence(self, product_data: Dict[str, Any], result: ValidationResult):
        """Check that all mandatory fields exist"""
        for field in self.MANDATORY_FIELDS:
            if field not in product_data:
                result.add_failure(
                    field=field,
                    rule="EXISTENCE_CHECK",
                    expected=f"Field '{field}' must exist",
                    actual=f"Field '{field}' is missing",
                    severity="ERROR"
                )

    def _validate_types(self, product_data: Dict[str, Any], result: ValidationResult):
        """Check that fields have correct data types"""

        # 'id' must be string
        if 'id' in product_data:
            if not isinstance(product_data['id'], str):
                result.add_failure(
                    field='id',
                    rule="TYPE_CHECK",
                    expected="str",
                    actual=str(type(product_data['id']).__name__),
                    severity="ERROR"
                )

        # 'name' must be string
        if 'name' in product_data:
            if not isinstance(product_data['name'], str):
                result.add_failure(
                    field='name',
                    rule="TYPE_CHECK",
                    expected="str",
                    actual=str(type(product_data['name']).__name__),
                    severity="ERROR"
                )

        # 'pricing_tier' must be string
        if 'pricing_tier' in product_data:
            if not isinstance(product_data['pricing_tier'], str):
                result.add_failure(
                    field='pricing_tier',
                    rule="TYPE_CHECK",
                    expected="str",
                    actual=str(type(product_data['pricing_tier']).__name__),
                    severity="ERROR"
                )

        # 'features' must be list of strings
        if 'features' in product_data:
            features = product_data['features']
            if not isinstance(features, list):
                result.add_failure(
                    field='features',
                    rule="TYPE_CHECK",
                    expected="list",
                    actual=str(type(features).__name__),
                    severity="ERROR"
                )
            elif not all(isinstance(f, str) for f in features):
                result.add_failure(
                    field='features',
                    rule="TYPE_CHECK",
                    expected="list[str]",
                    actual="list with non-string elements",
                    severity="ERROR"
                )

        # Optional: 'price' must be int or float if present
        if 'price' in product_data:
            if not isinstance(product_data['price'], (int, float)):
                result.add_failure(
                    field='price',
                    rule="TYPE_CHECK",
                    expected="int or float",
                    actual=str(type(product_data['price']).__name__),
                    severity="WARNING"  # Optional field, so WARNING not ERROR
                )

    def _validate_business_rules(self, product_data: Dict[str, Any], result: ValidationResult):
        """Check business logic constraints"""

        # Rule 1: pricing_tier cannot be empty string
        if 'pricing_tier' in product_data:
            pricing_tier = product_data['pricing_tier']
            if isinstance(pricing_tier, str) and not pricing_tier.strip():
                result.add_failure(
                    field='pricing_tier',
                    rule="BUSINESS_LOGIC",
                    expected="Non-empty string",
                    actual="Empty string",
                    severity="ERROR"
                )
            # Rule 1b: pricing_tier must be from valid list
            elif isinstance(pricing_tier, str) and pricing_tier not in self.VALID_PRICING_TIERS:
                result.add_failure(
                    field='pricing_tier',
                    rule="BUSINESS_LOGIC",
                    expected=f"One of {self.VALID_PRICING_TIERS}",
                    actual=pricing_tier,
                    severity="WARNING"  # Warning, not error (allow new tiers)
                )

        # Rule 2: features list cannot be empty
        if 'features' in product_data:
            features = product_data['features']
            if isinstance(features, list) and len(features) == 0:
                result.add_failure(
                    field='features',
                    rule="BUSINESS_LOGIC",
                    expected="At least 1 feature",
                    actual="Empty list",
                    severity="ERROR"
                )

        # Rule 3: name cannot be empty string
        if 'name' in product_data:
            name = product_data['name']
            if isinstance(name, str) and not name.strip():
                result.add_failure(
                    field='name',
                    rule="BUSINESS_LOGIC",
                    expected="Non-empty string",
                    actual="Empty string",
                    severity="ERROR"
                )

        # Rule 4: id cannot be empty string
        if 'id' in product_data:
            product_id = product_data['id']
            if isinstance(product_id, str) and not product_id.strip():
                result.add_failure(
                    field='id',
                    rule="BUSINESS_LOGIC",
                    expected="Non-empty string",
                    actual="Empty string",
                    severity="ERROR"
                )

        # Rule 5: price must be positive if present
        if 'price' in product_data:
            price = product_data['price']
            if isinstance(price, (int, float)) and price <= 0:
                result.add_failure(
                    field='price',
                    rule="BUSINESS_LOGIC",
                    expected="Positive number",
                    actual=str(price),
                    severity="WARNING"
                )


# Self-test
if __name__ == "__main__":
    validator = SchemaValidator()

    # Test 1: Valid product
    valid_product = {
        "id": "alpha",
        "name": "AI Storybook",
        "pricing_tier": "standard_tier",
        "features": ["F1", "F2"]
    }
    result = validator.validate(valid_product)
    assert result.is_valid, "Valid product should pass"
    print("✅ Test 1 passed: Valid product accepted")

    # Test 2: Missing mandatory field
    invalid_product_1 = {
        "id": "beta",
        "pricing_tier": "standard_tier",
        "features": ["F1"]
        # Missing 'name'
    }
    result = validator.validate(invalid_product_1)
    assert not result.is_valid, "Product missing 'name' should fail"
    assert any(f.field == 'name' for f in result.failures)
    print("✅ Test 2 passed: Missing field detected")

    # Test 3: Wrong type (features as string not list)
    invalid_product_2 = {
        "id": "gamma",
        "name": "Test",
        "pricing_tier": "premium",
        "features": "F1 string"  # Wrong type
    }
    result = validator.validate(invalid_product_2)
    assert not result.is_valid, "Wrong type should fail"
    assert any(f.field == 'features' and f.rule == 'TYPE_CHECK' for f in result.failures)
    print("✅ Test 3 passed: Type check detected")

    # Test 4: Empty pricing_tier
    invalid_product_3 = {
        "id": "delta",
        "name": "Test",
        "pricing_tier": "",  # Empty
        "features": ["F1"]
    }
    result = validator.validate(invalid_product_3)
    assert not result.is_valid, "Empty pricing_tier should fail"
    assert any(f.field == 'pricing_tier' and f.rule == 'BUSINESS_LOGIC' for f in result.failures)
    print("✅ Test 4 passed: Business logic check detected")

    print("\n✅ All SchemaValidator self-tests passed!")
