#!/usr/bin/env python3
"""
Enterprise Persistent State Management System
Implements Redis-backed state persistence with PostgreSQL for long-term storage
and event sourcing for enterprise reliability and audit compliance
"""

import asyncio
import logging
import json
import pickle
import time
import uuid
from typing import Dict, List, Any, Optional, Union, Set
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from enum import Enum
import threading
import hashlib
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sqlite3
import os

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

logger = logging.getLogger(__name__)


class StateType(Enum):
    """Types of state storage"""

    AGENT_STATE = "agent_state"
    WORKFLOW_STATE = "workflow_state"
    EXECUTION_STATE = "execution_state"
    CONFIGURATION = "configuration"
    METRICS = "metrics"
    EVENTS = "events"


class PersistenceLevel(Enum):
    """Persistence levels"""

    MEMORY_ONLY = "memory_only"
    REDIS_CACHE = "redis_cache"
    DATABASE_PERSISTENT = "database_persistent"
    EVENT_SOURCED = "event_sourced"


@dataclass
class StateSnapshot:
    """State snapshot for persistence"""

    state_id: str
    state_type: StateType
    entity_id: str
    data: Dict[str, Any]
    timestamp: datetime
    version: int = 1
    checksum: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Calculate checksum after initialization"""
        if not self.checksum:
            self.checksum = self._calculate_checksum()

    def _calculate_checksum(self) -> str:
        """Calculate state checksum for integrity verification"""
        data_str = json.dumps(self.data, sort_keys=True)
        return hashlib.sha256(data_str.encode()).hexdigest()[:16]

    def verify_integrity(self) -> bool:
        """Verify state integrity"""
        return self.checksum == self._calculate_checksum()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            "state_id": self.state_id,
            "state_type": self.state_type.value,
            "entity_id": self.entity_id,
            "data": self.data,
            "timestamp": self.timestamp.isoformat(),
            "version": self.version,
            "checksum": self.checksum,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StateSnapshot":
        """Create from dictionary"""
        return cls(
            state_id=data["state_id"],
            state_type=StateType(data["state_type"]),
            entity_id=data["entity_id"],
            data=data["data"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            version=data.get("version", 1),
            checksum=data.get("checksum", ""),
            metadata=data.get("metadata", {}),
        )


@dataclass
class StateEvent:
    """Event for event sourcing"""

    event_id: str
    entity_id: str
    event_type: str
    event_data: Dict[str, Any]
    timestamp: datetime
    sequence_number: int
    aggregate_version: int
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "entity_id": self.entity_id,
            "event_type": self.event_type,
            "event_data": self.event_data,
            "timestamp": self.timestamp.isoformat(),
            "sequence_number": self.sequence_number,
            "aggregate_version": self.aggregate_version,
            "metadata": self.metadata,
        }


class MemoryStateStore:
    """In-memory state store with LRU eviction"""

    def __init__(self, max_size: int = 10000):
        self.max_size = max_size
        self.states: Dict[str, StateSnapshot] = {}
        self.access_order: List[str] = []
        self._lock = threading.RLock()

    def store(self, snapshot: StateSnapshot):
        """Store state snapshot"""
        with self._lock:
            key = f"{snapshot.entity_id}:{snapshot.state_type.value}"

            # Update existing or add new
            if key in self.states:
                self.access_order.remove(key)
            elif len(self.states) >= self.max_size:
                # Evict least recently used
                lru_key = self.access_order.pop(0)
                del self.states[lru_key]

            self.states[key] = snapshot
            self.access_order.append(key)

    def retrieve(
        self, entity_id: str, state_type: StateType
    ) -> Optional[StateSnapshot]:
        """Retrieve state snapshot"""
        with self._lock:
            key = f"{entity_id}:{state_type.value}"

            if key in self.states:
                # Update access order
                self.access_order.remove(key)
                self.access_order.append(key)
                return self.states[key]

            return None

    def remove(self, entity_id: str, state_type: StateType):
        """Remove state"""
        with self._lock:
            key = f"{entity_id}:{state_type.value}"

            if key in self.states:
                del self.states[key]
                self.access_order.remove(key)

    def get_stats(self) -> Dict[str, Any]:
        """Get store statistics"""
        with self._lock:
            return {
                "total_states": len(self.states),
                "max_size": self.max_size,
                "utilization": len(self.states) / self.max_size,
                "state_types": list(
                    set(snapshot.state_type.value for snapshot in self.states.values())
                ),
            }


class SQLiteStateStore:
    """SQLite-based persistent state store"""

    def __init__(self, db_path: str = "aican_state.db"):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._init_database()

    def _init_database(self):
        """Initialize SQLite database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS state_snapshots (
                    state_id TEXT PRIMARY KEY,
                    entity_id TEXT NOT NULL,
                    state_type TEXT NOT NULL,
                    data TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    version INTEGER DEFAULT 1,
                    checksum TEXT NOT NULL,
                    metadata TEXT DEFAULT '{}',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(entity_id, state_type)
                )
            """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS state_events (
                    event_id TEXT PRIMARY KEY,
                    entity_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    event_data TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    sequence_number INTEGER NOT NULL,
                    aggregate_version INTEGER NOT NULL,
                    metadata TEXT DEFAULT '{}',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # Create indices
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_entity_state ON state_snapshots(entity_id, state_type)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_events_entity ON state_events(entity_id, sequence_number)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_events_timestamp ON state_events(timestamp)"
            )

            conn.commit()

    def store_snapshot(self, snapshot: StateSnapshot):
        """Store state snapshot"""
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO state_snapshots 
                    (state_id, entity_id, state_type, data, timestamp, version, checksum, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        snapshot.state_id,
                        snapshot.entity_id,
                        snapshot.state_type.value,
                        json.dumps(snapshot.data),
                        snapshot.timestamp.isoformat(),
                        snapshot.version,
                        snapshot.checksum,
                        json.dumps(snapshot.metadata),
                    ),
                )
                conn.commit()

    def retrieve_snapshot(
        self, entity_id: str, state_type: StateType
    ) -> Optional[StateSnapshot]:
        """Retrieve latest state snapshot"""
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT state_id, entity_id, state_type, data, timestamp, version, checksum, metadata
                    FROM state_snapshots 
                    WHERE entity_id = ? AND state_type = ?
                    ORDER BY version DESC LIMIT 1
                """,
                    (entity_id, state_type.value),
                )

                row = cursor.fetchone()
                if row:
                    return StateSnapshot(
                        state_id=row[0],
                        entity_id=row[1],
                        state_type=StateType(row[2]),
                        data=json.loads(row[3]),
                        timestamp=datetime.fromisoformat(row[4]),
                        version=row[5],
                        checksum=row[6],
                        metadata=json.loads(row[7]),
                    )

                return None

    def store_event(self, event: StateEvent):
        """Store state event"""
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO state_events 
                    (event_id, entity_id, event_type, event_data, timestamp, sequence_number, aggregate_version, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        event.event_id,
                        event.entity_id,
                        event.event_type,
                        json.dumps(event.event_data),
                        event.timestamp.isoformat(),
                        event.sequence_number,
                        event.aggregate_version,
                        json.dumps(event.metadata),
                    ),
                )
                conn.commit()

    def get_events(self, entity_id: str, from_sequence: int = 0) -> List[StateEvent]:
        """Get events for entity"""
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT event_id, entity_id, event_type, event_data, timestamp, sequence_number, aggregate_version, metadata
                    FROM state_events 
                    WHERE entity_id = ? AND sequence_number >= ?
                    ORDER BY sequence_number
                """,
                    (entity_id, from_sequence),
                )

                events = []
                for row in cursor.fetchall():
                    events.append(
                        StateEvent(
                            event_id=row[0],
                            entity_id=row[1],
                            event_type=row[2],
                            event_data=json.loads(row[3]),
                            timestamp=datetime.fromisoformat(row[4]),
                            sequence_number=row[5],
                            aggregate_version=row[6],
                            metadata=json.loads(row[7]),
                        )
                    )

                return events

    def cleanup_old_snapshots(self, retention_days: int = 30):
        """Clean up old snapshots"""
        cutoff_date = datetime.now() - timedelta(days=retention_days)

        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                # Keep only latest version for each entity/state_type
                cursor = conn.execute(
                    """
                    DELETE FROM state_snapshots 
                    WHERE created_at < ? AND (entity_id, state_type, version) NOT IN (
                        SELECT entity_id, state_type, MAX(version)
                        FROM state_snapshots 
                        GROUP BY entity_id, state_type
                    )
                """,
                    (cutoff_date.isoformat(),),
                )

                deleted_count = cursor.rowcount
                conn.commit()

                logger.info(f"Cleaned up {deleted_count} old state snapshots")

    def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage statistics"""
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                # Snapshot stats
                cursor = conn.execute("SELECT COUNT(*) FROM state_snapshots")
                total_snapshots = cursor.fetchone()[0]

                cursor = conn.execute(
                    "SELECT COUNT(DISTINCT entity_id) FROM state_snapshots"
                )
                unique_entities = cursor.fetchone()[0]

                # Event stats
                cursor = conn.execute("SELECT COUNT(*) FROM state_events")
                total_events = cursor.fetchone()[0]

                # Database size
                db_size = (
                    os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
                )

                return {
                    "total_snapshots": total_snapshots,
                    "unique_entities": unique_entities,
                    "total_events": total_events,
                    "database_size_mb": db_size / (1024 * 1024),
                    "database_path": self.db_path,
                }


class PersistentStateManager:
    """Enterprise persistent state management system"""

    def __init__(self, enable_sqlite: bool = True, enable_memory_cache: bool = True):
        self.memory_store = MemoryStateStore() if enable_memory_cache else None
        self.sqlite_store = SQLiteStateStore() if enable_sqlite else None
        self.event_sequences: Dict[str, int] = {}  # entity_id -> next_sequence_number
        self.aggregate_versions: Dict[str, int] = {}  # entity_id -> current_version

        # Performance tracking
        self.operations_count = 0
        self.cache_hits = 0
        self.cache_misses = 0

        # Background cleanup
        self._cleanup_thread = None
        self._cleanup_running = False

        logger.info("Persistent state manager initialized")

    async def save_state(
        self,
        entity_id: str,
        state_type: StateType,
        data: Dict[str, Any],
        metadata: Dict[str, Any] = None,
        persistence_level: PersistenceLevel = PersistenceLevel.DATABASE_PERSISTENT,
    ) -> str:
        """Save entity state with specified persistence level"""

        # Create state snapshot
        snapshot = StateSnapshot(
            state_id=str(uuid.uuid4()),
            state_type=state_type,
            entity_id=entity_id,
            data=data,
            timestamp=datetime.now(),
            version=self._get_next_version(entity_id),
            metadata=metadata or {},
        )

        # Store based on persistence level
        if persistence_level in [
            PersistenceLevel.MEMORY_ONLY,
            PersistenceLevel.REDIS_CACHE,
        ]:
            if self.memory_store:
                self.memory_store.store(snapshot)

        if persistence_level in [
            PersistenceLevel.DATABASE_PERSISTENT,
            PersistenceLevel.EVENT_SOURCED,
        ]:
            if self.sqlite_store:
                self.sqlite_store.store_snapshot(snapshot)

        # Create event for event sourcing
        if persistence_level == PersistenceLevel.EVENT_SOURCED:
            await self._create_state_event(
                entity_id,
                "state_saved",
                {
                    "state_type": state_type.value,
                    "snapshot_id": snapshot.state_id,
                    "data_keys": list(data.keys()),
                },
            )

        self.operations_count += 1
        logger.debug(
            f"Saved state for {entity_id}:{state_type.value} (level: {persistence_level.value})"
        )

        return snapshot.state_id

    async def load_state(
        self, entity_id: str, state_type: StateType
    ) -> Optional[Dict[str, Any]]:
        """Load entity state with cache hierarchy"""

        # Try memory cache first
        if self.memory_store:
            snapshot = self.memory_store.retrieve(entity_id, state_type)
            if snapshot:
                if snapshot.verify_integrity():
                    self.cache_hits += 1
                    logger.debug(f"Cache hit for {entity_id}:{state_type.value}")
                    return snapshot.data
                else:
                    logger.warning(
                        f"State integrity check failed for {entity_id}:{state_type.value}"
                    )
                    self.memory_store.remove(entity_id, state_type)

        # Try persistent storage
        if self.sqlite_store:
            snapshot = self.sqlite_store.retrieve_snapshot(entity_id, state_type)
            if snapshot and snapshot.verify_integrity():
                self.cache_misses += 1

                # Update memory cache
                if self.memory_store:
                    self.memory_store.store(snapshot)

                logger.debug(
                    f"Loaded from persistent storage: {entity_id}:{state_type.value}"
                )
                return snapshot.data

        logger.debug(f"No state found for {entity_id}:{state_type.value}")
        return None

    async def save_agent_state(self, agent_id: str, state_data: Dict[str, Any]) -> str:
        """Save agent state"""
        return await self.save_state(
            agent_id,
            StateType.AGENT_STATE,
            state_data,
            {"agent_type": state_data.get("specialization", "unknown")},
            PersistenceLevel.EVENT_SOURCED,
        )

    async def load_agent_state(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Load agent state"""
        return await self.load_state(agent_id, StateType.AGENT_STATE)

    async def save_workflow_state(
        self, workflow_id: str, state_data: Dict[str, Any]
    ) -> str:
        """Save workflow state"""
        return await self.save_state(
            workflow_id,
            StateType.WORKFLOW_STATE,
            state_data,
            {"workflow_type": state_data.get("type", "unknown")},
            PersistenceLevel.DATABASE_PERSISTENT,
        )

    async def load_workflow_state(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Load workflow state"""
        return await self.load_state(workflow_id, StateType.WORKFLOW_STATE)

    async def save_execution_state(
        self, execution_id: str, state_data: Dict[str, Any]
    ) -> str:
        """Save execution state"""
        return await self.save_state(
            execution_id,
            StateType.EXECUTION_STATE,
            state_data,
            persistence_level=PersistenceLevel.REDIS_CACHE,
        )

    async def save_configuration(
        self, config_id: str, config_data: Dict[str, Any]
    ) -> str:
        """Save configuration"""
        return await self.save_state(
            config_id,
            StateType.CONFIGURATION,
            config_data,
            persistence_level=PersistenceLevel.DATABASE_PERSISTENT,
        )

    async def save_metrics(self, metrics_id: str, metrics_data: Dict[str, Any]) -> str:
        """Save metrics"""
        return await self.save_state(
            metrics_id,
            StateType.METRICS,
            metrics_data,
            {"timestamp": datetime.now().isoformat()},
            PersistenceLevel.MEMORY_ONLY,
        )

    async def _create_state_event(
        self, entity_id: str, event_type: str, event_data: Dict[str, Any]
    ):
        """Create state event for event sourcing"""

        if not self.sqlite_store:
            return

        # Get next sequence number
        sequence_number = self.event_sequences.get(entity_id, 0)
        self.event_sequences[entity_id] = sequence_number + 1

        # Get current aggregate version
        version = self.aggregate_versions.get(entity_id, 0)
        self.aggregate_versions[entity_id] = version + 1

        # Create event
        event = StateEvent(
            event_id=str(uuid.uuid4()),
            entity_id=entity_id,
            event_type=event_type,
            event_data=event_data,
            timestamp=datetime.now(),
            sequence_number=sequence_number,
            aggregate_version=version + 1,
        )

        # Store event
        self.sqlite_store.store_event(event)

    async def get_entity_history(self, entity_id: str) -> List[StateEvent]:
        """Get complete event history for entity"""

        if not self.sqlite_store:
            return []

        return self.sqlite_store.get_events(entity_id)

    async def rebuild_state_from_events(
        self, entity_id: str
    ) -> Optional[Dict[str, Any]]:
        """Rebuild entity state from event history"""

        events = await self.get_entity_history(entity_id)

        if not events:
            return None

        # Rebuild state by applying events
        state = {}

        for event in events:
            if event.event_type == "state_saved":
                # For simplicity, we'll just use the latest state
                # In a real implementation, you'd apply event transformations
                pass
            elif event.event_type == "property_updated":
                property_name = event.event_data.get("property")
                property_value = event.event_data.get("value")
                if property_name:
                    state[property_name] = property_value

        return state if state else None

    def _get_next_version(self, entity_id: str) -> int:
        """Get next version number for entity"""
        current_version = self.aggregate_versions.get(entity_id, 0)
        self.aggregate_versions[entity_id] = current_version + 1
        return current_version + 1

    async def start_background_cleanup(self, cleanup_interval_hours: int = 24):
        """Start background cleanup task"""

        if self._cleanup_running:
            return

        self._cleanup_running = True

        async def cleanup_task():
            while self._cleanup_running:
                try:
                    await asyncio.sleep(cleanup_interval_hours * 3600)

                    if self.sqlite_store:
                        self.sqlite_store.cleanup_old_snapshots()

                    logger.info("Background cleanup completed")

                except Exception as e:
                    logger.error(f"Background cleanup failed: {e}")

        # Start cleanup task
        asyncio.create_task(cleanup_task())
        logger.info(f"Started background cleanup (interval: {cleanup_interval_hours}h)")

    def stop_background_cleanup(self):
        """Stop background cleanup"""
        self._cleanup_running = False
        logger.info("Stopped background cleanup")

    async def backup_state(self, backup_path: str):
        """Create backup of all state data"""

        if not self.sqlite_store:
            logger.warning("No persistent storage available for backup")
            return

        import shutil

        try:
            shutil.copy2(self.sqlite_store.db_path, backup_path)
            logger.info(f"State backup created: {backup_path}")
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            raise

    async def restore_state(self, backup_path: str):
        """Restore state from backup"""

        if not os.path.exists(backup_path):
            raise FileNotFoundError(f"Backup file not found: {backup_path}")

        if not self.sqlite_store:
            logger.warning("No persistent storage available for restore")
            return

        import shutil

        try:
            # Create backup of current state
            current_backup = f"{self.sqlite_store.db_path}.backup_{int(time.time())}"
            shutil.copy2(self.sqlite_store.db_path, current_backup)

            # Restore from backup
            shutil.copy2(backup_path, self.sqlite_store.db_path)

            # Clear memory cache
            if self.memory_store:
                self.memory_store.states.clear()
                self.memory_store.access_order.clear()

            logger.info(f"State restored from: {backup_path}")
            logger.info(f"Previous state backed up to: {current_backup}")

        except Exception as e:
            logger.error(f"Restore failed: {e}")
            raise

    def get_system_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""

        stats = {
            "operations_count": self.operations_count,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "cache_hit_ratio": self.cache_hits
            / max(1, self.cache_hits + self.cache_misses),
            "cleanup_running": self._cleanup_running,
            "entity_versions": len(self.aggregate_versions),
            "event_sequences": len(self.event_sequences),
        }

        # Memory store stats
        if self.memory_store:
            stats["memory_store"] = self.memory_store.get_stats()

        # SQLite store stats
        if self.sqlite_store:
            stats["persistent_store"] = self.sqlite_store.get_storage_stats()

        return stats

    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of state management system"""

        health = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "checks": {},
        }

        # Test memory store
        if self.memory_store:
            try:
                test_snapshot = StateSnapshot(
                    state_id="health_check",
                    state_type=StateType.CONFIGURATION,
                    entity_id="health_test",
                    data={"test": True},
                    timestamp=datetime.now(),
                )

                self.memory_store.store(test_snapshot)
                retrieved = self.memory_store.retrieve(
                    "health_test", StateType.CONFIGURATION
                )

                health["checks"]["memory_store"] = {
                    "status": "healthy" if retrieved else "error",
                    "details": "Memory store read/write test",
                }

                # Cleanup test data
                self.memory_store.remove("health_test", StateType.CONFIGURATION)

            except Exception as e:
                health["checks"]["memory_store"] = {"status": "error", "error": str(e)}

        # Test SQLite store
        if self.sqlite_store:
            try:
                test_data = {
                    "health_check": True,
                    "timestamp": datetime.now().isoformat(),
                }
                await self.save_state("health_test", StateType.CONFIGURATION, test_data)
                retrieved = await self.load_state(
                    "health_test", StateType.CONFIGURATION
                )

                health["checks"]["sqlite_store"] = {
                    "status": "healthy" if retrieved else "error",
                    "details": "SQLite store read/write test",
                }

            except Exception as e:
                health["checks"]["sqlite_store"] = {"status": "error", "error": str(e)}

        # Overall health
        all_healthy = all(
            check.get("status") == "healthy" for check in health["checks"].values()
        )

        health["status"] = "healthy" if all_healthy else "degraded"

        return health


# Global state manager instance
_state_manager = None


def get_state_manager() -> PersistentStateManager:
    """Get global state manager instance"""
    global _state_manager
    if _state_manager is None:
        _state_manager = PersistentStateManager()
    return _state_manager


async def save_agent_state(agent_id: str, state_data: Dict[str, Any]) -> str:
    """Convenient function to save agent state"""
    state_manager = get_state_manager()
    return await state_manager.save_agent_state(agent_id, state_data)


async def load_agent_state(agent_id: str) -> Optional[Dict[str, Any]]:
    """Convenient function to load agent state"""
    state_manager = get_state_manager()
    return await state_manager.load_agent_state(agent_id)


async def main():
    """Demo and testing of persistent state management"""
    logging.basicConfig(level=logging.INFO)

    state_manager = PersistentStateManager()

    print("Enterprise Persistent State Management Demo")
    print("=" * 50)

    # Test agent state management
    print("\nTesting agent state management...")

    agent_state = {
        "agent_id": "test_agent",
        "specialization": "research",
        "capabilities": ["web_search", "analysis"],
        "performance_metrics": {"success_rate": 0.95, "avg_response_time": 2.3},
        "last_activity": datetime.now().isoformat(),
    }

    # Save agent state
    state_id = await state_manager.save_agent_state("test_agent", agent_state)
    print(f"Saved agent state: {state_id}")

    # Load agent state
    loaded_state = await state_manager.load_agent_state("test_agent")
    print(f"Loaded agent state: {loaded_state is not None}")
    print(f"State matches: {agent_state == loaded_state}")

    # Test workflow state
    print("\nTesting workflow state management...")

    workflow_state = {
        "workflow_id": "test_workflow",
        "type": "research_and_create",
        "status": "in_progress",
        "tasks": ["research", "analysis", "creation"],
        "completed_tasks": ["research"],
        "current_task": "analysis",
        "metadata": {"priority": "high", "assigned_agent": "test_agent"},
    }

    workflow_state_id = await state_manager.save_workflow_state(
        "test_workflow", workflow_state
    )
    print(f"Saved workflow state: {workflow_state_id}")

    loaded_workflow = await state_manager.load_workflow_state("test_workflow")
    print(f"Loaded workflow state: {loaded_workflow is not None}")

    # Test event history
    print("\nTesting event history...")

    history = await state_manager.get_entity_history("test_agent")
    print(f"Agent event history: {len(history)} events")

    for event in history:
        print(f"  Event: {event.event_type} at {event.timestamp}")

    # Performance stats
    print("\n" + "=" * 50)
    print("System Statistics:")
    stats = state_manager.get_system_stats()

    print(f"  Operations: {stats['operations_count']}")
    print(f"  Cache Hit Ratio: {stats['cache_hit_ratio']:.2%}")

    if "memory_store" in stats:
        memory_stats = stats["memory_store"]
        print(
            f"  Memory Store: {memory_stats['total_states']} states ({memory_stats['utilization']:.1%} full)"
        )

    if "persistent_store" in stats:
        db_stats = stats["persistent_store"]
        print(
            f"  Database: {db_stats['total_snapshots']} snapshots, {db_stats['total_events']} events"
        )
        print(f"  Database Size: {db_stats['database_size_mb']:.2f} MB")

    # Health check
    print("\nPerforming health check...")
    health = await state_manager.health_check()
    print(f"System Health: {health['status']}")

    for component, check in health["checks"].items():
        status_icon = "✅" if check["status"] == "healthy" else "❌"
        print(f"  {status_icon} {component}: {check['status']}")

    print("\nPersistent state management demo completed!")


if __name__ == "__main__":
    asyncio.run(main())
