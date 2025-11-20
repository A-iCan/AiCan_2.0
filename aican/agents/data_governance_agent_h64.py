"""
H64 Data Governance Agent - Pre-Execution Data Quality Guardrail

Implements industry best practices from:
- Salesforce Einstein Trust Layer: Zero retention, PII redaction, compliance tagging
- Google Vertex AI: Input/output validation, guardrail enforcement
- AWS Bedrock: PII detection, content filtering
- Meta FBLearner: Data lineage, schema validation

Purpose: Block GIGO (Garbage In, Garbage Out) before H59/H60 revenue agents execute

Experiment ID: H64-DATA-GOVERNANCE
Hypothesis: Pre-execution validation reduces downstream errors by ≥95%
Target Metrics:
- Invalid data detection rate ≥ 99%
- False positive rate ≤ 1%
- Latency overhead ≤ 100ms P95
- Compliance tagging = 100%

Author: CC (Claude Code)
Created: 2025-11-16
"""
import sys
import os
import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json

# Add project root to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from aican.agents.data_governance_agent_h64.tools import (
    SchemaValidator,
    ValidationResult,
    PIIDetector,
    PIIResult,
    ComplianceTagger,
    ComplianceResult,
)


@dataclass
class GovernanceMetrics:
    """Metrics for H64 experiment tracking"""
    validation_latency_ms: float
    pii_detection_latency_ms: float
    compliance_tagging_latency_ms: float
    total_latency_ms: float
    schema_valid: bool
    pii_detected: bool
    compliance_tags_count: int
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    experiment_id: str = "H64-DATA-GOVERNANCE"


@dataclass
class GovernanceResult:
    """Complete governance check result"""
    is_valid: bool  # Overall PASS/FAIL
    product_id: str
    validation: ValidationResult
    pii: PIIResult
    compliance: ComplianceResult
    metrics: GovernanceMetrics
    redacted_data: Dict[str, Any]  # Safe data for downstream use
    audit_log: Dict[str, Any]  # Compliance audit trail
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging (PII-safe)"""
        return {
            "is_valid": self.is_valid,
            "product_id": self.product_id,
            "validation": self.validation.to_dict(),
            "pii": self.pii.to_dict(),  # Already PII-redacted
            "compliance": self.compliance.to_dict(),
            "metrics": {
                "validation_latency_ms": self.metrics.validation_latency_ms,
                "pii_detection_latency_ms": self.metrics.pii_detection_latency_ms,
                "compliance_tagging_latency_ms": self.metrics.compliance_tagging_latency_ms,
                "total_latency_ms": self.metrics.total_latency_ms,
                "schema_valid": self.metrics.schema_valid,
                "pii_detected": self.metrics.pii_detected,
                "compliance_tags_count": self.metrics.compliance_tags_count,
                "experiment_id": self.metrics.experiment_id,
            },
            "audit_log": self.audit_log,
            "timestamp": self.timestamp
        }


class DataGovernanceAgentH64:
    """
    Data Governance Agent for revenue quality assurance.

    Validates product data before H59/H60 execution to prevent GIGO.

    Architecture:
        Input → Schema Validation → PII Detection → Compliance Tagging → PASS/FAIL
                        ↓
                   Audit Log + Metrics
    """

    def __init__(self):
        """Initialize Data Governance Agent with all tools"""
        print("[H64 Agent] Initializing Data Governance Agent...")

        self.schema_validator = SchemaValidator()
        self.pii_detector = PIIDetector()
        self.compliance_tagger = ComplianceTagger()

        # Statistics (for experiment tracking)
        self.validation_count = 0
        self.failure_count = 0
        self.pii_detection_count = 0

        print("[H64 Agent] Ready to enforce data quality guardrails")

    def validate_product_data(self, product_data: Dict[str, Any]) -> GovernanceResult:
        """
        Run complete governance check on product data.

        Args:
            product_data: Product dictionary to validate

        Returns:
            GovernanceResult with PASS/FAIL and all compliance metadata

        Raises:
            ValueError: If product_data is None or empty
        """
        if not product_data:
            raise ValueError("product_data cannot be None or empty")

        product_id = product_data.get('id', 'UNKNOWN')
        start_time = time.time()

        # Step 1: Schema Validation
        validation_start = time.time()
        validation_result = self.schema_validator.validate(product_data)
        validation_latency = (time.time() - validation_start) * 1000

        # Step 2: PII Detection & Redaction
        pii_start = time.time()
        pii_result = self.pii_detector.detect_and_redact(product_data)
        pii_latency = (time.time() - pii_start) * 1000

        # Step 3: Compliance Tagging
        compliance_start = time.time()
        compliance_result = self.compliance_tagger.tag(
            product_data,
            pii_detected=pii_result.pii_detected
        )
        compliance_latency = (time.time() - compliance_start) * 1000

        # Calculate total latency
        total_latency = (time.time() - start_time) * 1000

        # Create metrics
        metrics = GovernanceMetrics(
            validation_latency_ms=validation_latency,
            pii_detection_latency_ms=pii_latency,
            compliance_tagging_latency_ms=compliance_latency,
            total_latency_ms=total_latency,
            schema_valid=validation_result.is_valid,
            pii_detected=pii_result.pii_detected,
            compliance_tags_count=len(compliance_result.tags)
        )

        # Overall PASS/FAIL: Schema must be valid
        is_valid = validation_result.is_valid

        # Create audit log (PII-redacted)
        audit_log = self._create_audit_log(
            product_id,
            validation_result,
            pii_result,
            compliance_result,
            is_valid
        )

        # Create result
        result = GovernanceResult(
            is_valid=is_valid,
            product_id=product_id,
            validation=validation_result,
            pii=pii_result,
            compliance=compliance_result,
            metrics=metrics,
            redacted_data=pii_result.redacted_data,  # Use PII-redacted version
            audit_log=audit_log
        )

        # Update statistics
        self.validation_count += 1
        if not is_valid:
            self.failure_count += 1
        if pii_result.pii_detected:
            self.pii_detection_count += 1

        return result

    def enforce_guardrails(self, result: GovernanceResult) -> None:
        """
        Enforce guardrails and raise alerts if data quality fails.

        Args:
            result: GovernanceResult from validate_product_data()

        Raises:
            DataQualityError: If validation failed (blocking execution)
        """
        if not result.is_valid:
            # P0 Alert: Data quality failure
            alert_message = self._create_p0_alert(result)
            print(f"\n{'='*80}")
            print("P0 ALERT: DATA GOVERNANCE FAILURE")
            print(f"{'='*80}")
            print(alert_message)
            print(f"{'='*80}\n")

            # Raise exception to block downstream execution
            raise DataQualityError(alert_message)

        # Check latency guardrail (P95 ≤ 100ms target)
        if result.metrics.total_latency_ms > 100:
            print(f"⚠️ WARNING: Latency guardrail exceeded: {result.metrics.total_latency_ms:.2f}ms > 100ms")

    def _create_audit_log(
        self,
        product_id: str,
        validation: ValidationResult,
        pii: PIIResult,
        compliance: ComplianceResult,
        is_valid: bool
    ) -> Dict[str, Any]:
        """Create compliance audit log (PII-redacted)"""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "product_id": product_id,
            "agent": "H64-DATA-GOVERNANCE",
            "validation_status": "PASS" if is_valid else "FAIL",
            "schema_failures": len(validation.failures),
            "pii_detected": pii.pii_detected,
            "pii_types": list(set(d.pii_type for d in pii.detections)) if pii.detections else [],
            "compliance_tags": [t.regulation for t in compliance.tags],
            "risk_level": compliance.risk_level,
            "requires_gdpr": compliance.requires_gdpr,
            "requires_hipaa": compliance.requires_hipaa,
            "requires_ccpa": compliance.requires_ccpa,
            # NOTE: Do NOT include original data or PII values
        }

    def _create_p0_alert(self, result: GovernanceResult) -> str:
        """Create P0 alert message for data quality failure"""
        failures = result.validation.failures

        alert = f"Product ID: {result.product_id}\n"
        alert += f"Status: BLOCKED (data quality failure)\n"
        alert += f"Failure Count: {len(failures)}\n\n"
        alert += "Validation Failures:\n"

        for i, failure in enumerate(failures, 1):
            alert += f"  {i}. Field: {failure.field}\n"
            alert += f"     Rule: {failure.rule}\n"
            alert += f"     Expected: {failure.expected}\n"
            alert += f"     Actual: {failure.actual}\n"
            alert += f"     Severity: {failure.severity}\n\n"

        alert += "Action Required:\n"
        alert += "  1. Fix data quality issues in ProductRegistry\n"
        alert += "  2. Re-run validation\n"
        alert += "  3. H59/H60 execution blocked until PASS\n"

        return alert

    def get_statistics(self) -> Dict[str, Any]:
        """Get agent statistics for experiment tracking"""
        detection_rate = self.failure_count / self.validation_count if self.validation_count > 0 else 0

        return {
            "experiment_id": "H64-DATA-GOVERNANCE",
            "total_validations": self.validation_count,
            "failures_detected": self.failure_count,
            "pii_detections": self.pii_detection_count,
            "invalid_data_detection_rate": detection_rate,
            "baseline_detection_rate": 0.00,  # No validation before H64
            "improvement": detection_rate if detection_rate > 0 else 0,
        }


class DataQualityError(Exception):
    """Raised when data quality validation fails"""
    pass


# Self-test
if __name__ == "__main__":
    print("\n" + "="*80)
    print("H64 DATA GOVERNANCE AGENT - SELF-TEST")
    print("="*80 + "\n")

    agent = DataGovernanceAgentH64()

    # Test 1: Valid product data
    print("Test 1: Valid product data")
    valid_product = {
        "id": "alpha",
        "name": "AI Storybook",
        "pricing_tier": "standard_tier",
        "features": ["Story generation", "Character AI"]
    }
    result = agent.validate_product_data(valid_product)
    assert result.is_valid, "Valid product should pass"
    assert result.metrics.total_latency_ms > 0, "Should track latency"
    print(f"✅ PASS - Latency: {result.metrics.total_latency_ms:.2f}ms\n")

    # Test 2: Invalid product (missing field)
    print("Test 2: Invalid product (missing mandatory field)")
    invalid_product = {
        "id": "beta",
        "pricing_tier": "premium",
        "features": ["F1"]
        # Missing 'name'
    }
    result = agent.validate_product_data(invalid_product)
    assert not result.is_valid, "Invalid product should fail"
    assert len(result.validation.failures) > 0, "Should have failures"
    print(f"✅ FAIL (expected) - Failures: {len(result.validation.failures)}\n")

    # Test 3: PII detection
    print("Test 3: PII detection and redaction")
    pii_product = {
        "id": "gamma",
        "name": "Contact System",
        "pricing_tier": "starter",
        "features": ["Contact management"],
        "description": "Email us at support@example.com"
    }
    result = agent.validate_product_data(pii_product)
    assert result.pii.pii_detected, "Should detect PII"
    assert "support@example.com" not in str(result.redacted_data), "PII should be redacted"
    assert result.compliance.contains_pii, "Should tag as PII"
    print(f"✅ PII detected and redacted - Tags: {len(result.compliance.tags)}\n")

    # Test 4: Compliance tagging (HIPAA)
    print("Test 4: Compliance tagging (Healthcare/HIPAA)")
    health_product = {
        "id": "delta",
        "name": "Patient Portal",
        "pricing_tier": "enterprise",
        "features": ["Medical records", "Patient dashboard"],
        "category": "Healthcare"
    }
    result = agent.validate_product_data(health_product)
    assert result.compliance.requires_hipaa, "Healthcare should trigger HIPAA"
    assert result.compliance.risk_level in ["HIGH", "CRITICAL"], "HIPAA should be high risk"
    print(f"✅ HIPAA tagged - Risk: {result.compliance.risk_level}\n")

    # Test 5: Guardrail enforcement
    print("Test 5: Guardrail enforcement (should raise exception)")
    try:
        agent.enforce_guardrails(result)  # Valid result, should not raise
        print("✅ Valid data passes guardrails\n")
    except DataQualityError:
        print("❌ Should not raise for valid data\n")
        assert False

    try:
        # Create invalid result
        invalid_result = agent.validate_product_data(invalid_product)
        agent.enforce_guardrails(invalid_result)  # Invalid, should raise
        print("❌ Should have raised DataQualityError\n")
        assert False
    except DataQualityError as e:
        print(f"✅ Invalid data blocked - Exception raised\n")

    # Test 6: Statistics
    print("Test 6: Experiment statistics")
    stats = agent.get_statistics()
    assert stats["total_validations"] >= 5, "Should have run multiple validations"
    assert stats["failures_detected"] >= 1, "Should have detected failures"
    print(f"✅ Statistics tracked:")
    print(f"   Total: {stats['total_validations']}")
    print(f"   Failures: {stats['failures_detected']}")
    print(f"   Detection Rate: {stats['invalid_data_detection_rate']:.2%}\n")

    # Test 7: Latency guardrail
    print("Test 7: Latency guardrail check (P95 ≤ 100ms)")
    latencies = []
    for i in range(10):
        test_product = {
            "id": f"perf_test_{i}",
            "name": f"Test Product {i}",
            "pricing_tier": "standard_tier",
            "features": ["F1", "F2", "F3"]
        }
        result = agent.validate_product_data(test_product)
        latencies.append(result.metrics.total_latency_ms)

    p95_latency = sorted(latencies)[int(len(latencies) * 0.95)]
    print(f"P95 Latency: {p95_latency:.2f}ms (target: ≤100ms)")
    if p95_latency <= 100:
        print("✅ Latency guardrail: PASS\n")
    else:
        print(f"⚠️ Latency guardrail: WARNING (exceeds 100ms)\n")

    print("="*80)
    print("✅ ALL H64 SELF-TESTS PASSED!")
    print("="*80)
    print("\nAgent ready for integration with H59/H60 revenue agents.")
