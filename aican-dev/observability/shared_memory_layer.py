#!/usr/bin/env python3
"""
Enterprise Shared Memory Layer
Implements persistent state management across agents with Redis/SQLite hybrid approach
Following SOLID principles and enterprise architecture patterns
"""

import asyncio
import hashlib
import json
import logging
import time
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Generic, List, Optional, TypeVar, Union

import aiosqlite

# Type definitions
T = TypeVar("T")
AgentId = str
ContextId = str
SessionId = str


@dataclass
class MemoryEntry:
    """Represents a memory entry in the shared layer"""

    id: str
    agent_id: AgentId
    context_id: ContextId
    session_id: SessionId
    data: Dict[str, Any]
    timestamp: float
    expiry: Optional[float] = None
    priority: int = 0  # Higher priority = longer retention
    access_count: int = 0

    def is_expired(self) -> bool:
        """Check if memory entry has expired"""
        if self.expiry is None:
            return False
        return time.time() > self.expiry

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return asdict(self)


class IMemoryBackend(ABC):
    """Interface for memory backend implementations"""

    @abstractmethod
    async def store(self, entry: MemoryEntry) -> bool:
        """Store a memory entry"""
        pass

    @abstractmethod
    async def retrieve(self, entry_id: str) -> Optional[MemoryEntry]:
        """Retrieve a memory entry by ID"""
        pass

    @abstractmethod
    async def query(
        self,
        agent_id: Optional[AgentId] = None,
        context_id: Optional[ContextId] = None,
        session_id: Optional[SessionId] = None,
    ) -> List[MemoryEntry]:
        """Query memory entries by criteria"""
        pass

    @abstractmethod
    async def delete(self, entry_id: str) -> bool:
        """Delete a memory entry"""
        pass

    @abstractmethod
    async def cleanup_expired(self) -> int:
        """Remove expired entries, return count of removed entries"""
        pass


class SQLiteMemoryBackend(IMemoryBackend):
    """SQLite implementation of memory backend for persistent storage"""

    def __init__(self, db_path: str = "shared_memory.db"):
        self.db_path = db_path
        self._initialized = False
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    async def initialize(self):
        """Initialize the SQLite database schema"""
        if self._initialized:
            return

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_entries (
                    id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    context_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    data TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    expiry REAL,
                    priority INTEGER DEFAULT 0,
                    access_count INTEGER DEFAULT 0,
                    created_at REAL DEFAULT (strftime('%s', 'now'))
                )
            """
            )

            await db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_agent_context
                ON memory_entries(agent_id, context_id)
            """
            )

            await db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_session
                ON memory_entries(session_id)
            """
            )

            await db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_expiry
                ON memory_entries(expiry) WHERE expiry IS NOT NULL
            """
            )

            await db.commit()

        self._initialized = True
        self.logger.info("SQLite memory backend initialized")

    async def store(self, entry: MemoryEntry) -> bool:
        """Store a memory entry in SQLite"""
        if not self._initialized:
            await self.initialize()

        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    """
                    INSERT OR REPLACE INTO memory_entries
                    (id, agent_id, context_id, session_id, data, timestamp, expiry, priority, access_count)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        entry.id,
                        entry.agent_id,
                        entry.context_id,
                        entry.session_id,
                        json.dumps(entry.data),
                        entry.timestamp,
                        entry.expiry,
                        entry.priority,
                        entry.access_count,
                    ),
                )
                await db.commit()

            self.logger.debug(f"Stored memory entry: {entry.id}")
            return True
        except Exception as e:
            self.logger.error(f"Error storing memory entry {entry.id}: {e}")
            return False

    async def retrieve(self, entry_id: str) -> Optional[MemoryEntry]:
        """Retrieve a memory entry by ID"""
        if not self._initialized:
            await self.initialize()

        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Increment access count
                await db.execute(
                    """
                    UPDATE memory_entries
                    SET access_count = access_count + 1
                    WHERE id = ?
                """,
                    (entry_id,),
                )

                cursor = await db.execute(
                    """
                    SELECT id, agent_id, context_id, session_id, data,
                           timestamp, expiry, priority, access_count
                    FROM memory_entries WHERE id = ?
                """,
                    (entry_id,),
                )

                row = await cursor.fetchone()
                await db.commit()

                if row:
                    return MemoryEntry(
                        id=row[0],
                        agent_id=row[1],
                        context_id=row[2],
                        session_id=row[3],
                        data=json.loads(row[4]),
                        timestamp=row[5],
                        expiry=row[6],
                        priority=row[7],
                        access_count=row[8],
                    )
                return None
        except Exception as e:
            self.logger.error(f"Error retrieving memory entry {entry_id}: {e}")
            return None

    async def query(
        self,
        agent_id: Optional[AgentId] = None,
        context_id: Optional[ContextId] = None,
        session_id: Optional[SessionId] = None,
    ) -> List[MemoryEntry]:
        """Query memory entries by criteria"""
        if not self._initialized:
            await self.initialize()

        try:
            conditions = []
            params = []

            if agent_id:
                conditions.append("agent_id = ?")
                params.append(agent_id)

            if context_id:
                conditions.append("context_id = ?")
                params.append(context_id)

            if session_id:
                conditions.append("session_id = ?")
                params.append(session_id)

            where_clause = " AND ".join(conditions) if conditions else "1=1"

            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    f"""
                    SELECT id, agent_id, context_id, session_id, data,
                           timestamp, expiry, priority, access_count
                    FROM memory_entries
                    WHERE {where_clause}
                    ORDER BY priority DESC, timestamp DESC
                """,
                    params,
                )

                rows = await cursor.fetchall()

                entries = []
                for row in rows:
                    entry = MemoryEntry(
                        id=row[0],
                        agent_id=row[1],
                        context_id=row[2],
                        session_id=row[3],
                        data=json.loads(row[4]),
                        timestamp=row[5],
                        expiry=row[6],
                        priority=row[7],
                        access_count=row[8],
                    )

                    # Skip expired entries
                    if not entry.is_expired():
                        entries.append(entry)

                return entries
        except Exception as e:
            self.logger.error(f"Error querying memory entries: {e}")
            return []

    async def delete(self, entry_id: str) -> bool:
        """Delete a memory entry"""
        if not self._initialized:
            await self.initialize()

        try:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    "DELETE FROM memory_entries WHERE id = ?", (entry_id,)
                )
                await db.commit()
                return cursor.rowcount > 0
        except Exception as e:
            self.logger.error(f"Error deleting memory entry {entry_id}: {e}")
            return False

    async def cleanup_expired(self) -> int:
        """Remove expired entries"""
        if not self._initialized:
            await self.initialize()

        try:
            current_time = time.time()
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(
                    """
                    DELETE FROM memory_entries
                    WHERE expiry IS NOT NULL AND expiry < ?
                """,
                    (current_time,),
                )
                await db.commit()

                count = cursor.rowcount
                if count > 0:
                    self.logger.info(f"Cleaned up {count} expired memory entries")
                return count
        except Exception as e:
            self.logger.error(f"Error cleaning up expired entries: {e}")
            return 0


class IMemoryPruner(ABC):
    """Interface for memory pruning strategies"""

    @abstractmethod
    async def should_prune(self, entry: MemoryEntry) -> bool:
        """Determine if an entry should be pruned"""
        pass


class LRUMemoryPruner(IMemoryPruner):
    """Least Recently Used pruning strategy"""

    def __init__(self, max_entries: int = 10000, min_access_threshold: int = 0):
        self.max_entries = max_entries
        self.min_access_threshold = min_access_threshold

    async def should_prune(self, entry: MemoryEntry) -> bool:
        """Prune based on access count and age"""
        if entry.access_count < self.min_access_threshold:
            # Prune low-access entries older than 24 hours
            age_hours = (time.time() - entry.timestamp) / 3600
            return age_hours > 24
        return False


class SharedMemoryLayer:
    """
    Enterprise shared memory layer for multi-agent coordination
    Provides persistent state management with hierarchical context
    """

    def __init__(self, backend: IMemoryBackend, pruner: Optional[IMemoryPruner] = None):
        self.backend = backend
        self.pruner = pruner or LRUMemoryPruner()
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self._cleanup_task: Optional[asyncio.Task] = None

    async def initialize(self):
        """Initialize the shared memory layer"""
        if hasattr(self.backend, "initialize"):
            await self.backend.initialize()

        # Start cleanup task
        self._cleanup_task = asyncio.create_task(self._periodic_cleanup())
        self.logger.info("Shared memory layer initialized")

    async def shutdown(self):
        """Shutdown the memory layer gracefully"""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass

        self.logger.info("Shared memory layer shutdown")

    @asynccontextmanager
    async def context_manager(self):
        """Async context manager for proper lifecycle management"""
        await self.initialize()
        try:
            yield self
        finally:
            await self.shutdown()

    async def store_context(
        self,
        agent_id: AgentId,
        context_id: ContextId,
        session_id: SessionId,
        data: Dict[str, Any],
        ttl_seconds: Optional[int] = None,
        priority: int = 0,
    ) -> str:
        """Store context data for an agent"""
        entry_id = self._generate_entry_id(agent_id, context_id, session_id, data)

        expiry = None
        if ttl_seconds:
            expiry = time.time() + ttl_seconds

        entry = MemoryEntry(
            id=entry_id,
            agent_id=agent_id,
            context_id=context_id,
            session_id=session_id,
            data=data,
            timestamp=time.time(),
            expiry=expiry,
            priority=priority,
        )

        success = await self.backend.store(entry)
        if success:
            self.logger.debug(
                f"Stored context for agent {agent_id}, context {context_id}"
            )
            return entry_id
        else:
            raise RuntimeError(f"Failed to store context for agent {agent_id}")

    async def retrieve_context(self, entry_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve context data by entry ID"""
        entry = await self.backend.retrieve(entry_id)
        if entry and not entry.is_expired():
            return entry.data
        return None

    async def get_agent_context(
        self,
        agent_id: AgentId,
        context_id: Optional[ContextId] = None,
        session_id: Optional[SessionId] = None,
    ) -> List[Dict[str, Any]]:
        """Get all context data for an agent"""
        entries = await self.backend.query(
            agent_id=agent_id, context_id=context_id, session_id=session_id
        )
        return [entry.data for entry in entries if not entry.is_expired()]

    async def share_context(
        self,
        source_agent: AgentId,
        target_agent: AgentId,
        context_id: ContextId,
        session_id: SessionId,
        data_filter: Optional[callable] = None,
    ) -> bool:
        """Share context between agents"""
        source_entries = await self.backend.query(
            agent_id=source_agent, context_id=context_id, session_id=session_id
        )

        shared_count = 0
        for entry in source_entries:
            if entry.is_expired():
                continue

            shared_data = entry.data
            if data_filter:
                shared_data = data_filter(shared_data)
                if not shared_data:
                    continue

            # Create new entry for target agent
            shared_entry_id = await self.store_context(
                agent_id=target_agent,
                context_id=f"shared_{context_id}",
                session_id=session_id,
                data=shared_data,
                priority=entry.priority,
            )

            if shared_entry_id:
                shared_count += 1

        self.logger.info(
            f"Shared {shared_count} context entries from {source_agent} to {target_agent}"
        )
        return shared_count > 0

    async def get_collaboration_history(
        self, session_id: SessionId
    ) -> List[Dict[str, Any]]:
        """Get collaboration history for a session"""
        entries = await self.backend.query(session_id=session_id)

        history = []
        for entry in entries:
            if not entry.is_expired():
                history.append(
                    {
                        "agent_id": entry.agent_id,
                        "context_id": entry.context_id,
                        "timestamp": entry.timestamp,
                        "data": entry.data,
                    }
                )

        return sorted(history, key=lambda x: x["timestamp"])

    def _generate_entry_id(
        self,
        agent_id: AgentId,
        context_id: ContextId,
        session_id: SessionId,
        data: Dict[str, Any],
    ) -> str:
        """Generate a unique entry ID"""
        content = (
            f"{agent_id}:{context_id}:{session_id}:{json.dumps(data, sort_keys=True)}"
        )
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    async def _periodic_cleanup(self):
        """Periodic cleanup of expired and pruned entries"""
        while True:
            try:
                await asyncio.sleep(300)  # Run every 5 minutes

                # Cleanup expired entries
                expired_count = await self.backend.cleanup_expired()

                # Run custom pruning logic
                if self.pruner:
                    entries = await self.backend.query()
                    pruned_count = 0

                    for entry in entries:
                        if await self.pruner.should_prune(entry):
                            if await self.backend.delete(entry.id):
                                pruned_count += 1

                    if pruned_count > 0:
                        self.logger.info(
                            f"Pruned {pruned_count} entries based on pruning strategy"
                        )

            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in periodic cleanup: {e}")


# Factory for creating shared memory layer instances
class SharedMemoryFactory:
    """Factory for creating shared memory layer instances"""

    @staticmethod
    def create_sqlite_backend(db_path: str = "shared_memory.db") -> SharedMemoryLayer:
        """Create shared memory layer with SQLite backend"""
        backend = SQLiteMemoryBackend(db_path)
        pruner = LRUMemoryPruner(max_entries=10000, min_access_threshold=1)
        return SharedMemoryLayer(backend, pruner)

    @staticmethod
    def create_hybrid_backend(db_path: str = "shared_memory.db") -> SharedMemoryLayer:
        """Create shared memory layer with hybrid backend (future Redis + SQLite)"""
        # For now, return SQLite backend - Redis integration can be added later
        return SharedMemoryFactory.create_sqlite_backend(db_path)


if __name__ == "__main__":

    async def demo():
        """Demonstration of shared memory layer"""
        async with SharedMemoryFactory.create_sqlite_backend().context_manager() as memory:
            # Store some context
            entry_id = await memory.store_context(
                agent_id="planner_agent",
                context_id="task_planning",
                session_id="session_123",
                data={
                    "task": "build_app",
                    "status": "planning",
                    "requirements": ["feature_a", "feature_b"],
                },
                ttl_seconds=3600,
                priority=5,
            )

            # Retrieve context
            context = await memory.retrieve_context(entry_id)
            print(f"Retrieved context: {context}")

            # Share context with another agent
            await memory.share_context(
                source_agent="planner_agent",
                target_agent="builder_agent",
                context_id="task_planning",
                session_id="session_123",
            )

            # Get collaboration history
            history = await memory.get_collaboration_history("session_123")
            print(f"Collaboration history: {len(history)} entries")

    asyncio.run(demo())
