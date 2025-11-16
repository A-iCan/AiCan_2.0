"""
Agent Memory Persistence Layer
=================================

Implements industry best practices from:
- AWS Bedrock AgentCore Memory (two-tier architecture)
- Anthropic Claude Memory Tool (file-based system)
- Google Cloud Agent Engine (context engineering)

Architecture:
    SHORT-TERM MEMORY: Redis (existing Azure Redis) - 8hr TTL
    LONG-TERM MEMORY: Cloud SQL PostgreSQL - permanent storage
    FILE MEMORY: Cloud Storage - checkpoint support

Reference:
    - https://aws.amazon.com/blogs/machine-learning/amazon-bedrock-agentcore-memory-building-context-aware-agents/
    - https://www.anthropic.com/news/context-management
    - https://cloud.google.com/architecture/choose-design-pattern-agentic-ai-system
"""

from __future__ import annotations
import os
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import psycopg2
import psycopg2.extras
from google.cloud import storage, tasks_v2
import redis

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ============================================================================
# DATA MODELS
# ============================================================================

@dataclass
class AgentState:
    """
    Represents the persistent state of an agent
    Pattern: AWS Bedrock long-term memory structure
    """
    agent_id: str
    hypothesis_id: Optional[str]  # e.g., "H61", "H62"
    session_id: str
    phase: str  # H, E, X, V, S, P, R (ADSM phases)
    state_data: Dict[str, Any]  # JSON-serializable state
    created_at: datetime
    updated_at: datetime
    ttl_hours: Optional[int] = None  # Auto-expire after N hours


@dataclass
class AgentMemoryFile:
    """
    File-based memory entry
    Pattern: Anthropic Claude memory tool
    """
    agent_id: str
    file_path: str  # e.g., "H61/preferences.json"
    content: str
    content_type: str  # "json", "text", "markdown"
    created_at: datetime
    version: int  # Checkpoint support


@dataclass
class TaskQueueEntry:
    """
    Persistent task for agent execution
    Pattern: AWS SQS / Google Cloud Tasks
    """
    task_id: str
    agent_id: str
    hypothesis_id: str
    phase: str
    payload: Dict[str, Any]
    scheduled_time: datetime
    max_retries: int = 3
    retry_count: int = 0


# ============================================================================
# SHORT-TERM MEMORY: Redis (Existing Azure Redis)
# ============================================================================

class ShortTermMemory:
    """
    Redis-based short-term memory for agent sessions
    Pattern: AWS Bedrock short-term memory (8hr TTL)
    """

    def __init__(self, redis_url: Optional[str] = None):
        self.redis_url = redis_url or os.getenv("REDIS_URL")
        if not self.redis_url:
            logger.warning("REDIS_URL not set, short-term memory disabled")
            self.client = None
        else:
            self.client = redis.from_url(self.redis_url, decode_responses=True)

    def set_session_state(self, session_id: str, state: Dict[str, Any], ttl_seconds: int = 28800):
        """
        Store session state with 8-hour TTL (default)
        Pattern: AWS Bedrock session memory
        """
        if not self.client:
            return False

        key = f"session:{session_id}:state"
        self.client.setex(key, ttl_seconds, json.dumps(state))
        logger.info(f"Stored session state: {session_id} (TTL: {ttl_seconds}s)")
        return True

    def get_session_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve session state from Redis"""
        if not self.client:
            return None

        key = f"session:{session_id}:state"
        data = self.client.get(key)
        if data:
            return json.loads(data)
        return None

    def delete_session(self, session_id: str):
        """Clear session state from Redis"""
        if not self.client:
            return

        key = f"session:{session_id}:state"
        self.client.delete(key)
        logger.info(f"Deleted session: {session_id}")


# ============================================================================
# LONG-TERM MEMORY: Cloud SQL PostgreSQL
# ============================================================================

class LongTermMemory:
    """
    PostgreSQL-based long-term memory for agent state
    Pattern: AWS Bedrock long-term memory (persistent)
    """

    def __init__(self, db_url: Optional[str] = None):
        self.db_url = db_url or os.getenv("AGENT_DB_URL")
        if not self.db_url:
            raise ValueError("AGENT_DB_URL environment variable required")

        self.conn = psycopg2.connect(self.db_url)
        self._initialize_schema()

    def _initialize_schema(self):
        """
        Create tables for agent state storage
        Pattern: AWS Bedrock memory schema
        """
        with self.conn.cursor() as cur:
            # Agent state table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS agent_states (
                    agent_id TEXT NOT NULL,
                    hypothesis_id TEXT,
                    session_id TEXT NOT NULL,
                    phase TEXT NOT NULL,
                    state_data JSONB NOT NULL,
                    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
                    ttl_expires_at TIMESTAMP,
                    PRIMARY KEY (agent_id, session_id)
                );
                CREATE INDEX IF NOT EXISTS idx_agent_states_hypothesis ON agent_states(hypothesis_id);
                CREATE INDEX IF NOT EXISTS idx_agent_states_phase ON agent_states(phase);
                CREATE INDEX IF NOT EXISTS idx_agent_states_ttl ON agent_states(ttl_expires_at);
            """)

            # Memory extraction table (AWS Bedrock pattern)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS agent_memory_extractions (
                    id SERIAL PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    extraction_type TEXT NOT NULL,  -- 'USER_PREFERENCE', 'FACT', 'BEHAVIOR'
                    extracted_data JSONB NOT NULL,
                    confidence_score FLOAT,
                    source_session_id TEXT,
                    created_at TIMESTAMP NOT NULL DEFAULT NOW()
                );
                CREATE INDEX IF NOT EXISTS idx_memory_agent_id ON agent_memory_extractions(agent_id);
                CREATE INDEX IF NOT EXISTS idx_memory_type ON agent_memory_extractions(extraction_type);
            """)

            self.conn.commit()
            logger.info("Long-term memory schema initialized")

    def save_agent_state(self, state: AgentState) -> bool:
        """
        Persist agent state to PostgreSQL
        Pattern: AWS Bedrock memory persistence
        """
        try:
            with self.conn.cursor() as cur:
                ttl_expires = None
                if state.ttl_hours:
                    ttl_expires = datetime.now() + timedelta(hours=state.ttl_hours)

                cur.execute("""
                    INSERT INTO agent_states (agent_id, hypothesis_id, session_id, phase, state_data, ttl_expires_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (agent_id, session_id)
                    DO UPDATE SET
                        hypothesis_id = EXCLUDED.hypothesis_id,
                        phase = EXCLUDED.phase,
                        state_data = EXCLUDED.state_data,
                        updated_at = NOW(),
                        ttl_expires_at = EXCLUDED.ttl_expires_at
                """, (
                    state.agent_id,
                    state.hypothesis_id,
                    state.session_id,
                    state.phase,
                    json.dumps(state.state_data),
                    ttl_expires
                ))
                self.conn.commit()
                logger.info(f"Saved agent state: {state.agent_id} (session: {state.session_id})")
                return True
        except Exception as e:
            logger.error(f"Failed to save agent state: {e}")
            self.conn.rollback()
            return False

    def get_agent_state(self, agent_id: str, session_id: str) -> Optional[AgentState]:
        """Retrieve agent state from PostgreSQL"""
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT * FROM agent_states
                WHERE agent_id = %s AND session_id = %s
                AND (ttl_expires_at IS NULL OR ttl_expires_at > NOW())
            """, (agent_id, session_id))
            row = cur.fetchone()

            if row:
                return AgentState(
                    agent_id=row['agent_id'],
                    hypothesis_id=row['hypothesis_id'],
                    session_id=row['session_id'],
                    phase=row['phase'],
                    state_data=row['state_data'],
                    created_at=row['created_at'],
                    updated_at=row['updated_at'],
                    ttl_hours=None
                )
        return None

    def extract_memory(self, agent_id: str, extraction_type: str, data: Dict[str, Any],
                      confidence: float = 1.0, source_session: Optional[str] = None) -> bool:
        """
        Extract and store long-term memory
        Pattern: AWS Bedrock memory extraction strategies
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO agent_memory_extractions (agent_id, extraction_type, extracted_data, confidence_score, source_session_id)
                    VALUES (%s, %s, %s, %s, %s)
                """, (agent_id, extraction_type, json.dumps(data), confidence, source_session))
                self.conn.commit()
                logger.info(f"Extracted memory: {agent_id} ({extraction_type})")
                return True
        except Exception as e:
            logger.error(f"Failed to extract memory: {e}")
            self.conn.rollback()
            return False

    def cleanup_expired_states(self) -> int:
        """Remove expired agent states (TTL enforcement)"""
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM agent_states WHERE ttl_expires_at IS NOT NULL AND ttl_expires_at <= NOW()")
            deleted_count = cur.rowcount
            self.conn.commit()
            logger.info(f"Cleaned up {deleted_count} expired agent states")
            return deleted_count


# ============================================================================
# FILE-BASED MEMORY: Cloud Storage
# ============================================================================

class FileMemory:
    """
    Cloud Storage-based file memory for agents
    Pattern: Anthropic Claude memory tool (file-based system)
    """

    def __init__(self, bucket_name: Optional[str] = None):
        self.bucket_name = bucket_name or os.getenv("AGENT_MEMORY_BUCKET")
        if not self.bucket_name:
            logger.warning("AGENT_MEMORY_BUCKET not set, file memory disabled")
            self.client = None
        else:
            self.client = storage.Client()
            self.bucket = self.client.bucket(self.bucket_name)

    def write_file(self, agent_id: str, file_path: str, content: str, content_type: str = "text") -> bool:
        """
        Write memory file to Cloud Storage
        Pattern: Anthropic memory tool CREATE operation
        """
        if not self.client:
            return False

        try:
            blob_path = f"{agent_id}/{file_path}"
            blob = self.bucket.blob(blob_path)

            # Store metadata
            blob.metadata = {
                "agent_id": agent_id,
                "content_type": content_type,
                "created_at": datetime.now().isoformat()
            }

            blob.upload_from_string(content)
            logger.info(f"Wrote memory file: {blob_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to write memory file: {e}")
            return False

    def read_file(self, agent_id: str, file_path: str) -> Optional[str]:
        """
        Read memory file from Cloud Storage
        Pattern: Anthropic memory tool READ operation
        """
        if not self.client:
            return None

        try:
            blob_path = f"{agent_id}/{file_path}"
            blob = self.bucket.blob(blob_path)
            content = blob.download_as_text()
            return content
        except Exception as e:
            logger.error(f"Failed to read memory file: {e}")
            return None

    def delete_file(self, agent_id: str, file_path: str) -> bool:
        """
        Delete memory file from Cloud Storage
        Pattern: Anthropic memory tool DELETE operation
        """
        if not self.client:
            return False

        try:
            blob_path = f"{agent_id}/{file_path}"
            blob = self.bucket.blob(blob_path)
            blob.delete()
            logger.info(f"Deleted memory file: {blob_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete memory file: {e}")
            return False

    def list_files(self, agent_id: str) -> List[str]:
        """List all memory files for an agent"""
        if not self.client:
            return []

        try:
            prefix = f"{agent_id}/"
            blobs = self.bucket.list_blobs(prefix=prefix)
            return [blob.name.replace(prefix, "") for blob in blobs]
        except Exception as e:
            logger.error(f"Failed to list memory files: {e}")
            return []


# ============================================================================
# UNIFIED MEMORY MANAGER
# ============================================================================

class AgentMemoryManager:
    """
    Unified interface for all memory types
    Implements industry best practices from AWS, Anthropic, Google
    """

    def __init__(self, redis_url: Optional[str] = None, db_url: Optional[str] = None,
                 bucket_name: Optional[str] = None):
        self.short_term = ShortTermMemory(redis_url)
        self.long_term = LongTermMemory(db_url)
        self.file_memory = FileMemory(bucket_name)

    def save_state(self, agent_id: str, session_id: str, hypothesis_id: str,
                   phase: str, state_data: Dict[str, Any], persist_long_term: bool = True) -> bool:
        """
        Save agent state to both short-term and long-term memory
        """
        # Short-term (Redis) - 8hr TTL
        self.short_term.set_session_state(session_id, {
            "agent_id": agent_id,
            "hypothesis_id": hypothesis_id,
            "phase": phase,
            "state_data": state_data
        })

        # Long-term (PostgreSQL) - if requested
        if persist_long_term:
            state = AgentState(
                agent_id=agent_id,
                hypothesis_id=hypothesis_id,
                session_id=session_id,
                phase=phase,
                state_data=state_data,
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            return self.long_term.save_agent_state(state)

        return True

    def get_state(self, agent_id: str, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve agent state (short-term first, fallback to long-term)
        """
        # Try short-term memory first (faster)
        state = self.short_term.get_session_state(session_id)
        if state:
            return state

        # Fallback to long-term memory
        long_term_state = self.long_term.get_agent_state(agent_id, session_id)
        if long_term_state:
            return asdict(long_term_state)

        return None


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

if __name__ == "__main__":
    # Example: Initialize memory manager
    manager = AgentMemoryManager()

    # Save agent state
    manager.save_state(
        agent_id="H61-lead-scoring-agent",
        session_id="CC-401",
        hypothesis_id="H61",
        phase="E",
        state_data={
            "experiment_samples": 30,
            "baseline_conversion": 0.12,
            "current_iteration": 5
        }
    )

    # Retrieve state
    state = manager.get_state("H61-lead-scoring-agent", "CC-401")
    print(f"Retrieved state: {state}")

    # Write memory file (Anthropic pattern)
    manager.file_memory.write_file(
        agent_id="H61-lead-scoring-agent",
        file_path="preferences/user_segments.json",
        content=json.dumps({"segment": "enterprise", "priority": "high"}),
        content_type="json"
    )
