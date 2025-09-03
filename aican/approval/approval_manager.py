"""
Approval manager handling workflow approval processes.

This module is responsible only for managing approvals, following
Single Responsibility Principle (SRP).
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import uuid4

from ..core.interfaces import IApprovalManager


class ApprovalManager(IApprovalManager):
    """Manages workflow approval processes."""

    def __init__(self, tu_agent_integration=None):
        """Initialize approval manager with optional Tu Agent integration."""
        self.tu_agent = tu_agent_integration
        self.logger = logging.getLogger(__name__)
        self._pending_approvals: Dict[str, Dict[str, Any]] = {}

    async def request_approval(
        self, workflow_id: str, execution_id: str, request_data: Dict[str, Any]
    ) -> str:
        """Request approval for workflow execution."""
        approval_id = str(uuid4())

        approval_request = {
            "id": approval_id,
            "workflow_id": workflow_id,
            "execution_id": execution_id,
            "request_data": request_data,
            "status": "pending",
            "created_at": datetime.now(),
            "approver": None,
            "approved_at": None,
            "comments": None,
            "rejection_reason": None,
        }

        self._pending_approvals[approval_id] = approval_request

        # Attempt to request approval through Tu Agent if available
        if self.tu_agent:
            try:
                await self._request_tu_agent_approval(approval_request)
            except Exception as e:
                self.logger.warning(f"Failed to request Tu Agent approval: {e}")

        self.logger.info(
            f"Created approval request {approval_id} for workflow {workflow_id}"
        )
        return approval_id

    async def check_approval_status(self, approval_id: str) -> Dict[str, Any]:
        """Check the status of an approval request."""
        approval = self._pending_approvals.get(approval_id)
        if not approval:
            return {"error": f"Approval request {approval_id} not found"}

        return {
            "id": approval["id"],
            "status": approval["status"],
            "workflow_id": approval["workflow_id"],
            "execution_id": approval["execution_id"],
            "created_at": approval["created_at"].isoformat(),
            "approver": approval["approver"],
            "approved_at": (
                approval["approved_at"].isoformat() if approval["approved_at"] else None
            ),
            "comments": approval["comments"],
            "rejection_reason": approval["rejection_reason"],
        }

    async def approve(
        self, approval_id: str, approver: str, comments: Optional[str] = None
    ) -> bool:
        """Approve a workflow execution."""
        approval = self._pending_approvals.get(approval_id)
        if not approval:
            self.logger.error(f"Approval request {approval_id} not found")
            return False

        if approval["status"] != "pending":
            self.logger.warning(f"Approval {approval_id} is not in pending status")
            return False

        approval["status"] = "approved"
        approval["approver"] = approver
        approval["approved_at"] = datetime.now()
        approval["comments"] = comments

        self.logger.info(
            f"Approved workflow execution {approval['execution_id']} by {approver}"
        )
        return True

    async def reject(self, approval_id: str, approver: str, reason: str) -> bool:
        """Reject a workflow execution."""
        approval = self._pending_approvals.get(approval_id)
        if not approval:
            self.logger.error(f"Approval request {approval_id} not found")
            return False

        if approval["status"] != "pending":
            self.logger.warning(f"Approval {approval_id} is not in pending status")
            return False

        approval["status"] = "rejected"
        approval["approver"] = approver
        approval["approved_at"] = datetime.now()
        approval["rejection_reason"] = reason

        self.logger.info(
            f"Rejected workflow execution {approval['execution_id']} by {approver}: {reason}"
        )
        return True

    async def _request_tu_agent_approval(
        self, approval_request: Dict[str, Any]
    ) -> None:
        """Request approval through Tu Agent integration."""
        if not self.tu_agent:
            return

        try:
            tu_request = {
                "type": "workflow_approval",
                "approval_id": approval_request["id"],
                "workflow_id": approval_request["workflow_id"],
                "execution_id": approval_request["execution_id"],
                "request_data": approval_request["request_data"],
                "timestamp": approval_request["created_at"].isoformat(),
            }

            # This would integrate with the actual Tu Agent system
            await self.tu_agent.request_approval(tu_request)

        except Exception as e:
            self.logger.error(f"Failed to request Tu Agent approval: {e}")
            raise

    async def auto_approve(
        self, approval_id: str, reason: str = "Auto-approved"
    ) -> bool:
        """Automatically approve a request (for non-critical workflows)."""
        return await self.approve(approval_id, "system", reason)

    async def list_pending_approvals(self) -> List[Dict[str, Any]]:
        """List all pending approval requests."""
        pending = []
        for approval in self._pending_approvals.values():
            if approval["status"] == "pending":
                pending.append(
                    {
                        "id": approval["id"],
                        "workflow_id": approval["workflow_id"],
                        "execution_id": approval["execution_id"],
                        "created_at": approval["created_at"].isoformat(),
                        "request_data": approval["request_data"],
                    }
                )
        return pending

    async def cleanup_old_approvals(self, days_old: int = 30) -> int:
        """Clean up old approval requests."""
        cutoff_date = datetime.now() - timedelta(days=days_old)
        removed_count = 0

        approval_ids_to_remove = []
        for approval_id, approval in self._pending_approvals.items():
            if approval["created_at"] < cutoff_date and approval["status"] != "pending":
                approval_ids_to_remove.append(approval_id)

        for approval_id in approval_ids_to_remove:
            del self._pending_approvals[approval_id]
            removed_count += 1

        self.logger.info(f"Cleaned up {removed_count} old approval requests")
        return removed_count

    def get_approval_count(self) -> Dict[str, int]:
        """Get count of approvals by status."""
        counts = {"pending": 0, "approved": 0, "rejected": 0}
        for approval in self._pending_approvals.values():
            status = approval["status"]
            if status in counts:
                counts[status] += 1
        return counts
