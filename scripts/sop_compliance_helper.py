#!/usr/bin/env python3
"""
SOP v24.1 Message Compliance Helper
Ensures all agents emit properly formatted bus messages.
"""

import json
from datetime import datetime
from typing import Dict, Any, List, Optional

class SOPCompliance:
    """Helper to create SOP v24.1 compliant messages."""
    
    SOP_VERSION = "v24.1"
    
    @staticmethod
    def create_message(
        agent_name: str,
        message_type: str,
        priority: str,
        recipients: List[str],
        body: Dict[str, Any],
        correlation_id: Optional[str] = None,
        stream: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a SOP v24.1 compliant message.
        
        Args:
            agent_name: Full agent name (no abbreviations)
            message_type: COORDINATION_INTENT, STATUS, TASK, ERROR, etc.
            priority: P0, P1, or P2
            recipients: List of recipient agent names or ["ALL"]
            body: Message content
            correlation_id: Optional correlation ID (auto-generated if not provided)
            stream: Stream name (required for COORDINATION_INTENT)
        
        Returns:
            SOP v24.1 compliant message dictionary
        """
        now = datetime.utcnow()
        ts = now.isoformat() + "Z"
        
        if not correlation_id:
            correlation_id = f"{agent_name.lower().replace(' ', '-')}-{message_type.lower()}-{int(now.timestamp())}"
        
        message = {
            "from": agent_name,
            "to": recipients,
            "type": message_type,
            "priority": priority,
            "sop": SOPCompliance.SOP_VERSION,
            "ts": ts,
            "correlation_id": correlation_id,
            "body": body,
            "verification": {
                "mvg_timestamp": ts,
                "freshness_seconds": 0
            }
        }
        
        if stream:
            message["stream"] = stream
        
        return message
    
    @staticmethod
    def validate_message(message: Dict[str, Any]) -> tuple[bool, List[str]]:
        """
        Validate a message against SOP v24.1 schema.
        
        Returns:
            (is_valid, list_of_violations)
        """
        required_fields = {'from', 'to', 'type', 'priority', 'sop', 'ts', 'correlation_id', 'verification'}
        violations = []
        
        for field in required_fields:
            if field not in message:
                violations.append(f"MISSING_FIELD: {field}")
        
        if 'verification' in message and isinstance(message['verification'], dict):
            if 'mvg_timestamp' not in message['verification']:
                violations.append("MISSING_VERIFICATION_FIELD: mvg_timestamp")
            if 'freshness_seconds' not in message['verification']:
                violations.append("MISSING_VERIFICATION_FIELD: freshness_seconds")
        
        return len(violations) == 0, violations

