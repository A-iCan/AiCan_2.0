"""
Guardrails
==========

Input/output validation and safety checks.
"""

from typing import Optional
from dataclasses import dataclass
import re

@dataclass
class ValidationResult:
    passed: bool
    reason: Optional[str] = None

class Guardrails:
    """Basic guardrails for agent safety"""

    # Patterns to detect in input
    DANGEROUS_PATTERNS = [
        r"rm\s+-rf",  # Dangerous shell commands
        r"DROP\s+TABLE",  # SQL injection
        r"<script",  # XSS
        r"eval\(",  # Code injection
    ]

    # PII patterns
    PII_PATTERNS = {
        "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
        "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
        "credit_card": r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b",
    }

    def validate_input(self, text: str) -> ValidationResult:
        """Validate user input"""
        # Check for dangerous patterns
        for pattern in self.DANGEROUS_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return ValidationResult(
                    passed=False,
                    reason=f"Dangerous pattern detected: {pattern}"
                )

        return ValidationResult(passed=True)

    def validate_output(self, text: str) -> ValidationResult:
        """Validate agent output"""
        # Check length
        if len(text) > 100000:
            return ValidationResult(
                passed=False,
                reason="Output too long (>100k chars)"
            )

        return ValidationResult(passed=True)

    def mask_pii(self, text: str) -> str:
        """Mask PII in text"""
        masked = text

        # Mask emails
        masked = re.sub(self.PII_PATTERNS["email"], "[EMAIL]", masked)

        # Mask SSN
        masked = re.sub(self.PII_PATTERNS["ssn"], "[SSN]", masked)

        # Mask credit cards
        masked = re.sub(self.PII_PATTERNS["credit_card"], "[CREDIT_CARD]", masked)

        return masked

    def check_pii(self, text: str) -> bool:
        """Check if text contains PII"""
        for pattern in self.PII_PATTERNS.values():
            if re.search(pattern, text):
                return True
        return False
