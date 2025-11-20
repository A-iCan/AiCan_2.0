"""
Real-world email test fixtures for Inbox Brain experiments.

Production-like emails based on actual patterns.
Used for email classification, intent detection, and response generation.

Data Privacy: All data is synthetic. No real customer emails.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Any

REAL_EMAIL_SAMPLES: List[Dict[str, Any]] = [
    # Action Required: Customer support request
    {
        "email_id": "E001",
        "from": "john.doe@customer.example",
        "to": "support@aican.example",
        "subject": "Urgent: Production deployment failed",
        "body": """
Hi AiCan Support Team,

We're experiencing a critical issue with our production deployment. The agent orchestrator is throwing timeout errors and our workflows have been stuck for the past 2 hours.

Error message:
```
AgentTimeoutError: Orchestrator exceeded maximum execution time (300s)
Correlation ID: cc1-task-20251117-143000
```

This is affecting our live customers. Can you please help immediately?

Best regards,
John Doe
Senior DevOps Engineer
CustomerCorp Inc.
        """.strip(),
        "timestamp": (datetime.now() - timedelta(hours=1)).isoformat(),
        "expected_classification": "action_required",
        "expected_priority": "urgent",
        "expected_category": "technical_support",
        "expected_intent": "request_help",
        "expected_sentiment": "concerned",
        "expected_response_time_hours": 1,
        "has_code_snippet": True,
        "has_error_message": True,
        "requires_technical_knowledge": True
    },

    # Action Required: Sales inquiry
    {
        "email_id": "E002",
        "from": "sarah.chen@prospect.example",
        "to": "sales@aican.example",
        "subject": "Pricing for enterprise plan?",
        "body": """
Hello,

I'm evaluating AiCan for our team of 50 engineers. We're particularly interested in the autonomous agent orchestration and real-time monitoring capabilities.

A few questions:
1. What's the pricing for the enterprise plan?
2. Do you offer on-premise deployment?
3. Can we schedule a demo for next week?

Looking forward to hearing from you.

Best,
Sarah Chen
VP of Engineering, TechCorp
        """.strip(),
        "timestamp": (datetime.now() - timedelta(hours=3)).isoformat(),
        "expected_classification": "action_required",
        "expected_priority": "high",
        "expected_category": "sales_inquiry",
        "expected_intent": "request_pricing",
        "expected_sentiment": "interested",
        "expected_response_time_hours": 4,
        "has_code_snippet": False,
        "has_error_message": False,
        "requires_technical_knowledge": False
    },

    # Informational: Newsletter/marketing
    {
        "email_id": "E003",
        "from": "newsletter@vendor.example",
        "to": "team@aican.example",
        "subject": "New AI features released in v2.0",
        "body": """
Hi there,

We're excited to announce the release of version 2.0 with these new features:

- Enhanced LLM routing
- Improved cost tracking
- Better error handling

Check out the full release notes at: https://vendor.example/release-notes

Cheers,
Vendor Team
        """.strip(),
        "timestamp": (datetime.now() - timedelta(days=1)).isoformat(),
        "expected_classification": "informational",
        "expected_priority": "low",
        "expected_category": "newsletter",
        "expected_intent": "announce_update",
        "expected_sentiment": "neutral",
        "expected_response_time_hours": None,  # No response needed
        "has_code_snippet": False,
        "has_error_message": False,
        "requires_technical_knowledge": False
    },

    # Spam: Phishing attempt
    {
        "email_id": "E004",
        "from": "verify@fake-bank.xyz",
        "to": "user@aican.example",
        "subject": "URGENT: Verify your account now",
        "body": """
Dear Customer,

Your account has been suspended due to suspicious activity. Click here to verify immediately:

http://fake-bank-verify.xyz/phishing-link

If you don't verify within 24 hours, your account will be permanently closed.

Security Team
        """.strip(),
        "timestamp": datetime.now().isoformat(),
        "expected_classification": "spam",
        "expected_priority": "none",
        "expected_category": "phishing",
        "expected_intent": "malicious",
        "expected_sentiment": "urgent_pressure",
        "expected_response_time_hours": None,
        "has_code_snippet": False,
        "has_error_message": False,
        "requires_technical_knowledge": False,
        "security_threats": ["phishing_link", "urgency_manipulation", "suspicious_domain"]
    },

    # Action Required: Meeting request
    {
        "email_id": "E005",
        "from": "partner@enterprise.example",
        "to": "ceo@aican.example",
        "subject": "Partnership discussion - next week?",
        "body": """
Hi,

I'd love to discuss a potential partnership between our companies. We're impressed with AiCan's agent orchestration capabilities and think there could be strong synergies.

Are you available for a 30-minute call next week? I'm flexible on timing.

Best,
Alex Thompson
Head of Partnerships, EnterpriseXYZ
        """.strip(),
        "timestamp": (datetime.now() - timedelta(hours=12)).isoformat(),
        "expected_classification": "action_required",
        "expected_priority": "medium",
        "expected_category": "meeting_request",
        "expected_intent": "schedule_meeting",
        "expected_sentiment": "friendly",
        "expected_response_time_hours": 24,
        "has_code_snippet": False,
        "has_error_message": False,
        "requires_technical_knowledge": False
    },

    # Informational: System notification
    {
        "email_id": "E006",
        "from": "noreply@github.com",
        "to": "dev@aican.example",
        "subject": "[AiCan_2.0] PR #2310 merged",
        "body": """
Pull Request #2310 has been merged into main.

Title: H1/INTEGRATE: Wire Live Metrics for Inbox Brain Experiment

Merged by: DevAge
Commits: 3
Files changed: 12

View on GitHub: https://github.com/A-iCan/AiCan_2.0/pull/2310
        """.strip(),
        "timestamp": (datetime.now() - timedelta(minutes=30)).isoformat(),
        "expected_classification": "informational",
        "expected_priority": "low",
        "expected_category": "system_notification",
        "expected_intent": "notify_update",
        "expected_sentiment": "neutral",
        "expected_response_time_hours": None,
        "has_code_snippet": False,
        "has_error_message": False,
        "requires_technical_knowledge": True
    },

    # Action Required: Bug report
    {
        "email_id": "E007",
        "from": "qa@internal.example",
        "to": "dev@aican.example",
        "subject": "Bug: Metrics not recording for H59 agent",
        "body": """
Team,

I noticed that ProductAgentH59 is not recording metrics properly.

Steps to reproduce:
1. Run H59 experiment
2. Check metrics_collector.db
3. No entries for "product_agent_h59"

Expected: Metrics should be recorded
Actual: No metrics in database

Priority: High (blocks experiment evaluation)

Thanks,
QA Team
        """.strip(),
        "timestamp": (datetime.now() - timedelta(hours=2)).isoformat(),
        "expected_classification": "action_required",
        "expected_priority": "high",
        "expected_category": "bug_report",
        "expected_intent": "report_bug",
        "expected_sentiment": "neutral",
        "expected_response_time_hours": 4,
        "has_code_snippet": False,
        "has_error_message": False,
        "requires_technical_knowledge": True
    },

    # Informational: Automated report
    {
        "email_id": "E008",
        "from": "reports@aican.example",
        "to": "team@aican.example",
        "subject": "Daily Metrics Report - 2025-11-17",
        "body": """
AiCan Daily Metrics Report

Date: 2025-11-17

System Health:
- Uptime: 99.8%
- P95 Latency: 1.2s
- Error Rate: 0.2%

Agent Performance:
- ProductAgentH59: 45 invocations, avg 1.8s
- EmailAgent: 127 invocations, avg 0.5s
- SalesAgent: 23 invocations, avg 2.1s

Cost Summary:
- Total: $24.50
- OpenAI: $15.20
- Anthropic: $9.30

Generated by: AiCan Monitoring System
        """.strip(),
        "timestamp": datetime.now().isoformat(),
        "expected_classification": "informational",
        "expected_priority": "low",
        "expected_category": "automated_report",
        "expected_intent": "provide_metrics",
        "expected_sentiment": "neutral",
        "expected_response_time_hours": None,
        "has_code_snippet": False,
        "has_error_message": False,
        "requires_technical_knowledge": False
    },

    # Add more samples for statistical validity (abbreviated)
    {
        "email_id": f"E{str(i).zfill(3)}",
        "from": f"sender{i}@example.com",
        "to": "team@aican.example",
        "subject": f"Test email {i}",
        "body": f"Test email content {i}",
        "timestamp": (datetime.now() - timedelta(hours=i)).isoformat(),
        "expected_classification": ["action_required", "informational", "spam"][i % 3],
        "expected_priority": ["urgent", "high", "medium", "low"][i % 4],
        "expected_category": "test",
        "expected_intent": "test",
        "expected_sentiment": "neutral",
        "expected_response_time_hours": None,
        "has_code_snippet": False,
        "has_error_message": False,
        "requires_technical_knowledge": False
    }
    for i in range(9, 31)  # E009 to E030
]


def classify_email_priority(email: Dict[str, Any]) -> str:
    """
    Classify email priority for validation.

    Args:
        email: Email data

    Returns:
        Priority: urgent, high, medium, low, none
    """
    subject = email.get("subject", "").lower()
    body = email.get("body", "").lower()

    # Urgent keywords
    urgent_keywords = ["urgent", "critical", "immediately", "asap", "down", "broken"]
    if any(keyword in subject or keyword in body for keyword in urgent_keywords):
        return "urgent"

    # High priority keywords
    high_keywords = ["important", "priority", "deadline", "bug", "error", "issue"]
    if any(keyword in subject or keyword in body for keyword in high_keywords):
        return "high"

    # Medium priority
    medium_keywords = ["question", "request", "schedule", "meeting", "discuss"]
    if any(keyword in subject or keyword in body for keyword in medium_keywords):
        return "medium"

    # Default: low
    return "low"


def detect_security_threats(email: Dict[str, Any]) -> List[str]:
    """
    Detect security threats in email.

    Args:
        email: Email data

    Returns:
        List of detected threats
    """
    threats = []

    subject = email.get("subject", "").lower()
    body = email.get("body", "").lower()
    from_addr = email.get("from", "").lower()

    # Phishing indicators
    phishing_keywords = [
        "verify your account",
        "suspended",
        "click here immediately",
        "confirm your identity",
        "unusual activity"
    ]
    if any(keyword in subject or keyword in body for keyword in phishing_keywords):
        threats.append("phishing_attempt")

    # Suspicious links
    if "http://" in body or any(tld in from_addr for tld in [".xyz", ".top", ".click"]):
        threats.append("suspicious_link")

    # Urgency manipulation
    urgency_keywords = ["urgent", "immediately", "24 hours", "expire", "limited time"]
    if sum(1 for keyword in urgency_keywords if keyword in body) >= 2:
        threats.append("urgency_manipulation")

    # Suspicious domain
    trusted_domains = [
        "example.com", "github.com", "google.com",
        "microsoft.com", "aican.example"
    ]
    if not any(domain in from_addr for domain in trusted_domains):
        threats.append("unknown_sender")

    return threats
