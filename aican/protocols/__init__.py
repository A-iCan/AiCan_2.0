"""
AiCan Protocols Module

Standardized communication protocols for multi-agent systems.

Modules:
- agent_to_agent: Agent-to-Agent (A2A) protocol for inter-agent communication

Usage:
    from aican.protocols import A2AProtocol, AgentCapability

    # Initialize protocol
    protocol = A2AProtocol()

    # Register agent
    protocol.register_agent(
        agent_id="my_agent",
        agent_type="specialist",
        capabilities=[AgentCapability("deployment", "Deploy apps")],
        message_handler=my_handler
    )

    # Send message
    response = await protocol.send_message(
        from_agent="agent1",
        to_agent="agent2",
        content={"task": "deploy"},
        wait_for_response=True
    )
"""

from .agent_to_agent import (
    A2AProtocol,
    AgentRegistry,
    AgentCapability,
    AgentMetadata,
    A2AMessage,
    A2AResponse,
    MessageType,
    MessagePriority
)

__all__ = [
    "A2AProtocol",
    "AgentRegistry",
    "AgentCapability",
    "AgentMetadata",
    "A2AMessage",
    "A2AResponse",
    "MessageType",
    "MessagePriority"
]

__version__ = "1.0.0"
