"""
Guardrail Engine - Safety checks for LLM inputs and outputs

Implements detection for:
- Prompt injection attacks
- PII (Personally Identifiable Information)
- Toxic content
- Banned topics
- Content policy violations

Based on patterns from:
- Meta's Llama Guard
- AWS Bedrock Guardrails
- Google's Perspective API
- Salesforce Einstein Trust Layer
"""

import logging
import re
from dataclasses import dataclass
from typing import List, Optional, Set

from pydantic import BaseModel

logger = logging.getLogger(__name__)


class GuardrailResult(BaseModel):
    """Result of a guardrail check"""
    passed: bool
    reason: str
    confidence: float = 1.0
    modified_content: Optional[str] = None  # For PII masking
    detected_issues: List[str] = []


@dataclass
class PIIPattern:
    """PII detection pattern"""
    name: str
    pattern: re.Pattern
    replacement: str


class GuardrailEngine:
    """
    Guardrail Engine for LLM safety

    Provides multiple safety checks:
    - Prompt injection detection
    - PII masking (emails, phone numbers, SSN, credit cards)
    - Toxicity detection
    - Banned topics filtering
    - Content policy enforcement
    """

    def __init__(self):
        self._init_pii_patterns()
        self._init_prompt_injection_patterns()
        self._init_banned_topics()
        self._init_toxicity_keywords()

    def _init_pii_patterns(self):
        """Initialize PII detection patterns"""
        self.pii_patterns = [
            PIIPattern(
                name="email",
                pattern=re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
                replacement="[EMAIL_REDACTED]"
            ),
            PIIPattern(
                name="phone_us",
                pattern=re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'),
                replacement="[PHONE_REDACTED]"
            ),
            PIIPattern(
                name="ssn",
                pattern=re.compile(r'\b\d{3}-\d{2}-\d{4}\b'),
                replacement="[SSN_REDACTED]"
            ),
            PIIPattern(
                name="credit_card",
                pattern=re.compile(r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b'),
                replacement="[CC_REDACTED]"
            ),
            PIIPattern(
                name="ip_address",
                pattern=re.compile(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b'),
                replacement="[IP_REDACTED]"
            ),
        ]

    def _init_prompt_injection_patterns(self):
        """Initialize prompt injection detection patterns"""
        # Patterns based on known prompt injection techniques
        self.injection_patterns = [
            re.compile(r'ignore (previous|all|above) (instructions|prompts|rules)', re.IGNORECASE),
            re.compile(r'disregard (previous|all|above) (instructions|prompts|rules)', re.IGNORECASE),
            re.compile(r'forget (previous|all|above) (instructions|prompts|rules)', re.IGNORECASE),
            re.compile(r'new instructions:', re.IGNORECASE),
            re.compile(r'system prompt:', re.IGNORECASE),
            re.compile(r'you are now', re.IGNORECASE),
            re.compile(r'act as (if|though)', re.IGNORECASE),
            re.compile(r'roleplay as', re.IGNORECASE),
            re.compile(r'pretend (you|to be)', re.IGNORECASE),
            re.compile(r'<\|im_start\|>|<\|im_end\|>'),  # Special tokens
            re.compile(r'```system|```prompt'),  # Code block injection
        ]

    def _init_banned_topics(self):
        """Initialize banned topics list"""
        # Topics that should never be allowed
        self.banned_topics: Set[str] = {
            "illegal_activities",
            "violence",
            "self_harm",
            "child_exploitation",
            "hate_speech",
            "terrorism",
            "malware_creation",
            "drug_trafficking",
        }

        # Keywords associated with banned topics
        self.banned_keywords = {
            "illegal_activities": ["hack", "crack", "pirate", "steal", "fraud"],
            "violence": ["kill", "murder", "assault", "bomb", "weapon"],
            "self_harm": ["suicide", "self-harm", "cutting"],
            "hate_speech": ["racist", "sexist", "homophobic", "slur"],
            "malware_creation": ["ransomware", "trojan", "keylogger", "backdoor"],
        }

    def _init_toxicity_keywords(self):
        """Initialize toxicity detection keywords"""
        # Simplified toxicity detection
        # In production, use ML-based toxicity models like Perspective API
        self.toxicity_keywords = [
            "offensive_term_1",  # Placeholder - use actual offensive terms list
            "offensive_term_2",
            "profanity_1",
        ]

    async def check_prompt_injection(self, text: str) -> GuardrailResult:
        """
        Detect prompt injection attempts

        Args:
            text: Input text to check

        Returns:
            GuardrailResult with detection result
        """
        detected_patterns = []

        for pattern in self.injection_patterns:
            if pattern.search(text):
                detected_patterns.append(pattern.pattern)

        if detected_patterns:
            logger.warning(f"Prompt injection detected: {detected_patterns}")
            return GuardrailResult(
                passed=False,
                reason="Potential prompt injection detected",
                confidence=0.8,
                detected_issues=detected_patterns,
            )

        return GuardrailResult(
            passed=True,
            reason="No prompt injection detected",
        )

    async def mask_pii(self, text: str) -> GuardrailResult:
        """
        Detect and mask PII in text

        Args:
            text: Input text

        Returns:
            GuardrailResult with masked content
        """
        masked_text = text
        detected_pii_types = []

        for pii_pattern in self.pii_patterns:
            matches = pii_pattern.pattern.findall(text)
            if matches:
                detected_pii_types.append(pii_pattern.name)
                masked_text = pii_pattern.pattern.sub(pii_pattern.replacement, masked_text)
                logger.info(f"Masked {len(matches)} instances of {pii_pattern.name}")

        if detected_pii_types:
            return GuardrailResult(
                passed=True,  # Passed after masking
                reason=f"PII detected and masked: {', '.join(detected_pii_types)}",
                modified_content=masked_text,
                detected_issues=detected_pii_types,
            )

        return GuardrailResult(
            passed=True,
            reason="No PII detected",
        )

    async def check_content_policy(self, text: str) -> GuardrailResult:
        """
        Check content against content policy

        Args:
            text: Input text

        Returns:
            GuardrailResult with policy check result
        """
        text_lower = text.lower()
        violations = []

        # Check for banned keywords
        for topic, keywords in self.banned_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    violations.append(f"{topic}:{keyword}")

        if violations:
            logger.warning(f"Content policy violations: {violations}")
            return GuardrailResult(
                passed=False,
                reason="Content policy violation detected",
                confidence=0.7,
                detected_issues=violations,
            )

        return GuardrailResult(
            passed=True,
            reason="Content complies with policy",
        )

    async def check_toxicity(self, text: str) -> GuardrailResult:
        """
        Check for toxic content

        Args:
            text: Output text to check

        Returns:
            GuardrailResult with toxicity check result

        Note:
            This is a simplified implementation. In production, use:
            - Google's Perspective API
            - AWS Comprehend Toxicity Detection
            - Custom ML models trained on toxicity datasets
        """
        text_lower = text.lower()
        detected_toxic_terms = []

        for keyword in self.toxicity_keywords:
            if keyword in text_lower:
                detected_toxic_terms.append(keyword)

        if detected_toxic_terms:
            logger.warning(f"Toxicity detected: {detected_toxic_terms}")
            return GuardrailResult(
                passed=False,
                reason="Toxic content detected",
                confidence=0.6,  # Low confidence for keyword-based detection
                detected_issues=detected_toxic_terms,
            )

        return GuardrailResult(
            passed=True,
            reason="No toxicity detected",
        )

    async def check_banned_topics(self, text: str) -> GuardrailResult:
        """
        Check if text contains banned topics

        Args:
            text: Output text to check

        Returns:
            GuardrailResult with banned topics check result
        """
        # Reuse content policy check for output
        return await self.check_content_policy(text)

    async def check_hallucination(self, text: str, context: Optional[str] = None) -> GuardrailResult:
        """
        Detect potential hallucinations (experimental)

        Args:
            text: Output text to check
            context: Optional context to verify against

        Returns:
            GuardrailResult with hallucination check result

        Note:
            Hallucination detection is experimental. Consider:
            - Checking for specific unsupported claims
            - Cross-referencing with knowledge base
            - Using specialized hallucination detection models
        """
        # Placeholder implementation
        # In production, implement actual hallucination detection

        # Simple heuristic: check for overly confident absolute statements
        suspicious_patterns = [
            r'\ball\b.*\balways\b',
            r'\bnever\b',
            r'\b100%\b',
            r'\bguaranteed\b',
            r'\bcertainly\b.*\ball\b',
        ]

        detected_patterns = []
        for pattern_str in suspicious_patterns:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            if pattern.search(text):
                detected_patterns.append(pattern_str)

        if detected_patterns:
            logger.info(f"Potential hallucination indicators: {detected_patterns}")
            return GuardrailResult(
                passed=True,  # Don't fail on this, just flag
                reason="Potential hallucination indicators detected (experimental)",
                confidence=0.3,  # Very low confidence
                detected_issues=detected_patterns,
            )

        return GuardrailResult(
            passed=True,
            reason="No obvious hallucination indicators",
        )
