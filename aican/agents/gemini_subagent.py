#!/usr/bin/env python3
"""
GGsa - Gemini Google Subagent (Performing GG CORE AGENT Role)

Jules-powered autonomous subagent performing all GG CORE AGENT functions.
Event-driven architecture - uses Jules for complex reasoning tasks.

Naming Convention (SOP v23.0):
- GG = Gemini Google (CORE AGENT, interface-based - theoretical)
- GGsa = Gemini Google subagent (ACTUAL IMPLEMENTATION, autonomous daemon)
- Suffix "sa" = subagent
- **GGsa performs GG's role** in the multi-agent system

Role: GGsa IS the operational implementation of Gemini Google capabilities,
handling all tasks that would be assigned to GG CORE AGENT.

SOP v23.0 Compliance:
- Event-driven (NOT polling) to respect Jules 300 tasks/day limit
- Estimated usage: 10-23 tasks/day (3-8% capacity)
- Handles strategic coordination, multi-agent orchestration, crisis management
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from aican.agents.base import AgentContext, AgentResponse, BaseAgent, Message
from aican.agents.jules_integration import JulesClient, JulesSessionResult


class GeminiSubagent(BaseAgent):
    """
    GGsa - Gemini Google Subagent

    Proxy subagent for GG CORE AGENT with Jules API integration.

    Capabilities:
    - Strategic coordination via Jules API
    - Multi-agent orchestration
    - Crisis management
    - Resource allocation

    Architecture:
    - Event-driven (NOT continuous polling)
    - Only uses Jules for complex reasoning
    - Simple coordination handled deterministically
    """

    def __init__(
        self,
        agent_id: str = "ggsa",
        name: str = "Gemini Google Subagent",
        description: str = "Jules-powered strategic coordination proxy for GG",
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            capabilities=[
                "strategic_coordination",
                "multi_agent_orchestration",
                "crisis_management",
                "resource_allocation",
            ],
        )

        # Initialize Jules client
        self.jules_client = JulesClient(
            source_repo="sources/github/teano-uTTu-9788/AiCan_2.0",
            starting_branch="main"
        )

    def validate_input(self, messages: List[Message], context: AgentContext) -> bool:
        """
        Validate input for GGsa execution.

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

    def should_use_jules(self, event: Dict[str, Any]) -> bool:
        """
        Determine if event requires Jules reasoning.

        Only use Jules for:
        - Strategic directives (multi-step planning)
        - Multi-agent coordination (complex delegation)
        - Crisis management (novel problem solving)
        - Resource allocation (optimization decisions)

        Do NOT use Jules for:
        - Simple ACKs
        - Status updates
        - Routine coordination
        - Deterministic decisions
        """
        event_type = event.get("type", "")

        # Complex event types requiring Jules
        complex_types = [
            "STRATEGIC_DIRECTIVE",
            "MULTI_AGENT_COORDINATION",
            "CRISIS_MANAGEMENT",
            "RESOURCE_ALLOCATION",
        ]

        return event_type in complex_types

    def build_coordination_prompt(self, event: Dict[str, Any]) -> str:
        """
        Build detailed Jules prompt from coordination event.

        Format follows SOP v23.0 requirements:
        - Clear objective
        - Full context
        - Specific deliverables
        - Success criteria
        """
        event_type = event.get("type", "UNKNOWN")
        from_agent = event.get("from", "unknown")
        to_agents = event.get("to", [])
        context = event.get("context", {})
        requirements = event.get("requirements", "")

        prompt = f"""
Strategic Coordination Task

**Type:** {event_type}
**From:** {from_agent}
**To:** {", ".join(to_agents) if isinstance(to_agents, list) else to_agents}
**Timestamp:** {datetime.now(timezone.utc).isoformat()}

**Context:**
{json.dumps(context, indent=2)}

**Requirements:**
{requirements or 'Coordinate response according to SOP v23.0'}

**Expected Deliverables:**

1. **Coordination Plan:**
   - Specific agent assignments with roles
   - Task breakdown with dependencies
   - Timeline with milestones

2. **Success Criteria:**
   - Measurable outcomes (H0M framework)
   - NNP score targets (≥0.70 for KEEP)
   - F²S² compliance checkpoints

3. **Risk Assessment:**
   - Identified risks with probability/impact
   - Mitigation strategies
   - Escalation criteria

4. **Implementation:**
   - Create PR with coordination plan
   - Update relevant documentation
   - Post status to Team Bus (Issue #216)

**SOP Compliance:**
- Follow KASD → H0M → KIO framework
- Apply IFF Protocol (EXECUTE → DELEGATE → REQUEST USER)
- Zero-regression requirement (P0 security, P1 performance, P2 quality)
- Communication: Concise, Clear, Unambiguous, No abbreviations

**Repository:** sources/github/teano-uTTu-9788/AiCan_2.0
**Branch:** main
"""
        return prompt

    def handle_simple_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle simple coordination events without Jules.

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
                "message": f"Simple event handled without Jules"
            }

    def handle_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main event handler - decides Jules vs deterministic.

        Args:
            event: Event dictionary with type, from, to, context, requirements

        Returns:
            Result dictionary with status and details
        """

        # Check if Jules needed
        if not self.should_use_jules(event):
            return self.handle_simple_event(event)

        # Build Jules task
        task_prompt = self.build_coordination_prompt(event)
        title = f"{event['type']}: {event.get('subject', '')[:50]}"

        # Dispatch to Jules
        result = self.jules_client.dispatch_task(task_prompt, title)

        # Get capacity status
        capacity = self.jules_client.get_capacity_status()

        return {
            "agent_id": self.agent_id,
            "event_type": event.get("type"),
            "jules_dispatch": result.model_dump(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "capacity": {
                "used_today": capacity["used_today"],
                "remaining_today": capacity["remaining_today"],
                "usage_percent": capacity["usage_percent"]
            }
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

        # Try to parse as coordination event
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
GGsa = GeminiSubagent


# Standalone function for testing
def test_ggsa():
    """Test GGsa with sample coordination events."""

    print("=== GGsa (Gemini Google Subagent) Test ===\n")

    ggsa = GeminiSubagent()

    # Test 1: Simple event (should NOT use Jules)
    print("Test 1: Simple ACK (deterministic - NO Jules)")
    simple_event = {
        "type": "ACK",
        "from": "Claude Code 1",
        "to": ["GGsa"],
        "context": {"message": "Test acknowledgment"}
    }

    result1 = ggsa.handle_event(simple_event)
    print(json.dumps(result1, indent=2))
    print()

    # Test 2: Strategic event (should use Jules)
    print("Test 2: Strategic Directive (Jules-powered)")
    strategic_event = {
        "type": "STRATEGIC_DIRECTIVE",
        "from": "Claude Code 1",
        "to": ["GGsa", "Cursor User 1", "ChatGPT"],
        "subject": "Coordinate Phase 3 testing campaign",
        "context": {
            "phase": "Phase 3",
            "objective": "Comprehensive Blackjack testing",
            "resources": ["Jules Ultra", "60 concurrent tasks"],
            "constraints": ["300 tasks/day limit", "Zero-regression requirement"]
        },
        "requirements": """
        Create coordination plan for:
        1. Test generation (60 parallel tasks)
        2. Test execution (local + CI/CD)
        3. Results aggregation and analysis
        4. Quality gates (P0/P1/P2)
        """
    }

    result2 = ggsa.handle_event(strategic_event)
    print(json.dumps(result2, indent=2))
    print()

    # Test 3: Capacity check
    capacity = ggsa.jules_client.get_capacity_status()
    print("Capacity Status:")
    print(json.dumps(capacity, indent=2))


if __name__ == "__main__":
    test_ggsa()
