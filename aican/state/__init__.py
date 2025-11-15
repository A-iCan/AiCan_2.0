"""
AiCan State Management Module

Persistent state management for long-running agents.

Modules:
- state_manager: Conversation threads, agent memory, state checkpointing

Usage:
    from aican.state import AgentStateManager, Message, AgentMemory

    # Initialize state manager
    state_manager = AgentStateManager(retention_days=90)

    # Save conversation thread
    messages = [Message("msg1", "user", "Hello")]
    await state_manager.save_thread("thread1", "agent1", messages)

    # Load thread
    thread = await state_manager.load_thread("thread1")

    # Agent memory
    memory = await state_manager.load_agent_memory("agent1")
    memory.store_fact("key", "value")
    await state_manager.save_agent_memory("agent1", memory)

    # State checkpointing
    checkpoint_id = await state_manager.create_checkpoint("agent1", state_obj)
    restored = await state_manager.restore_checkpoint("agent1", checkpoint_id)
"""

from .state_manager import (
    AgentStateManager,
    Message,
    ConversationThread,
    AgentMemory,
    StateCheckpoint,
    StorageBackend,
    StateStorage,
    MemoryStorage
)

__all__ = [
    "AgentStateManager",
    "Message",
    "ConversationThread",
    "AgentMemory",
    "StateCheckpoint",
    "StorageBackend",
    "StateStorage",
    "MemoryStorage"
]

__version__ = "1.0.0"
