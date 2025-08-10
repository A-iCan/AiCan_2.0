"""
BehalfNegotiationAgent: autonomous representative agent to progress a target outcome
by composing follow-ups across channels, collecting a transcript, and stopping
when the goal is reached or a max attempt threshold is hit.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional

from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import ArtifactType


@dataclass
class Message:
    role: str
    content: str
    timestamp: str
    channel: str


class BehalfNegotiationAgent(BaseSpecializedAgent):
    def __init__(self, agent_id: str = "behalf_negotiation", llm_model: Any | None = None):
        super().__init__(agent_id, llm_model)
        self.max_attempts: int = 5
        self.default_channels: List[str] = ["email", "slack", "system"]

    def _define_capabilities(self) -> Dict[str, float]:
        return {
            "message_planning": 0.90,
            "channel_selection": 0.88,
            "negotiation_loop": 0.89,
            "status_tracking": 0.92,
        }

    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        task = (state.get("tasks") or [{}])[-1]
        description = task.get("description", "").strip()
        params = task.get("params", {}) if isinstance(task, dict) else {}
        target = params.get("target") or (description if description else "tbt")

        transcript: List[Message] = []
        status = "in_progress"

        for attempt in range(1, int(self.max_attempts) + 1):
            channel = self._select_channel(attempt)
            outbound = self._compose_message(target, attempt)
            await self._send_message(channel, outbound)
            transcript.append(
                Message(
                    role="agent",
                    content=outbound,
                    timestamp=datetime.now().isoformat(),
                    channel=channel,
                )
            )
            reply = await self._mock_receive_reply(target, attempt)
            if reply:
                transcript.append(
                    Message(
                        role="counterparty",
                        content=reply,
                        timestamp=datetime.now().isoformat(),
                        channel=channel,
                    )
                )
            if self._is_goal_reached(reply):
                status = "completed"
                break
            await asyncio.sleep(0)

        artifact = {
            "id": f"behalf_negotiation_{datetime.now().timestamp()}",
            "type": ArtifactType.REPORT,
            "content": {
                "target": target,
                "status": status,
                "attempts": attempt,
                "transcript": [m.__dict__ for m in transcript],
            },
            "metadata": {
                "channels_considered": list(self.default_channels),
                "goal_reached": status == "completed",
            },
            "created_by": self.agent_id,
            "created_at": datetime.now(),
            "version": "1.0",
            "validation_status": "completed" if status == "completed" else "partial",
            "confidence_score": 0.85 if status == "completed" else 0.65,
        }

        return {
            "success": True,
            "artifact": artifact,
            "completed": status == "completed",
            "attempts": attempt,
        }

    def _select_channel(self, attempt: int) -> str:
        return self.default_channels[(attempt - 1) % len(self.default_channels)]

    def _compose_message(self, target: str, attempt: int) -> str:
        if attempt == 1:
            return (
                f"Hello, following up on {target}. Could you please confirm details and next steps?"
            )
        if attempt == 2:
            return f"Gentle reminder regarding {target}. We aim to proceed—any update would be appreciated."
        if attempt == 3:
            return f"Escalation: {target} remains pending. Please advise blockers or approval path."
        return f"Final follow-up on {target}. If unavailable, propose an alternative timeline."

    async def _send_message(self, channel: str, content: str) -> bool:
        await asyncio.sleep(0)
        return True

    async def _mock_receive_reply(self, target: str, attempt: int) -> Optional[str]:
        await asyncio.sleep(0)
        if attempt >= 2:
            return f"Acknowledged. {target} is approved and scheduled."
        return None

    def _is_goal_reached(self, reply: Optional[str]) -> bool:
        return bool(reply and ("approved" in reply.lower() or "confirmed" in reply.lower()))
