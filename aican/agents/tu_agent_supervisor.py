#!/usr/bin/env python3
"""
Tu Agent Supervisor - Simplified version for test compatibility
Primary approval authority for AiCan 2.0 system
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional


class ApprovalDecision(Enum):
    """Tu Agent approval decisions"""

    APPROVED = "approved"
    REJECTED = "rejected"
    REQUIRES_MODIFICATION = "requires_modification"
    ESCALATE_TO_USER = "escalate_to_user"
    PENDING_REVIEW = "pending_review"


class OperationType(Enum):
    """Types of operations requiring approval"""

    CODE_GENERATION = "code_generation"
    CODE_MODIFICATION = "code_modification"
    FILE_SYSTEM_OPERATION = "file_system_operation"
    API_INTEGRATION = "api_integration"
    DATA_PROCESSING = "data_processing"
    WORKFLOW_EXECUTION = "workflow_execution"
    INFRASTRUCTURE_CHANGE = "infrastructure_change"
    DEPLOYMENT_OPERATION = "deployment_operation"
    SECURITY_OPERATION = "security_operation"
    USER_COMMUNICATION = "user_communication"


class ApprovalPriority(Enum):
    """Priority levels for approval requests"""

    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


@dataclass
class ApprovalResponse:
    """Tu Agent approval response"""

    request_id: str
    decision: ApprovalDecision
    reasoning: str
    conditions: list = None
    modifications_required: list = None
    approved_by: str = "tu_agent"
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()
        if self.conditions is None:
            self.conditions = []
        if self.modifications_required is None:
            self.modifications_required = []


class TuAgentSupervisor:
    """Simplified Tu Agent Supervisor for testing"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.is_active = False
        self.pending_requests = {}
        self.approval_history = []

    async def initialize(self):
        """Initialize Tu Agent"""
        self.is_active = True
        self.logger.info("Tu Agent Supervisor initialized")

    async def request_approval(
        self,
        operation_type: OperationType,
        description: str,
        details: Dict[str, Any],
        requesting_agent: str,
        priority: ApprovalPriority = ApprovalPriority.NORMAL,
        deadline: Optional[datetime] = None,
    ) -> str:
        """Request approval from Tu Agent - returns request_id"""

        request_id = f"req_{datetime.now().timestamp()}"

        # Store the request
        self.pending_requests[request_id] = {
            "operation_type": operation_type,
            "description": description,
            "details": details,
            "requesting_agent": requesting_agent,
            "priority": priority,
            "timestamp": datetime.now(),
        }

        # Auto-approve for testing
        response = ApprovalResponse(
            request_id=request_id,
            decision=ApprovalDecision.APPROVED,
            reasoning="Automatic approval for testing",
        )

        self.approval_history.append(response)

        return request_id

    async def get_approval_status(self, request_id: str) -> Optional[ApprovalResponse]:
        """Get approval status for a request"""

        # Check if we have this request in history
        for response in self.approval_history:
            if response.request_id == request_id:
                return response

        # Check if still pending
        if request_id in self.pending_requests:
            return ApprovalResponse(
                request_id=request_id,
                decision=ApprovalDecision.PENDING_REVIEW,
                reasoning="Request is pending Tu Agent review",
            )

        return None

    def get_approval_metrics(self) -> Dict[str, Any]:
        """Get approval system metrics"""
        return {
            "metrics": {
                "approved_requests": len(
                    [
                        r
                        for r in self.approval_history
                        if r.decision == ApprovalDecision.APPROVED
                    ]
                ),
                "rejected_requests": len(
                    [
                        r
                        for r in self.approval_history
                        if r.decision == ApprovalDecision.REJECTED
                    ]
                ),
                "total_requests": len(self.approval_history),
                "pending_requests": len(self.pending_requests),
            }
        }


# Factory function for compatibility
def create_tu_agent_supervisor() -> TuAgentSupervisor:
    """Create Tu Agent Supervisor instance"""
    return TuAgentSupervisor()
