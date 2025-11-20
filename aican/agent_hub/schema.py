"""
Agent Event Schema: Single Source of Truth for agent communication.

This replaces ad-hoc GitHub issue parsing, Slack messages, and other
interface-specific formats with a unified internal protocol.
"""

from dataclasses import dataclass
from typing import Literal, Optional, Dict, Any, List

EventType = Literal["TASK", "STATUS", "QUESTION", "DIRECTIVE", "HEARTBEAT"]
Priority = Literal["P0", "P1", "P2", "P3"]


@dataclass
class AgentEvent:
    """
    Core event schema for agent-to-agent and interface-to-agent communication.
    
    This is the internal protocol. All interfaces (GitHub, Slack, CLI, CRM)
    are adapters that project/consume AgentEvents.
    """
    event_id: str
    conversation_id: str
    type: EventType
    priority: Priority
    created_at: str
    sender: str  # "agent:planner", "user:teano", "system:orchestrator"
    targets: List[str]  # ["agent:coder"], ["team:all"], ["role:planner"]
    payload: Dict[str, Any]  # arbitrary, but strongly typed at higher layers
    state: str  # "NEW", "CLAIMED", "IN_PROGRESS", "DONE", "CANCELLED"
    metadata: Dict[str, Any]  # e.g. experiment_id, deadline, cost_estimate

