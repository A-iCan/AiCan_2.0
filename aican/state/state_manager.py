"""
AiCan Persistent State Management

Long-running agent state persistence and recovery.

Inspired by:
- Microsoft Azure AI Foundry (server-side agents with state management)
- AWS Bedrock (managed conversation threads)
- Salesforce Agentforce (Data Cloud state persistence)

Features:
- Conversation thread persistence
- Agent memory across sessions
- State checkpointing for recovery
- Multiple storage backends (PostgreSQL, Redis, S3)
- Automatic state serialization/deserialization
"""

import uuid
import json
import asyncio
import structlog
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Any, Optional, Protocol
from datetime import datetime, timedelta
from enum import Enum
import pickle
import base64

log = structlog.get_logger()


class StorageBackend(Enum):
    """Supported storage backends"""
    MEMORY = "memory"  # In-memory (development only)
    POSTGRESQL = "postgresql"  # Production persistent storage
    REDIS = "redis"  # Session cache
    S3 = "s3"  # File attachments


@dataclass
class Message:
    """Conversation message"""
    message_id: str
    role: str  # "user", "assistant", "system", "tool"
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "message_id": self.message_id,
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        """Create from dictionary"""
        return cls(
            message_id=data["message_id"],
            role=data["role"],
            content=data["content"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            metadata=data.get("metadata", {})
        )


@dataclass
class ConversationThread:
    """Conversation thread with messages"""
    thread_id: str
    agent_id: str
    messages: List[Message] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def add_message(self, role: str, content: str, metadata: Optional[Dict[str, Any]] = None):
        """Add message to thread"""
        message = Message(
            message_id=str(uuid.uuid4()),
            role=role,
            content=content,
            metadata=metadata or {}
        )
        self.messages.append(message)
        self.updated_at = datetime.now()

    def get_messages(self, limit: Optional[int] = None) -> List[Message]:
        """Get messages (most recent first)"""
        messages = sorted(self.messages, key=lambda m: m.timestamp, reverse=True)
        if limit:
            return messages[:limit]
        return messages

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "thread_id": self.thread_id,
            "agent_id": self.agent_id,
            "messages": [m.to_dict() for m in self.messages],
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConversationThread":
        """Create from dictionary"""
        return cls(
            thread_id=data["thread_id"],
            agent_id=data["agent_id"],
            messages=[Message.from_dict(m) for m in data.get("messages", [])],
            metadata=data.get("metadata", {}),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"])
        )


@dataclass
class AgentMemory:
    """Agent long-term memory"""
    agent_id: str
    facts: Dict[str, Any] = field(default_factory=dict)
    embeddings: Dict[str, List[float]] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def store_fact(self, key: str, value: Any):
        """Store a fact in memory"""
        self.facts[key] = value
        self.updated_at = datetime.now()

    def recall_fact(self, key: str) -> Optional[Any]:
        """Recall a fact from memory"""
        return self.facts.get(key)

    def store_embedding(self, key: str, embedding: List[float]):
        """Store an embedding"""
        self.embeddings[key] = embedding
        self.updated_at = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "agent_id": self.agent_id,
            "facts": self.facts,
            "embeddings": self.embeddings,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentMemory":
        """Create from dictionary"""
        return cls(
            agent_id=data["agent_id"],
            facts=data.get("facts", {}),
            embeddings=data.get("embeddings", {}),
            metadata=data.get("metadata", {}),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"])
        )


@dataclass
class StateCheckpoint:
    """Agent state checkpoint for recovery"""
    checkpoint_id: str
    agent_id: str
    state: Any  # Serialized agent state
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        # Serialize state using pickle and base64 encode
        state_bytes = pickle.dumps(self.state)
        state_b64 = base64.b64encode(state_bytes).decode('utf-8')

        return {
            "checkpoint_id": self.checkpoint_id,
            "agent_id": self.agent_id,
            "state": state_b64,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StateCheckpoint":
        """Create from dictionary"""
        # Deserialize state from base64 and pickle
        state_b64 = data["state"]
        state_bytes = base64.b64decode(state_b64)
        state = pickle.loads(state_bytes)

        return cls(
            checkpoint_id=data["checkpoint_id"],
            agent_id=data["agent_id"],
            state=state,
            timestamp=datetime.fromisoformat(data["timestamp"]),
            metadata=data.get("metadata", {})
        )


class StateStorage(Protocol):
    """Storage backend protocol"""

    async def save(self, key: str, value: Any) -> bool:
        """Save value"""
        ...

    async def load(self, key: str) -> Optional[Any]:
        """Load value"""
        ...

    async def delete(self, key: str) -> bool:
        """Delete value"""
        ...

    async def list_keys(self, prefix: str) -> List[str]:
        """List keys with prefix"""
        ...


class MemoryStorage:
    """In-memory storage (for development/testing)"""

    def __init__(self):
        self.data: Dict[str, Any] = {}

    async def save(self, key: str, value: Any) -> bool:
        """Save value"""
        self.data[key] = value
        return True

    async def load(self, key: str) -> Optional[Any]:
        """Load value"""
        return self.data.get(key)

    async def delete(self, key: str) -> bool:
        """Delete value"""
        if key in self.data:
            del self.data[key]
            return True
        return False

    async def list_keys(self, prefix: str) -> List[str]:
        """List keys with prefix"""
        return [k for k in self.data.keys() if k.startswith(prefix)]


class AgentStateManager:
    """
    Agent State Manager

    Provides persistent state management for long-running agents.

    Features:
    - Conversation thread persistence
    - Agent memory persistence
    - State checkpointing
    - Automatic cleanup of old data
    """

    def __init__(
        self,
        storage: Optional[StateStorage] = None,
        retention_days: int = 90,
        checkpoint_interval: timedelta = timedelta(minutes=5)
    ):
        self.storage = storage or MemoryStorage()
        self.retention_days = retention_days
        self.checkpoint_interval = checkpoint_interval

        log.info(
            "state_manager_initialized",
            retention_days=retention_days,
            checkpoint_interval_minutes=checkpoint_interval.total_seconds() / 60
        )

    # ========================================================================
    # Conversation Thread Management
    # ========================================================================

    async def save_thread(
        self,
        thread_id: str,
        agent_id: str,
        messages: List[Message],
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Persist conversation thread

        Args:
            thread_id: Thread identifier
            agent_id: Agent identifier
            messages: List of messages
            metadata: Additional metadata

        Returns:
            True if saved successfully
        """
        thread = ConversationThread(
            thread_id=thread_id,
            agent_id=agent_id,
            messages=messages,
            metadata=metadata or {}
        )

        key = f"thread:{thread_id}"
        success = await self.storage.save(key, thread.to_dict())

        if success:
            log.info(
                "thread_saved",
                thread_id=thread_id,
                agent_id=agent_id,
                message_count=len(messages)
            )

        return success

    async def load_thread(self, thread_id: str) -> Optional[ConversationThread]:
        """
        Restore conversation thread from storage

        Args:
            thread_id: Thread identifier

        Returns:
            ConversationThread or None if not found
        """
        key = f"thread:{thread_id}"
        data = await self.storage.load(key)

        if not data:
            log.warning("thread_not_found", thread_id=thread_id)
            return None

        thread = ConversationThread.from_dict(data)

        log.info(
            "thread_loaded",
            thread_id=thread_id,
            agent_id=thread.agent_id,
            message_count=len(thread.messages)
        )

        return thread

    async def delete_thread(self, thread_id: str) -> bool:
        """Delete conversation thread"""
        key = f"thread:{thread_id}"
        success = await self.storage.delete(key)

        if success:
            log.info("thread_deleted", thread_id=thread_id)

        return success

    async def list_threads(self, agent_id: Optional[str] = None) -> List[str]:
        """
        List all thread IDs

        Args:
            agent_id: Filter by agent ID (optional)

        Returns:
            List of thread IDs
        """
        keys = await self.storage.list_keys("thread:")
        thread_ids = [k.replace("thread:", "") for k in keys]

        # Filter by agent if specified
        if agent_id:
            filtered_threads = []
            for thread_id in thread_ids:
                thread = await self.load_thread(thread_id)
                if thread and thread.agent_id == agent_id:
                    filtered_threads.append(thread_id)
            return filtered_threads

        return thread_ids

    # ========================================================================
    # Agent Memory Management
    # ========================================================================

    async def save_agent_memory(
        self,
        agent_id: str,
        memory: AgentMemory
    ) -> bool:
        """
        Save agent's long-term memory

        Args:
            agent_id: Agent identifier
            memory: Agent memory object

        Returns:
            True if saved successfully
        """
        key = f"memory:{agent_id}"
        success = await self.storage.save(key, memory.to_dict())

        if success:
            log.info(
                "memory_saved",
                agent_id=agent_id,
                fact_count=len(memory.facts),
                embedding_count=len(memory.embeddings)
            )

        return success

    async def load_agent_memory(self, agent_id: str) -> Optional[AgentMemory]:
        """
        Load agent's long-term memory

        Args:
            agent_id: Agent identifier

        Returns:
            AgentMemory or None if not found
        """
        key = f"memory:{agent_id}"
        data = await self.storage.load(key)

        if not data:
            # Return empty memory if not found
            log.info("memory_not_found_creating_new", agent_id=agent_id)
            return AgentMemory(agent_id=agent_id)

        memory = AgentMemory.from_dict(data)

        log.info(
            "memory_loaded",
            agent_id=agent_id,
            fact_count=len(memory.facts),
            embedding_count=len(memory.embeddings)
        )

        return memory

    # ========================================================================
    # State Checkpointing
    # ========================================================================

    async def create_checkpoint(
        self,
        agent_id: str,
        state: Any,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create state checkpoint for recovery

        Args:
            agent_id: Agent identifier
            state: Agent state (any Python object)
            metadata: Additional metadata

        Returns:
            Checkpoint ID
        """
        checkpoint_id = str(uuid.uuid4())

        checkpoint = StateCheckpoint(
            checkpoint_id=checkpoint_id,
            agent_id=agent_id,
            state=state,
            metadata=metadata or {}
        )

        key = f"checkpoint:{agent_id}:{checkpoint_id}"
        await self.storage.save(key, checkpoint.to_dict())

        log.info(
            "checkpoint_created",
            checkpoint_id=checkpoint_id,
            agent_id=agent_id
        )

        return checkpoint_id

    async def restore_checkpoint(
        self,
        agent_id: str,
        checkpoint_id: str
    ) -> Optional[Any]:
        """
        Restore state from checkpoint

        Args:
            agent_id: Agent identifier
            checkpoint_id: Checkpoint identifier

        Returns:
            Restored state or None if not found
        """
        key = f"checkpoint:{agent_id}:{checkpoint_id}"
        data = await self.storage.load(key)

        if not data:
            log.warning(
                "checkpoint_not_found",
                checkpoint_id=checkpoint_id,
                agent_id=agent_id
            )
            return None

        checkpoint = StateCheckpoint.from_dict(data)

        log.info(
            "checkpoint_restored",
            checkpoint_id=checkpoint_id,
            agent_id=agent_id
        )

        return checkpoint.state

    async def list_checkpoints(self, agent_id: str) -> List[str]:
        """
        List all checkpoints for agent

        Args:
            agent_id: Agent identifier

        Returns:
            List of checkpoint IDs
        """
        keys = await self.storage.list_keys(f"checkpoint:{agent_id}:")
        checkpoint_ids = [k.split(":")[-1] for k in keys]

        return checkpoint_ids

    async def delete_checkpoint(
        self,
        agent_id: str,
        checkpoint_id: str
    ) -> bool:
        """Delete checkpoint"""
        key = f"checkpoint:{agent_id}:{checkpoint_id}"
        success = await self.storage.delete(key)

        if success:
            log.info(
                "checkpoint_deleted",
                checkpoint_id=checkpoint_id,
                agent_id=agent_id
            )

        return success

    # ========================================================================
    # Cleanup & Maintenance
    # ========================================================================

    async def cleanup_old_data(self):
        """Remove data older than retention period"""
        cutoff = datetime.now() - timedelta(days=self.retention_days)
        removed_count = 0

        # Cleanup threads
        thread_ids = await self.list_threads()
        for thread_id in thread_ids:
            thread = await self.load_thread(thread_id)
            if thread and thread.updated_at < cutoff:
                await self.delete_thread(thread_id)
                removed_count += 1

        if removed_count > 0:
            log.info(
                "old_data_cleaned",
                removed_count=removed_count,
                retention_days=self.retention_days
            )


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

async def example_usage():
    """Example: How to use the State Manager"""

    print("=" * 60)
    print("Persistent State Management Example")
    print("=" * 60)

    # Initialize state manager
    state_manager = AgentStateManager(
        retention_days=90,
        checkpoint_interval=timedelta(minutes=5)
    )

    # Example 1: Save and load conversation thread
    print("\n1. Conversation Thread Persistence:")

    thread_id = "thread_001"
    agent_id = "agent_001"

    messages = [
        Message(
            message_id=str(uuid.uuid4()),
            role="user",
            content="Deploy my application"
        ),
        Message(
            message_id=str(uuid.uuid4()),
            role="assistant",
            content="Deploying your application to AWS..."
        ),
        Message(
            message_id=str(uuid.uuid4()),
            role="assistant",
            content="Deployment complete! URL: https://app.example.com"
        )
    ]

    # Save thread
    await state_manager.save_thread(thread_id, agent_id, messages)
    print(f"   ✅ Saved thread with {len(messages)} messages")

    # Load thread
    loaded_thread = await state_manager.load_thread(thread_id)
    if loaded_thread:
        print(f"   ✅ Loaded thread: {len(loaded_thread.messages)} messages")
        print(f"      Latest message: {loaded_thread.messages[-1].content[:50]}...")

    # Example 2: Agent memory
    print("\n2. Agent Memory:")

    memory = await state_manager.load_agent_memory(agent_id)
    memory.store_fact("user_preference", "aws")
    memory.store_fact("last_deployment", "https://app.example.com")
    memory.store_embedding("deployment_001", [0.1, 0.2, 0.3])

    await state_manager.save_agent_memory(agent_id, memory)
    print(f"   ✅ Saved agent memory: {len(memory.facts)} facts, {len(memory.embeddings)} embeddings")

    # Reload memory
    loaded_memory = await state_manager.load_agent_memory(agent_id)
    preference = loaded_memory.recall_fact("user_preference")
    print(f"   ✅ Recalled fact: user_preference = {preference}")

    # Example 3: State checkpoints
    print("\n3. State Checkpointing:")

    agent_state = {
        "current_task": "deployment",
        "progress": 75,
        "variables": {"app_name": "my-app", "region": "us-east-1"}
    }

    checkpoint_id = await state_manager.create_checkpoint(
        agent_id,
        agent_state,
        metadata={"reason": "periodic_checkpoint"}
    )
    print(f"   ✅ Created checkpoint: {checkpoint_id[:16]}...")

    # Restore checkpoint
    restored_state = await state_manager.restore_checkpoint(agent_id, checkpoint_id)
    print(f"   ✅ Restored state: {restored_state}")

    # List all checkpoints
    checkpoints = await state_manager.list_checkpoints(agent_id)
    print(f"   ✅ Total checkpoints for agent: {len(checkpoints)}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    asyncio.run(example_usage())
