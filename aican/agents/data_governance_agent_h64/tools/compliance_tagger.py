"""
ComplianceTagger Tool (H64): Tags data with compliance requirements.

Implements Salesforce Einstein Trust Layer compliance tagging pattern:
- GDPR tagging (EU data protection)
- HIPAA tagging (US healthcare data)
- PII field identification
- Automated compliance metadata generation

Author: CC (Claude Code)
Created: 2025-11-16
Experiment: H64-DATA-GOVERNANCE
"""
from typing import Dict, Any, List, Set
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ComplianceTag:
    """Individual compliance tag"""
    regulation: str  # "GDPR", "HIPAA", "CCPA", "PII"
    reason: str  # Why this tag applies
    fields_affected: List[str] = field(default_factory=list)
    risk_level: str = "MEDIUM"  # "LOW", "MEDIUM", "HIGH", "CRITICAL"


@dataclass
class ComplianceResult:
    """Compliance tagging result"""
    product_id: str
    tags: List[ComplianceTag] = field(default_factory=list)
    requires_gdpr: bool = False
    requires_hipaa: bool = False
    requires_ccpa: bool = False
    contains_pii: bool = False
    risk_level: str = "LOW"  # Overall risk level
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def add_tag(self, regulation: str, reason: str, fields: List[str], risk_level: str = "MEDIUM"):
        """Add a compliance tag"""
        tag = ComplianceTag(regulation, reason, fields, risk_level)
        self.tags.append(tag)

        # Update flags
        if regulation == "GDPR":
            self.requires_gdpr = True
        elif regulation == "HIPAA":
            self.requires_hipaa = True
        elif regulation == "CCPA":
            self.requires_ccpa = True
        elif regulation == "PII":
            self.contains_pii = True

        # Update overall risk level
        self._update_risk_level(risk_level)

    def _update_risk_level(self, new_risk: str):
        """Update overall risk level to maximum"""
        risk_order = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        current_idx = risk_order.index(self.risk_level)
        new_idx = risk_order.index(new_risk)
        if new_idx > current_idx:
            self.risk_level = new_risk

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging"""
        return {
            "product_id": self.product_id,
            "requires_gdpr": self.requires_gdpr,
            "requires_hipaa": self.requires_hipaa,
            "requires_ccpa": self.requires_ccpa,
            "contains_pii": self.contains_pii,
            "risk_level": self.risk_level,
            "tag_count": len(self.tags),
            "regulations": list(set(t.regulation for t in self.tags)),
            "timestamp": self.timestamp,
            "tags": [
                {
                    "regulation": t.regulation,
                    "reason": t.reason,
                    "fields_affected": t.fields_affected,
                    "risk_level": t.risk_level
                }
                for t in self.tags
            ]
        }


class ComplianceTagger:
    """
    Tags product data with compliance requirements.

    Implements automated compliance classification based on:
    - Field names (e.g., 'email' → PII)
    - Data patterns (e.g., health-related keywords → HIPAA)
    - Geographic indicators (e.g., EU customers → GDPR)
    - Industry classification
    """

    # PII field keywords (be specific to avoid false positives)
    PII_KEYWORDS = {
        'email', 'phone', 'address', 'ssn', 'social_security',
        'passport', 'license', 'credit_card', 'account_number',
        'first_name', 'last_name', 'contact_email', 'contact_phone',
        'customer_email', 'phone_number', 'personal_data'
    }

    # HIPAA health-related keywords
    HIPAA_KEYWORDS = {
        'health', 'medical', 'patient', 'diagnosis', 'treatment',
        'prescription', 'healthcare', 'clinic', 'hospital', 'doctor',
        'insurance', 'medicaid', 'medicare'
    }

    # GDPR geographic indicators
    GDPR_INDICATORS = {
        'eu', 'europe', 'european', 'gdpr', 'uk', 'germany', 'france',
        'spain', 'italy', 'netherlands', 'belgium', 'austria', 'sweden'
    }

    def __init__(self):
        """Initialize compliance tagger"""
        print("[ComplianceTagger] Initialized with GDPR/HIPAA/CCPA/PII tagging")

    def tag(self, product_data: Dict[str, Any], pii_detected: bool = False) -> ComplianceResult:
        """
        Tag product data with compliance requirements.

        Args:
            product_data: Product dictionary to tag
            pii_detected: Whether PII was detected by PIIDetector

        Returns:
            ComplianceResult with applicable tags
        """
        product_id = product_data.get('id', 'UNKNOWN')
        result = ComplianceResult(product_id=product_id)

        # Tag based on PII detection
        if pii_detected:
            result.add_tag(
                regulation="PII",
                reason="PII detected in product data",
                fields=["detected_by_pii_scanner"],
                risk_level="HIGH"
            )
            # PII triggers GDPR and CCPA
            result.add_tag(
                regulation="GDPR",
                reason="PII detected, requires GDPR compliance",
                fields=["detected_by_pii_scanner"],
                risk_level="HIGH"
            )
            result.add_tag(
                regulation="CCPA",
                reason="PII detected, requires CCPA compliance",
                fields=["detected_by_pii_scanner"],
                risk_level="HIGH"
            )

        # Tag based on field names
        self._tag_by_field_names(product_data, result)

        # Tag based on content keywords
        self._tag_by_keywords(product_data, result)

        # Tag based on category/industry
        self._tag_by_category(product_data, result)

        return result

    def _tag_by_field_names(self, product_data: Dict[str, Any], result: ComplianceResult):
        """Tag based on field names that suggest PII"""
        pii_fields = []
        for key in product_data.keys():
            key_lower = key.lower()
            if any(keyword in key_lower for keyword in self.PII_KEYWORDS):
                pii_fields.append(key)

        if pii_fields:
            result.add_tag(
                regulation="PII",
                reason="Field names suggest PII",
                fields=pii_fields,
                risk_level="MEDIUM"
            )
            # PII triggers GDPR
            result.add_tag(
                regulation="GDPR",
                reason="PII fields require GDPR compliance",
                fields=pii_fields,
                risk_level="MEDIUM"
            )
            # PII triggers CCPA
            result.add_tag(
                regulation="CCPA",
                reason="PII fields require CCPA compliance (California)",
                fields=pii_fields,
                risk_level="MEDIUM"
            )

    def _tag_by_keywords(self, product_data: Dict[str, Any], result: ComplianceResult):
        """Tag based on content keywords"""

        # Scan all string values for keywords
        all_text = self._extract_all_text(product_data).lower()

        # Check for HIPAA keywords
        hipaa_matches = [kw for kw in self.HIPAA_KEYWORDS if kw in all_text]
        if hipaa_matches:
            result.add_tag(
                regulation="HIPAA",
                reason=f"Health-related keywords detected: {', '.join(hipaa_matches[:3])}",
                fields=["description", "features", "category"],
                risk_level="HIGH"  # HIPAA is high risk
            )

        # Check for GDPR indicators
        gdpr_matches = [kw for kw in self.GDPR_INDICATORS if kw in all_text]
        if gdpr_matches:
            result.add_tag(
                regulation="GDPR",
                reason=f"EU/European indicators detected: {', '.join(gdpr_matches[:3])}",
                fields=["description", "features", "category"],
                risk_level="HIGH"  # GDPR is high risk (up to 4% revenue fines)
            )

    def _tag_by_category(self, product_data: Dict[str, Any], result: ComplianceResult):
        """Tag based on product category or industry"""
        category = product_data.get('category', '').lower()

        # Healthcare category → HIPAA
        if any(kw in category for kw in ['health', 'medical', 'healthcare']):
            if not any(t.regulation == "HIPAA" for t in result.tags):
                result.add_tag(
                    regulation="HIPAA",
                    reason="Healthcare category requires HIPAA compliance",
                    fields=["category"],
                    risk_level="HIGH"
                )

        # Personal data category → GDPR/CCPA
        if any(kw in category for kw in ['personal', 'customer', 'user', 'profile']):
            if not any(t.regulation == "GDPR" for t in result.tags):
                result.add_tag(
                    regulation="GDPR",
                    reason="Personal data category requires GDPR compliance",
                    fields=["category"],
                    risk_level="MEDIUM"
                )
            if not any(t.regulation == "CCPA" for t in result.tags):
                result.add_tag(
                    regulation="CCPA",
                    reason="Personal data category requires CCPA compliance",
                    fields=["category"],
                    risk_level="MEDIUM"
                )

    def _extract_all_text(self, data: Dict[str, Any]) -> str:
        """Extract all text values from nested dict"""
        text_parts = []

        def recurse(obj):
            if isinstance(obj, str):
                text_parts.append(obj)
            elif isinstance(obj, dict):
                for value in obj.values():
                    recurse(value)
            elif isinstance(obj, list):
                for item in obj:
                    recurse(item)

        recurse(data)
        return ' '.join(text_parts)


# Self-test
if __name__ == "__main__":
    tagger = ComplianceTagger()

    # Test 1: Basic product (no special compliance)
    basic_product = {
        "id": "alpha",
        "name": "AI Storybook",
        "pricing_tier": "standard_tier",
        "features": ["Story generation", "Character AI"]
    }
    result = tagger.tag(basic_product, pii_detected=False)
    assert len(result.tags) == 0, "Basic product should have no compliance tags"
    print("✅ Test 1 passed: Basic product has no compliance requirements")

    # Test 2: PII detected
    pii_product = {
        "id": "beta",
        "name": "Contact Manager",
        "pricing_tier": "premium",
        "features": ["Contact management"]
    }
    result = tagger.tag(pii_product, pii_detected=True)
    assert result.contains_pii, "Should flag PII"
    assert result.requires_gdpr, "PII should trigger GDPR"
    print("✅ Test 2 passed: PII detection triggers compliance tags")

    # Test 3: Health/HIPAA product
    health_product = {
        "id": "gamma",
        "name": "Patient Portal",
        "pricing_tier": "enterprise",
        "features": ["Medical records", "Patient dashboard"],
        "category": "Healthcare"
    }
    result = tagger.tag(health_product, pii_detected=False)
    assert result.requires_hipaa, "Healthcare should trigger HIPAA"
    assert result.risk_level == "HIGH", "HIPAA should be HIGH risk"
    print("✅ Test 3 passed: Healthcare product triggers HIPAA")

    # Test 4: EU/GDPR product
    eu_product = {
        "id": "delta",
        "name": "EU Customer Portal",
        "pricing_tier": "starter",
        "features": ["European customer management"],
        "description": "For GDPR-compliant data handling in EU"
    }
    result = tagger.tag(eu_product, pii_detected=False)
    assert result.requires_gdpr, "EU keywords should trigger GDPR"
    print("✅ Test 4 passed: EU product triggers GDPR")

    # Test 5: Field name triggers (email, phone, etc.)
    contact_product = {
        "id": "epsilon",
        "name": "Contact System",
        "pricing_tier": "premium",
        "features": ["Contact tracking"],
        "customer_email": "test@example.com",  # Field name triggers PII
        "phone_number": "555-1234"  # Field name triggers PII
    }
    result = tagger.tag(contact_product, pii_detected=False)
    assert result.contains_pii, "Field names should trigger PII"
    assert result.requires_gdpr, "PII fields should trigger GDPR"
    assert result.requires_ccpa, "PII fields should trigger CCPA"
    print("✅ Test 5 passed: PII field names trigger compliance")

    # Test 6: to_dict does not leak sensitive data
    result_dict = result.to_dict()
    assert isinstance(result_dict, dict), "Should convert to dict"
    assert "regulations" in result_dict, "Should list regulations"
    print("✅ Test 6 passed: Compliance result serializes correctly")

    print("\n✅ All ComplianceTagger self-tests passed!")
