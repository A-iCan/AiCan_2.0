"""
Email service components following SOLID principles.

This module refactors the EmailAgent into focused, single-responsibility services.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Protocol
from dataclasses import dataclass
from enum import Enum
import logging
import asyncio

from ..protocols.agent_protocols import EmailProcessorInterface


class EmailCategory(Enum):
    """Email categories."""

    PERSONAL = "personal"
    PROFESSIONAL = "professional"
    AUTOMATED = "automated"
    MARKETING = "marketing"
    SECURITY = "security"
    SPAM = "spam"
    NEWSLETTER = "newsletter"
    NOTIFICATION = "notification"


class Priority(Enum):
    """Email priority levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class EmailAnalysisResult:
    """Result of email analysis following SRP."""

    email_id: str
    category: EmailCategory
    priority: Priority
    sentiment: str
    key_topics: List[str]
    action_required: bool
    confidence_score: float
    risk_level: str
    suggested_response: Optional[str] = None


class EmailAnalyzer:
    """Analyzes email content following SRP."""

    def __init__(self, logger: Optional[logging.Logger] = None):
        self._logger = logger or logging.getLogger(__name__)

    async def analyze_email(self, email_data: Dict[str, Any]) -> EmailAnalysisResult:
        """Analyze email and return structured results."""
        try:
            email_id = email_data.get("id", "unknown")
            subject = email_data.get("subject", "")
            content = email_data.get("content", "")
            sender = email_data.get("sender", "")

            # Basic analysis - in real implementation this would use ML models
            category = self._categorize_email(subject, content, sender)
            priority = self._determine_priority(subject, content, sender)
            sentiment = self._analyze_sentiment(content)
            topics = self._extract_topics(subject, content)
            action_required = self._requires_action(content, category)
            confidence = self._calculate_confidence(subject, content)
            risk_level = self._assess_risk(sender, content)

            return EmailAnalysisResult(
                email_id=email_id,
                category=category,
                priority=priority,
                sentiment=sentiment,
                key_topics=topics,
                action_required=action_required,
                confidence_score=confidence,
                risk_level=risk_level,
            )

        except Exception as e:
            self._logger.error(f"Email analysis failed: {e}")
            raise

    def _categorize_email(self, subject: str, content: str, sender: str) -> EmailCategory:
        """Categorize email based on content."""
        # Simple rule-based categorization - replace with ML in production
        subject_lower = subject.lower()
        content_lower = content.lower()

        if any(word in subject_lower for word in ["security", "alert", "warning"]):
            return EmailCategory.SECURITY
        elif any(word in subject_lower for word in ["unsubscribe", "promotion", "offer"]):
            return EmailCategory.MARKETING
        elif "notification" in subject_lower or "automated" in content_lower:
            return EmailCategory.AUTOMATED
        else:
            return EmailCategory.PROFESSIONAL

    def _determine_priority(self, subject: str, content: str, sender: str) -> Priority:
        """Determine email priority."""
        if "urgent" in subject.lower() or "critical" in subject.lower():
            return Priority.CRITICAL
        elif "important" in subject.lower():
            return Priority.HIGH
        else:
            return Priority.MEDIUM

    def _analyze_sentiment(self, content: str) -> str:
        """Analyze sentiment of email content."""
        # Basic sentiment analysis - replace with proper NLP
        positive_words = ["thank", "great", "excellent", "pleased"]
        negative_words = ["problem", "issue", "error", "concern"]

        content_lower = content.lower()
        positive_count = sum(1 for word in positive_words if word in content_lower)
        negative_count = sum(1 for word in negative_words if word in content_lower)

        if positive_count > negative_count:
            return "positive"
        elif negative_count > positive_count:
            return "negative"
        else:
            return "neutral"

    def _extract_topics(self, subject: str, content: str) -> List[str]:
        """Extract key topics from email."""
        # Basic keyword extraction - replace with proper NLP
        keywords = ["meeting", "project", "deadline", "budget", "schedule"]
        found_topics = []

        text = (subject + " " + content).lower()
        for keyword in keywords:
            if keyword in text:
                found_topics.append(keyword)

        return found_topics

    def _requires_action(self, content: str, category: EmailCategory) -> bool:
        """Determine if email requires action."""
        action_indicators = ["please", "request", "need", "require", "deadline"]
        content_lower = content.lower()

        has_action_words = any(word in content_lower for word in action_indicators)
        is_actionable_category = category in [EmailCategory.PROFESSIONAL, EmailCategory.SECURITY]

        return has_action_words and is_actionable_category

    def _calculate_confidence(self, subject: str, content: str) -> float:
        """Calculate confidence score for analysis."""
        # Simple confidence calculation - improve with ML metrics
        base_confidence = 0.7

        if len(content) > 100:
            base_confidence += 0.1
        if len(subject) > 10:
            base_confidence += 0.1

        return min(base_confidence, 1.0)

    def _assess_risk(self, sender: str, content: str) -> str:
        """Assess security risk level."""
        # Basic risk assessment - enhance with security ML models
        suspicious_patterns = ["click here", "verify account", "urgent action"]
        content_lower = content.lower()

        risk_indicators = sum(1 for pattern in suspicious_patterns if pattern in content_lower)

        if risk_indicators >= 2:
            return "high"
        elif risk_indicators == 1:
            return "medium"
        else:
            return "low"


class EmailCategorizer:
    """Categorizes emails into predefined categories following SRP."""

    def __init__(self, analyzer: EmailAnalyzer):
        self._analyzer = analyzer

    async def categorize_email(self, email_data: Dict[str, Any]) -> str:
        """Categorize email and return category string."""
        analysis_result = await self._analyzer.analyze_email(email_data)
        return analysis_result.category.value

    async def batch_categorize(self, emails: List[Dict[str, Any]]) -> Dict[str, str]:
        """Categorize multiple emails efficiently."""
        results = {}
        tasks = []

        for email in emails:
            task = asyncio.create_task(self.categorize_email(email))
            tasks.append((email.get("id", "unknown"), task))

        for email_id, task in tasks:
            try:
                category = await task
                results[email_id] = category
            except Exception as e:
                results[email_id] = f"error: {str(e)}"

        return results


class EmailResponseGenerator:
    """Generates email responses following SRP."""

    def __init__(self, template_repository=None):
        self._template_repository = template_repository or self._default_templates()
        self._logger = logging.getLogger(__name__)

    async def generate_response(self, email_data: Dict[str, Any]) -> str:
        """Generate appropriate response for the email."""
        try:
            # In real implementation, this would use LLM or template engine
            category = email_data.get("category", "professional")
            subject = email_data.get("subject", "")

            template = self._template_repository.get(category, self._template_repository["default"])

            response = template.format(original_subject=subject, timestamp=self._get_timestamp())

            return response

        except Exception as e:
            self._logger.error(f"Response generation failed: {e}")
            return self._template_repository["error"]

    def _default_templates(self) -> Dict[str, str]:
        """Default response templates."""
        return {
            "professional": "Thank you for your email regarding '{original_subject}'. I have received your message and will respond shortly.",
            "security": "Thank you for the security notification. This has been forwarded to our security team for immediate review.",
            "marketing": "Thank you for your message. Please note that marketing inquiries are handled by our marketing department.",
            "default": "Thank you for your email. I have received your message.",
            "error": "Thank you for your email. There was an issue processing your request, but it has been logged for review.",
        }

    def _get_timestamp(self) -> str:
        """Get formatted timestamp."""
        from datetime import datetime

        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class EmailSecurityScanner:
    """Scans emails for security threats following SRP."""

    def __init__(self):
        self._threat_patterns = self._load_threat_patterns()
        self._logger = logging.getLogger(__name__)

    async def scan_email(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
        """Scan email for security threats."""
        try:
            threats = []
            risk_score = 0.0

            content = email_data.get("content", "")
            sender = email_data.get("sender", "")
            attachments = email_data.get("attachments", [])

            # Check for suspicious patterns
            pattern_threats = self._check_patterns(content)
            threats.extend(pattern_threats)

            # Check sender reputation
            sender_risk = self._check_sender(sender)
            threats.extend(sender_risk)

            # Check attachments
            attachment_threats = self._check_attachments(attachments)
            threats.extend(attachment_threats)

            # Calculate overall risk score
            risk_score = min(len(threats) * 0.3, 1.0)

            return {
                "email_id": email_data.get("id", "unknown"),
                "threats": threats,
                "risk_score": risk_score,
                "recommendation": self._get_recommendation(risk_score),
            }

        except Exception as e:
            self._logger.error(f"Security scan failed: {e}")
            return {
                "email_id": email_data.get("id", "unknown"),
                "threats": ["scan_error"],
                "risk_score": 0.5,
                "recommendation": "manual_review",
            }

    def _load_threat_patterns(self) -> List[str]:
        """Load threat detection patterns."""
        return [
            "click here to verify",
            "urgent action required",
            "your account will be closed",
            "download attachment immediately",
            "confirm your password",
        ]

    def _check_patterns(self, content: str) -> List[str]:
        """Check content for threat patterns."""
        threats = []
        content_lower = content.lower()

        for pattern in self._threat_patterns:
            if pattern in content_lower:
                threats.append(f"suspicious_pattern: {pattern}")

        return threats

    def _check_sender(self, sender: str) -> List[str]:
        """Check sender reputation."""
        # Basic sender checking - enhance with reputation services
        threats = []

        if not sender or "@" not in sender:
            threats.append("invalid_sender")
        elif any(domain in sender for domain in ["tempmail", "guerrilla"]):
            threats.append("temporary_email")

        return threats

    def _check_attachments(self, attachments: List[str]) -> List[str]:
        """Check attachments for threats."""
        threats = []
        dangerous_extensions = [".exe", ".scr", ".bat", ".com", ".pif"]

        for attachment in attachments:
            if any(attachment.lower().endswith(ext) for ext in dangerous_extensions):
                threats.append(f"dangerous_attachment: {attachment}")

        return threats

    def _get_recommendation(self, risk_score: float) -> str:
        """Get recommendation based on risk score."""
        if risk_score >= 0.7:
            return "block"
        elif risk_score >= 0.4:
            return "quarantine"
        elif risk_score >= 0.2:
            return "flag_for_review"
        else:
            return "allow"


class SOLIDEmailProcessor:
    """
    Main email processor that composes the specialized services.

    This follows the Composition pattern and implements EmailProcessorInterface.
    """

    def __init__(
        self,
        analyzer: Optional[EmailAnalyzer] = None,
        categorizer: Optional[EmailCategorizer] = None,
        response_generator: Optional[EmailResponseGenerator] = None,
        security_scanner: Optional[EmailSecurityScanner] = None,
    ):
        # Dependency injection - can be provided by DI container
        self._analyzer = analyzer or EmailAnalyzer()
        self._categorizer = categorizer or EmailCategorizer(self._analyzer)
        self._response_generator = response_generator or EmailResponseGenerator()
        self._security_scanner = security_scanner or EmailSecurityScanner()
        self._logger = logging.getLogger(__name__)

    async def analyze_email(self, email_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze email using composed services."""
        try:
            # Run analysis and security scan in parallel
            analysis_task = asyncio.create_task(self._analyzer.analyze_email(email_data))
            security_task = asyncio.create_task(self._security_scanner.scan_email(email_data))

            analysis_result, security_result = await asyncio.gather(analysis_task, security_task)

            return {
                "analysis": {
                    "category": analysis_result.category.value,
                    "priority": analysis_result.priority.value,
                    "sentiment": analysis_result.sentiment,
                    "topics": analysis_result.key_topics,
                    "action_required": analysis_result.action_required,
                    "confidence": analysis_result.confidence_score,
                },
                "security": security_result,
            }

        except Exception as e:
            self._logger.error(f"Email analysis failed: {e}")
            raise

    async def categorize_email(self, email_data: Dict[str, Any]) -> str:
        """Categorize email using categorizer service."""
        return await self._categorizer.categorize_email(email_data)

    async def generate_response(self, email_data: Dict[str, Any]) -> str:
        """Generate response using response generator service."""
        return await self._response_generator.generate_response(email_data)
