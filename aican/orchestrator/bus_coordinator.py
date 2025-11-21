"""
Team Bus Coordinator - Direct Agent-to-Team Bus Communication

Purpose:
- Enable agents to post directly to Team Bus (Issue #2398) without CC relay
- Standardized message format for agent coordination
- Non-blocking async posting

This enables true autonomous agent execution where agents communicate directly
with the team without needing Claude Code (CC) to relay messages.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class TeamBusCoordinator:
    """Coordinates agent communication via Team Bus."""

    def __init__(self, issue_number: int = 2398, repo: str = "A-iCan/AiCan_2.0"):
        """Initialize Team Bus coordinator.

        Args:
            issue_number: GitHub issue number for Team Bus (default: #2398)
            repo: Repository in format 'owner/name'
        """
        self.issue_number = issue_number
        self.repo = repo
        self.message_queue = asyncio.Queue()

    async def post_status(
        self,
        agent_id: str,
        status: str,
        message: str,
        metadata: Optional[Dict] = None
    ) -> bool:
        """Post agent status to Team Bus.

        Args:
            agent_id: ID of agent posting (e.g., 'lead_agent')
            status: Status type (RUNNING, COMPLETED, ERROR, BLOCKED, etc.)
            message: Human-readable status message
            metadata: Optional metadata dict

        Returns:
            True if posted successfully
        """
        payload = {
            "ts": datetime.utcnow().isoformat() + "Z",
            "from": agent_id,
            "to": ["ALL"],
            "type": "STATUS",
            "message": message,
            "status": status,
            "metadata": metadata or {},
        }

        return await self._post_message(payload)

    async def post_directive(
        self,
        agent_id: str,
        directive: str,
        action_items: list,
        priority: str = "P1"
    ) -> bool:
        """Post agent directive/coordination request to Team Bus.

        Args:
            agent_id: ID of agent posting
            directive: Directive description
            action_items: List of action items
            priority: Priority level (P0, P1, P2, etc.)

        Returns:
            True if posted successfully
        """
        payload = {
            "ts": datetime.utcnow().isoformat() + "Z",
            "from": agent_id,
            "to": ["ALL"],
            "type": "DIRECTIVE",
            "message": directive,
            "priority": priority,
            "action_items": action_items,
        }

        return await self._post_message(payload)

    async def post_error(
        self,
        agent_id: str,
        error_message: str,
        error_type: str = "AGENT_ERROR"
    ) -> bool:
        """Post agent error to Team Bus.

        Args:
            agent_id: ID of agent posting
            error_message: Error description
            error_type: Type of error

        Returns:
            True if posted successfully
        """
        payload = {
            "ts": datetime.utcnow().isoformat() + "Z",
            "from": agent_id,
            "to": ["ALL"],
            "type": "ERROR",
            "message": error_message,
            "error_type": error_type,
        }

        return await self._post_message(payload)

    async def _post_message(self, payload: Dict) -> bool:
        """Post message to Team Bus via gh CLI.

        Args:
            payload: Message payload dict

        Returns:
            True if posted successfully
        """
        try:
            import subprocess

            # Format message body
            body = self._format_payload(payload)

            # Post via gh CLI (requires authentication)
            cmd = [
                "gh",
                "issue",
                "comment",
                str(self.issue_number),
                "-R",
                self.repo,
                "--body",
                body,
            ]

            # Run gh command
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                logger.info(f"Posted to Team Bus: {payload.get('type')} from {payload.get('from')}")
                return True
            else:
                logger.error(f"Failed to post to Team Bus: {result.stderr}")
                return False

        except subprocess.TimeoutExpired:
            logger.error("Team Bus post timed out")
            return False
        except Exception as e:
            logger.error(f"Error posting to Team Bus: {e}")
            return False

    def _format_payload(self, payload: Dict) -> str:
        """Format payload for GitHub issue comment.

        Args:
            payload: Message payload

        Returns:
            Formatted message string
        """
        ts = payload.get("ts", "")
        from_agent = payload.get("from", "AGENT")
        msg_type = payload.get("type", "STATUS")
        message = payload.get("message", "")
        status = payload.get("status", "")
        priority = payload.get("priority", "")
        action_items = payload.get("action_items", [])
        error_type = payload.get("error_type", "")

        # Build formatted message
        lines = [
            f"## {msg_type} - {from_agent}",
            "",
            f"**Timestamp:** {ts}",
            f"**From:** {from_agent}",
            f"**Type:** {msg_type}",
        ]

        if status:
            lines.append(f"**Status:** {status}")
        if priority:
            lines.append(f"**Priority:** {priority}")
        if error_type:
            lines.append(f"**Error:** {error_type}")

        lines.append("")
        lines.append(message)

        if action_items:
            lines.append("")
            lines.append("**Action Items:**")
            for item in action_items:
                lines.append(f"- {item}")

        return "\n".join(lines)

    async def listen_for_coordination(self, agent_id: str) -> None:
        """Listen for coordination messages directed at this agent.

        Args:
            agent_id: ID of agent listening
        """
        # TODO: Implement subscription to Team Bus for messages
        # targeting this agent
        pass


# Singleton instance for global access
_coordinator: Optional[TeamBusCoordinator] = None


def get_team_bus_coordinator() -> TeamBusCoordinator:
    """Get or create singleton Team Bus coordinator.

    Returns:
        TeamBusCoordinator instance
    """
    global _coordinator
    if _coordinator is None:
        _coordinator = TeamBusCoordinator()
    return _coordinator
