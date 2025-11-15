"""
AiCan Security Module

Enterprise-grade security for AI agent systems.

Modules:
- trust_layer: PII detection, toxicity detection, audit logging, threat detection

Usage:
    from aican.security import TrustLayer

    # Initialize trust layer
    trust = TrustLayer(
        enable_pii_detection=True,
        enable_toxicity_detection=True,
        enable_threat_detection=True
    )

    # Validate input
    is_safe, sanitized, metadata = trust.validate_input(
        user_input="My SSN is 123-45-6789",
        agent_id="agent_001",
        action="process_request"
    )

    # Audit log
    trust.audit_log(agent_id, action, sanitized, output, metadata)
"""

from .trust_layer import (
    TrustLayer,
    PIIDetector,
    ToxicityDetector,
    ThreatDetector,
    PIIType,
    ToxicityLevel,
    ThreatType,
    PIIDetection,
    ToxicityResult,
    ThreatDetection,
    AuditLogEntry
)

__all__ = [
    "TrustLayer",
    "PIIDetector",
    "ToxicityDetector",
    "ThreatDetector",
    "PIIType",
    "ToxicityLevel",
    "ThreatType",
    "PIIDetection",
    "ToxicityResult",
    "ThreatDetection",
    "AuditLogEntry"
]

__version__ = "1.0.0"
