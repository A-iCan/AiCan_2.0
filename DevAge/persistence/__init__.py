"""
Agent Persistence Layer

Industry-validated persistence infrastructure for autonomous AI agents.

Components:
- Short-term memory: Redis (8hr TTL)
- Long-term memory: Cloud SQL PostgreSQL
- File memory: Cloud Storage (Anthropic pattern)
- Context pruning: 84% token reduction (Anthropic validation)

Usage:
    from DevAge.persistence import AgentMemoryManager, ContextPruner

    # Initialize memory manager
    manager = AgentMemoryManager()

    # Save agent state
    manager.save_state(
        agent_id="H61-agent",
        session_id="session-123",
        hypothesis_id="H61",
        phase="E",
        state_data={"samples": 30}
    )

    # Retrieve state
    state = manager.get_state("H61-agent", "session-123")

References:
- AWS Bedrock AgentCore Memory
- Anthropic Claude Memory Tool
- Google Cloud Agent Engine

See README.md for full documentation.
"""

from .agent_memory import (
    AgentState,
    AgentMemoryFile,
    TaskQueueEntry,
    ShortTermMemory,
    LongTermMemory,
    FileMemory,
    AgentMemoryManager
)

from .context_pruning import (
    MessageEntry,
    ContextPruningResult,
    ContextPruner
)

__all__ = [
    # Data models
    "AgentState",
    "AgentMemoryFile",
    "TaskQueueEntry",
    "MessageEntry",
    "ContextPruningResult",

    # Memory components
    "ShortTermMemory",
    "LongTermMemory",
    "FileMemory",
    "AgentMemoryManager",

    # Context management
    "ContextPruner",
]

__version__ = "1.0.0"
