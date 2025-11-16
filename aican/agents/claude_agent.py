from __future__ import annotations

from typing import Any, Dict, List
import time
from aican.agents.base import AgentContext, AgentResponse, BaseAgent, Message
from anthropic import Anthropic
from aican.monitoring.metrics_collector import get_metrics_collector


class ClaudeAgent(BaseAgent):
    """An agent that uses the Claude API to respond to messages."""

    def __init__(
        self,
        agent_id: str = "claude_agent",
        name: str = "Claude Agent",
        description: str = "An agent that uses the Claude API.",
        model: str = "claude-3-opus-20240229",
        api_key: str | None = None,
        **kwargs: Any,
    ):
        super().__init__(agent_id=agent_id, name=name, description=description, **kwargs)
        self.model = model
        self.client = Anthropic(api_key=api_key)
        self.metrics_collector = get_metrics_collector(db_path="agent_metrics.db")

    def validate_input(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> bool:
        """Validate that there is at least one message."""
        return len(messages) > 0

    async def execute(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """Execute the agent and get a response from the Claude API."""
        start_time = time.time()
        if not self.validate_input(messages, context):
            await self.metrics_collector.record_agent_execution(
                agent_id=self.agent_id,
                task_type="chat",
                execution_time=time.time() - start_time,
                success=False,
            )
            return AgentResponse(completed=False, message=Message(content="No input provided."))

        # Convert messages to the format expected by the Claude API
        claude_messages = [{"role": m.role, "content": m.content} for m in messages]

        # Get the response from the Claude API
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                messages=claude_messages,
            )
            success = True
        except Exception:
            success = False
            raise

        finally:
            await self.metrics_collector.record_agent_execution(
                agent_id=self.agent_id,
                task_type="chat",
                execution_time=time.time() - start_time,
                success=success,
            )

        # Create a response message
        response_message = Message(
            content=response.content[0].text,
            role="assistant",
            metadata={"model": self.model},
        )

        return AgentResponse(completed=True, message=response_message)
