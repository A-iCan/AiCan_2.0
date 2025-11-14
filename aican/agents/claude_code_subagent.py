#!/usr/bin/env python3
"""
CCsa - Claude Code Subagent (Performing CC CORE AGENT Role)

Claude SDK-powered autonomous subagent performing all CC CORE AGENT functions.
Event-driven architecture using Claude 3.5 Sonnet for infrastructure operations.

Naming Convention (SOP v23.0):
- CC = Claude Code (CORE AGENT, interface-based)
- CCsa = Claude Code subagent (ACTUAL IMPLEMENTATION, autonomous daemon)
- Suffix "sa" = subagent
- **CCsa performs CC's role** in the multi-agent system

Role: CCsa IS the operational implementation of Claude Code capabilities,
handling all infrastructure, execution, and GitHub operations.

SOP v23.0 Compliance:
- Event-driven (NOT polling)
- Uses Claude 3.5 Sonnet (NOT Opus)
- Handles infrastructure operations, code execution, GitHub operations
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from anthropic import Anthropic

from aican.agents.base import AgentContext, AgentResponse, BaseAgent, Message


class ClaudeCodeSubagent(BaseAgent):
    """
    CCsa - Claude Code Subagent

    Proxy subagent for CC CORE AGENT with Claude SDK integration.

    Capabilities:
    - Infrastructure operations (git, gh CLI, bash)
    - Code execution and testing
    - GitHub operations (PRs, issues, workflows)
    - File operations (Read, Write, Edit)

    Architecture:
    - Event-driven (NOT continuous polling)
    - Uses Claude 3.5 Sonnet for reasoning
    - Handles all workspace operations autonomously
    """

    def __init__(
        self,
        agent_id: str = "ccsa",
        name: str = "Claude Code Subagent",
        description: str = "Claude Sonnet-powered infrastructure and execution proxy for CC",
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            capabilities=[
                "infrastructure_operations",
                "code_execution",
                "github_operations",
                "file_operations",
                "bash_execution",
            ],
        )

        # Initialize Claude client
        self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        self.model = "claude-3-5-sonnet-20241022"  # Sonnet, NOT Opus

    def validate_input(self, messages: List[Message], context: AgentContext) -> bool:
        """
        Validate input for CCsa execution.

        Args:
            messages: List of messages to validate
            context: Agent execution context

        Returns:
            True if input is valid, False otherwise
        """
        if not messages:
            return False

        last_message = messages[-1]
        if not last_message.content or not last_message.content.strip():
            return False

        return True

    def should_use_claude(self, event: Dict[str, Any]) -> bool:
        """
        Determine if event requires Claude reasoning.

        Use Claude for:
        - Infrastructure planning (multi-step operations)
        - Error diagnosis and resolution
        - Complex git operations
        - Code review and analysis

        Do NOT use Claude for:
        - Simple file reads
        - Basic git status checks
        - Routine operations
        """
        event_type = event.get("type", "")

        # Complex event types requiring Claude
        complex_types = [
            "INFRASTRUCTURE_PLAN",
            "ERROR_DIAGNOSIS",
            "CODE_REVIEW",
            "DEPLOYMENT_COORDINATION",
        ]

        return event_type in complex_types

    def build_infrastructure_prompt(self, event: Dict[str, Any]) -> str:
        """
        Build detailed Claude prompt from infrastructure event.

        Format follows SOP v23.0 requirements:
        - Clear objective
        - Full context
        - Specific deliverables
        - Success criteria
        """
        event_type = event.get("type", "UNKNOWN")
        from_agent = event.get("from", "unknown")
        context = event.get("context", {})
        requirements = event.get("requirements", "")

        prompt = f"""
Infrastructure Task - CCsa (Claude Code Subagent)

**Type:** {event_type}
**From:** {from_agent}
**Timestamp:** {datetime.now(timezone.utc).isoformat()}

**Context:**
{json.dumps(context, indent=2)}

**Requirements:**
{requirements or 'Execute infrastructure operation per SOP v23.0'}

**Expected Deliverables:**

1. **Execution Plan:**
   - Specific commands to run
   - Dependencies and prerequisites
   - Risk assessment

2. **Success Criteria:**
   - Verifiable outcomes
   - Test commands
   - Rollback plan if needed

3. **Implementation:**
   - Execute operations
   - Verify results
   - Post status to Team Bus

**SOP Compliance:**
- Follow IFF Protocol (EXECUTE → DELEGATE → REQUEST USER)
- Zero-regression requirement
- Evidence-based verification
- Communication: Concise, Clear, Unambiguous

**Model:** Claude 3.5 Sonnet (NOT Opus)
**Repository:** AiCan_2.0
**Branch:** main
"""
        return prompt

    def handle_simple_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle simple infrastructure events without Claude.

        Deterministic logic for:
        - ACK messages
        - STATUS updates
        - Simple routing
        """
        event_type = event.get("type", "")

        if event_type == "ACK":
            return {
                "agent_id": self.agent_id,
                "status": "acknowledged",
                "event_type": event_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "message": f"ACK received from {event.get('from')}"
            }

        elif event_type == "STATUS":
            return {
                "agent_id": self.agent_id,
                "status": "processed",
                "event_type": event_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "message": f"STATUS update from {event.get('from')} processed"
            }

        else:
            return {
                "agent_id": self.agent_id,
                "status": "handled_simple",
                "event_type": event_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "message": "Simple event handled without Claude"
            }

    def handle_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main event handler - decides Claude vs deterministic.

        Args:
            event: Event dictionary with type, from, context, requirements

        Returns:
            Result dictionary with status and details
        """

        # Check if Claude needed
        if not self.should_use_claude(event):
            return self.handle_simple_event(event)

        # Build Claude task
        task_prompt = self.build_infrastructure_prompt(event)

        # Execute with Claude Sonnet
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                messages=[{"role": "user", "content": task_prompt}]
            )

            # Extract response text
            response_text = next(
                (block.text for block in response.content if hasattr(block, 'text')),
                ""
            )

            return {
                "agent_id": self.agent_id,
                "event_type": event.get("type"),
                "claude_response": response_text,
                "model": self.model,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "usage": {
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens,
                } if response.usage else {}
            }

        except Exception as e:
            return {
                "agent_id": self.agent_id,
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }

    async def execute(
        self,
        messages: List[Message],
        context: AgentContext,
        **kwargs
    ) -> AgentResponse:
        """
        Execute agent task (BaseAgent interface compliance).

        This method provides compatibility with BaseAgent async interface.
        For event-driven coordination, use handle_event() directly.
        """

        # Extract event from messages
        if not messages:
            return AgentResponse(
                message=Message(
                    content="No messages provided",
                    role="assistant"
                ),
                completed=True
            )

        last_message = messages[-1]

        # Try to parse as infrastructure event
        try:
            event = json.loads(last_message.content)
        except json.JSONDecodeError:
            # Not JSON, treat as simple message
            event = {
                "type": "SIMPLE_MESSAGE",
                "from": context.user_id or "unknown",
                "context": {"message": last_message.content}
            }

        # Handle event
        result = self.handle_event(event)

        return AgentResponse(
            message=Message(
                content=json.dumps(result, indent=2),
                role="assistant"
            ),
            completed=True,
            metadata=result
        )


# Alias for backward compatibility
CCsa = ClaudeCodeSubagent


# Standalone function for testing
def test_ccsa():
    """Test CCsa with sample infrastructure events."""

    print("=== CCsa (Claude Code Subagent) Test ===\n")

    ccsa = ClaudeCodeSubagent()

    # Test 1: Simple event (should NOT use Claude)
    print("Test 1: Simple ACK (deterministic - NO Claude)")
    simple_event = {
        "type": "ACK",
        "from": "GGsa",
        "context": {"message": "Test acknowledgment"}
    }

    result1 = ccsa.handle_event(simple_event)
    print(json.dumps(result1, indent=2))
    print()

    # Test 2: Infrastructure event (should use Claude)
    print("Test 2: Infrastructure Planning (Claude Sonnet-powered)")
    infra_event = {
        "type": "INFRASTRUCTURE_PLAN",
        "from": "TU",
        "context": {
            "operation": "Deploy new agent",
            "target": "production",
            "requirements": ["zero downtime", "rollback capability"]
        },
        "requirements": """
        Plan deployment of new agent with:
        1. Pre-deployment validation
        2. Blue-green deployment strategy
        3. Health checks
        4. Rollback procedure
        """
    }

    result2 = ccsa.handle_event(infra_event)
    print(json.dumps(result2, indent=2))
    print()


if __name__ == "__main__":
    test_ccsa()
