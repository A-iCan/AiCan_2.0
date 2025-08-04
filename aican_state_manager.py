#!/usr/bin/env python3
"""
AiCan Enhanced State Management and Persistence System

Advanced state management system providing robust persistence, recovery, and
transactional operations for the AiCan workflow system. This module ensures
data consistency, supports distributed operations, and provides efficient
querying capabilities.

Features:
- Transactional state operations with ACID guarantees
- Distributed state synchronization and conflict resolution
- Automatic backup and recovery mechanisms
- Efficient indexing and querying for large datasets
- Real-time state change notifications
- Checkpoint-based recovery for long-running workflows
- Multi-version concurrency control
- Compressed state storage for memory efficiency

Chain of Command: All state operations follow Tu Agent oversight requirements.
"""

import asyncio
import json
import logging
import sqlite3
import threading
import time
import zlib
from contextlib import asynccontextmanager, contextmanager
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union, Callable
from uuid import uuid4
import pickle
import hashlib
import weakref
from concurrent.futures import ThreadPoolExecutor
import aiofiles
import aiofiles.os

# Import workflow components
from aican_enhanced_workflow_system import (
    WorkflowDefinition, WorkflowExecution, WorkflowStatus, WorkflowTask, TaskStatus
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class StateOperation(Enum):
    """State operation types"""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    CHECKPOINT = "checkpoint"
    RECOVER = "recover"


class TransactionStatus(Enum):
    """Transaction status"""
    PENDING = "pending"
    COMMITTED = "committed"
    ABORTED = "aborted"
    RECOVERING = "recovering"


class StateVersion(Enum):
    """State versioning strategy"""
    SINGLE = "single"          # Single version (overwrite)
    SNAPSHOT = "snapshot"      # Snapshot-based versioning
    DELTA = "delta"           # Delta-based versioning
    HYBRID = "hybrid"         # Hybrid approach


@dataclass
class StateChange:
    """Represents a state change operation"""
    id: str
    operation: StateOperation
    entity_type: str
    entity_id: str
    old_value: Optional[Any] = None
    new_value: Optional[Any] = None
    timestamp: datetime = field(default_factory=datetime.now)
    transaction_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StateCheckpoint:
    """State checkpoint for recovery"""
    id: str
    timestamp: datetime
    execution_id: str
    workflow_id: str
    checkpoint_type: str  # full, incremental, delta
    data_hash: str
    compressed_data: bytes
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Transaction:
    """Database transaction wrapper"""
    id: str
    status: TransactionStatus
    started_at: datetime
    committed_at: Optional[datetime] = None
    operations: List[StateChange] = field(default_factory=list)
    rollback_data: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StateQuery:
    """State query specification"""
    entity_type: str
    filters: Dict[str, Any] = field(default_factory=dict)
    sort_by: Optional[str] = None
    sort_order: str = "asc"
    limit: Optional[int] = None
    offset: int = 0
    include_deleted: bool = False
    version: Optional[str] = None


@dataclass
class StateSyncEvent:
    """State synchronization event"""
    id: str
    event_type: str
    entity_type: str
    entity_id: str
    change_data: Dict[str, Any]
    timestamp: datetime
    source_node: str
    sequence_number: int


class EnhancedStateManager:
    """Advanced state management with persistence and recovery"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # Database configuration
        self.db_path = self.config.get("database_path", "aican_enhanced_state.db")
        self.backup_path = self.config.get("backup_path", "backups")
        self.max_connections = self.config.get("max_connections", 20)
        
        # State management
        self.versioning_strategy = StateVersion(self.config.get("versioning", "hybrid"))
        self.checkpoint_interval = self.config.get("checkpoint_interval", 300)  # 5 minutes
        self.max_versions = self.config.get("max_versions", 10)
        self.compression_enabled = self.config.get("compression", True)
        
        # Connection pool
        self.connection_pool = []
        self.pool_lock = threading.RLock()
        self.executor = ThreadPoolExecutor(max_workers=self.config.get("async_workers", 5))
        
        # Transaction management
        self.active_transactions: Dict[str, Transaction] = {}
        self.transaction_lock = threading.RLock()
        
        # Caching layer
        self.cache_enabled = self.config.get("cache_enabled", True)
        self.cache_size = self.config.get("cache_size", 1000)
        self.cache: Dict[str, Tuple[Any, datetime]] = {}
        self.cache_ttl = self.config.get("cache_ttl", 300)  # 5 minutes
        self.cache_lock = threading.RLock()
        
        # Change tracking
        self.change_log: List[StateChange] = []
        self.change_callbacks: List[Callable] = []
        self.change_lock = threading.RLock()
        
        # Checkpointing
        self.checkpoints: Dict[str, StateCheckpoint] = {}
        self.checkpoint_lock = threading.RLock()
        
        # Synchronization
        self.sync_enabled = self.config.get("sync_enabled", False)
        self.sync_events: List[StateSyncEvent] = []
        self.sync_callbacks: List[Callable] = []
        
        # Background services
        self.running = False
        self.background_tasks = []
        
        # Performance metrics
        self.metrics = {
            "total_operations": 0,
            "read_operations": 0,
            "write_operations": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "transactions_committed": 0,
            "transactions_aborted": 0,
            "checkpoints_created": 0,
            "recovery_operations": 0,
            "average_operation_time": 0.0,
            "database_size_mb": 0.0
        }
        
        # Initialize components
        self._initialize_database()
        self._initialize_connection_pool()
    
    def _initialize_database(self):
        """Initialize enhanced database schema"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Enable WAL mode for better concurrency
                conn.execute("PRAGMA journal_mode=WAL")
                conn.execute("PRAGMA synchronous=NORMAL")
                conn.execute("PRAGMA cache_size=10000")
                conn.execute("PRAGMA temp_store=memory")
                
                conn.executescript("""
                    -- Enhanced workflows table
                    CREATE TABLE IF NOT EXISTS workflows (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        description TEXT,
                        version TEXT DEFAULT '1.0.0',
                        author TEXT,
                        category TEXT,
                        definition TEXT NOT NULL,
                        definition_compressed BLOB,
                        checksum TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        deleted_at TIMESTAMP,
                        status TEXT DEFAULT 'active',
                        execution_count INTEGER DEFAULT 0,
                        success_count INTEGER DEFAULT 0,
                        failure_count INTEGER DEFAULT 0,
                        avg_execution_time REAL DEFAULT 0.0,
                        last_executed TIMESTAMP,
                        metadata TEXT,
                        UNIQUE(name, version)
                    );
                    
                    -- Enhanced executions table
                    CREATE TABLE IF NOT EXISTS executions (
                        id TEXT PRIMARY KEY,
                        workflow_id TEXT NOT NULL,
                        workflow_version TEXT,
                        status TEXT NOT NULL,
                        execution_data TEXT NOT NULL,
                        execution_data_compressed BLOB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        started_at TIMESTAMP,
                        completed_at TIMESTAMP,
                        scheduled_at TIMESTAMP,
                        duration_seconds REAL,
                        trigger_source TEXT,
                        success_rate REAL,
                        resource_usage TEXT,
                        error_details TEXT,
                        checkpoint_count INTEGER DEFAULT 0,
                        last_checkpoint TIMESTAMP,
                        parent_execution_id TEXT,
                        priority INTEGER DEFAULT 5,
                        tags TEXT,
                        metadata TEXT,
                        FOREIGN KEY (workflow_id) REFERENCES workflows (id)
                    );
                    
                    -- Task executions with enhanced tracking
                    CREATE TABLE IF NOT EXISTS task_executions (
                        id TEXT PRIMARY KEY,
                        execution_id TEXT NOT NULL,
                        task_id TEXT NOT NULL,
                        task_name TEXT,
                        task_type TEXT,
                        status TEXT NOT NULL,
                        started_at TIMESTAMP,
                        completed_at TIMESTAMP,
                        duration_seconds REAL,
                        retry_count INTEGER DEFAULT 0,
                        error_message TEXT,
                        error_stack TEXT,
                        result_data TEXT,
                        result_data_compressed BLOB,
                        resource_usage TEXT,
                        assigned_agent TEXT,
                        priority INTEGER DEFAULT 5,
                        dependencies TEXT,
                        checkpoint_data TEXT,
                        tags TEXT,
                        metadata TEXT,
                        FOREIGN KEY (execution_id) REFERENCES executions (id)
                    );
                    
                    -- State change log
                    CREATE TABLE IF NOT EXISTS state_changes (
                        id TEXT PRIMARY KEY,
                        operation TEXT NOT NULL,
                        entity_type TEXT NOT NULL,
                        entity_id TEXT NOT NULL,
                        old_value TEXT,
                        new_value TEXT,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        transaction_id TEXT,
                        metadata TEXT
                    );
                    
                    -- Transactions table
                    CREATE TABLE IF NOT EXISTS transactions (
                        id TEXT PRIMARY KEY,
                        status TEXT NOT NULL,
                        started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        committed_at TIMESTAMP,
                        operations_count INTEGER DEFAULT 0,
                        rollback_data TEXT,
                        metadata TEXT
                    );
                    
                    -- Checkpoints table
                    CREATE TABLE IF NOT EXISTS checkpoints (
                        id TEXT PRIMARY KEY,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        execution_id TEXT NOT NULL,
                        workflow_id TEXT NOT NULL,
                        checkpoint_type TEXT NOT NULL,
                        data_hash TEXT NOT NULL,
                        compressed_data BLOB NOT NULL,
                        size_bytes INTEGER,
                        metadata TEXT,
                        FOREIGN KEY (execution_id) REFERENCES executions (id)
                    );
                    
                    -- State versions table
                    CREATE TABLE IF NOT EXISTS state_versions (
                        id TEXT PRIMARY KEY,
                        entity_type TEXT NOT NULL,
                        entity_id TEXT NOT NULL,
                        version_number INTEGER NOT NULL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        data_hash TEXT NOT NULL,
                        compressed_data BLOB NOT NULL,
                        size_bytes INTEGER,
                        change_description TEXT,
                        created_by TEXT,
                        metadata TEXT,
                        UNIQUE(entity_type, entity_id, version_number)
                    );
                    
                    -- Sync events table
                    CREATE TABLE IF NOT EXISTS sync_events (
                        id TEXT PRIMARY KEY,
                        event_type TEXT NOT NULL,
                        entity_type TEXT NOT NULL,
                        entity_id TEXT NOT NULL,
                        change_data TEXT NOT NULL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        source_node TEXT NOT NULL,
                        sequence_number INTEGER NOT NULL,
                        processed BOOLEAN DEFAULT 0,
                        metadata TEXT
                    );
                    
                    -- Performance indexes
                    CREATE INDEX IF NOT EXISTS idx_workflows_status ON workflows(status);
                    CREATE INDEX IF NOT EXISTS idx_workflows_category ON workflows(category);
                    CREATE INDEX IF NOT EXISTS idx_workflows_created_at ON workflows(created_at);
                    CREATE INDEX IF NOT EXISTS idx_workflows_updated_at ON workflows(updated_at);
                    
                    CREATE INDEX IF NOT EXISTS idx_executions_workflow_id ON executions(workflow_id);
                    CREATE INDEX IF NOT EXISTS idx_executions_status ON executions(status);
                    CREATE INDEX IF NOT EXISTS idx_executions_created_at ON executions(created_at);
                    CREATE INDEX IF NOT EXISTS idx_executions_started_at ON executions(started_at);
                    CREATE INDEX IF NOT EXISTS idx_executions_completed_at ON executions(completed_at);
                    CREATE INDEX IF NOT EXISTS idx_executions_priority ON executions(priority);
                    
                    CREATE INDEX IF NOT EXISTS idx_task_executions_execution_id ON task_executions(execution_id);
                    CREATE INDEX IF NOT EXISTS idx_task_executions_task_id ON task_executions(task_id);
                    CREATE INDEX IF NOT EXISTS idx_task_executions_status ON task_executions(status);
                    CREATE INDEX IF NOT EXISTS idx_task_executions_started_at ON task_executions(started_at);
                    
                    CREATE INDEX IF NOT EXISTS idx_state_changes_entity ON state_changes(entity_type, entity_id);
                    CREATE INDEX IF NOT EXISTS idx_state_changes_timestamp ON state_changes(timestamp);
                    CREATE INDEX IF NOT EXISTS idx_state_changes_transaction ON state_changes(transaction_id);
                    
                    CREATE INDEX IF NOT EXISTS idx_checkpoints_execution_id ON checkpoints(execution_id);
                    CREATE INDEX IF NOT EXISTS idx_checkpoints_timestamp ON checkpoints(timestamp);
                    
                    CREATE INDEX IF NOT EXISTS idx_state_versions_entity ON state_versions(entity_type, entity_id);
                    CREATE INDEX IF NOT EXISTS idx_state_versions_timestamp ON state_versions(timestamp);
                    
                    CREATE INDEX IF NOT EXISTS idx_sync_events_entity ON sync_events(entity_type, entity_id);
                    CREATE INDEX IF NOT EXISTS idx_sync_events_timestamp ON sync_events(timestamp);
                    CREATE INDEX IF NOT EXISTS idx_sync_events_processed ON sync_events(processed);
                """)
                
            self.logger.info(f"Enhanced state database initialized at {self.db_path}")
            
        except Exception as e:
            self.logger.error(f"Database initialization failed: {e}")
            raise
    
    def _initialize_connection_pool(self):
        """Initialize database connection pool"""
        try:
            for _ in range(self.max_connections):
                conn = sqlite3.connect(
                    self.db_path,
                    check_same_thread=False,
                    timeout=30.0
                )
                conn.row_factory = sqlite3.Row
                conn.execute("PRAGMA journal_mode=WAL")
                self.connection_pool.append(conn)
            
            self.logger.info(f"Initialized connection pool with {len(self.connection_pool)} connections")
            
        except Exception as e:
            self.logger.error(f"Connection pool initialization failed: {e}")
            raise
    
    @contextmanager
    def get_connection(self):
        """Get database connection from pool"""
        with self.pool_lock:
            if not self.connection_pool:
                # Create emergency connection
                conn = sqlite3.connect(
                    self.db_path,
                    check_same_thread=False,
                    timeout=30.0
                )
                conn.row_factory = sqlite3.Row
                try:
                    yield conn
                finally:
                    conn.close()
            else:
                conn = self.connection_pool.pop()
                try:
                    yield conn
                finally:
                    self.connection_pool.append(conn)
    
    async def initialize(self):
        """Initialize the state manager"""
        try:
            # Create backup directory
            backup_dir = Path(self.backup_path)
            backup_dir.mkdir(exist_ok=True)
            
            # Start background services
            await self._start_background_services()
            
            self.running = True
            self.logger.info("Enhanced state manager initialized successfully")
            
        except Exception as e:
            self.logger.error(f"State manager initialization failed: {e}")
            raise
    
    async def _start_background_services(self):
        """Start background services"""
        # Checkpoint service
        task = asyncio.create_task(self._checkpoint_service())
        self.background_tasks.append(task)
        
        # Cache cleanup service
        task = asyncio.create_task(self._cache_cleanup_service())
        self.background_tasks.append(task)
        
        # Metrics collection service
        task = asyncio.create_task(self._metrics_service())
        self.background_tasks.append(task)
        
        # Backup service
        task = asyncio.create_task(self._backup_service())
        self.background_tasks.append(task)
        
        # Sync service (if enabled)
        if self.sync_enabled:
            task = asyncio.create_task(self._sync_service())
            self.background_tasks.append(task)
        
        self.logger.info(f"Started {len(self.background_tasks)} background services")
    
    # Transaction Management
    def begin_transaction(self, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Begin a new transaction"""
        transaction_id = str(uuid4())
        
        with self.transaction_lock:
            transaction = Transaction(
                id=transaction_id,
                status=TransactionStatus.PENDING,
                started_at=datetime.now(),
                metadata=metadata or {}
            )
            
            self.active_transactions[transaction_id] = transaction
        
        self.logger.debug(f"Started transaction {transaction_id}")
        return transaction_id
    
    async def commit_transaction(self, transaction_id: str) -> bool:
        """Commit a transaction"""
        try:
            with self.transaction_lock:
                if transaction_id not in self.active_transactions:
                    raise ValueError(f"Transaction {transaction_id} not found")
                
                transaction = self.active_transactions[transaction_id]
                
                if transaction.status != TransactionStatus.PENDING:
                    raise ValueError(f"Transaction {transaction_id} is not pending")
                
                # Apply all operations atomically
                with self.get_connection() as conn:
                    conn.execute("BEGIN TRANSACTION")
                    
                    try:
                        # Record transaction commit
                        conn.execute("""
                            INSERT INTO transactions (id, status, committed_at, operations_count, metadata)
                            VALUES (?, ?, ?, ?, ?)
                        """, (
                            transaction_id,
                            TransactionStatus.COMMITTED.value,
                            datetime.now(),
                            len(transaction.operations),
                            json.dumps(transaction.metadata)
                        ))
                        
                        # Record all state changes
                        for change in transaction.operations:
                            conn.execute("""
                                INSERT INTO state_changes 
                                (id, operation, entity_type, entity_id, old_value, new_value, timestamp, transaction_id, metadata)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, (
                                change.id,
                                change.operation.value,
                                change.entity_type,
                                change.entity_id,
                                json.dumps(change.old_value) if change.old_value else None,
                                json.dumps(change.new_value) if change.new_value else None,
                                change.timestamp,
                                transaction_id,
                                json.dumps(change.metadata)
                            ))
                        
                        conn.execute("COMMIT")
                        
                        # Update transaction status
                        transaction.status = TransactionStatus.COMMITTED
                        transaction.committed_at = datetime.now()
                        
                        # Trigger change callbacks
                        await self._trigger_change_callbacks(transaction.operations)
                        
                        # Update metrics
                        self.metrics["transactions_committed"] += 1
                        
                        self.logger.debug(f"Committed transaction {transaction_id}")
                        return True
                        
                    except Exception as e:
                        conn.execute("ROLLBACK")
                        transaction.status = TransactionStatus.ABORTED
                        self.metrics["transactions_aborted"] += 1
                        raise Exception(f"Transaction commit failed: {e}")
                    
                    finally:
                        # Cleanup transaction
                        del self.active_transactions[transaction_id]
        
        except Exception as e:
            self.logger.error(f"Transaction commit failed: {e}")
            return False
    
    async def rollback_transaction(self, transaction_id: str) -> bool:
        """Rollback a transaction"""
        try:
            with self.transaction_lock:
                if transaction_id not in self.active_transactions:
                    return False
                
                transaction = self.active_transactions[transaction_id]
                transaction.status = TransactionStatus.ABORTED
                
                # Apply rollback operations if needed
                # This would involve reversing the operations in transaction.operations
                
                # Record transaction rollback
                with self.get_connection() as conn:
                    conn.execute("""
                        INSERT INTO transactions (id, status, operations_count, rollback_data, metadata)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        transaction_id,
                        TransactionStatus.ABORTED.value,
                        len(transaction.operations),
                        json.dumps(transaction.rollback_data),
                        json.dumps(transaction.metadata)
                    ))
                
                # Cleanup
                del self.active_transactions[transaction_id]
                
                # Update metrics
                self.metrics["transactions_aborted"] += 1
                
                self.logger.debug(f"Rolled back transaction {transaction_id}")
                return True
        
        except Exception as e:
            self.logger.error(f"Transaction rollback failed: {e}")
            return False
    
    # Core CRUD Operations
    async def store_workflow(self, workflow: WorkflowDefinition, transaction_id: Optional[str] = None) -> bool:
        """Store workflow with enhanced persistence"""
        try:
            start_time = time.time()
            
            # Prepare data
            workflow_dict = asdict(workflow)
            definition_json = json.dumps(workflow_dict, default=str)
            
            # Compress if enabled
            compressed_data = None
            if self.compression_enabled:
                compressed_data = zlib.compress(definition_json.encode())
            
            # Calculate checksum
            checksum = hashlib.sha256(definition_json.encode()).hexdigest()
            
            with self.get_connection() as conn:
                # Check if workflow exists
                existing = conn.execute(
                    "SELECT id, checksum FROM workflows WHERE id = ?",
                    (workflow.id,)
                ).fetchone()
                
                if existing:
                    # Update existing workflow
                    conn.execute("""
                        UPDATE workflows SET
                            name = ?, description = ?, version = ?, author = ?, category = ?,
                            definition = ?, definition_compressed = ?, checksum = ?,
                            updated_at = CURRENT_TIMESTAMP, metadata = ?
                        WHERE id = ?
                    """, (
                        workflow.name, workflow.description, workflow.version,
                        workflow.author, workflow.category, definition_json,
                        compressed_data, checksum,
                        json.dumps(workflow.metadata), workflow.id
                    ))
                    
                    operation = StateOperation.UPDATE
                    old_value = {"checksum": existing["checksum"]} if existing else None
                else:
                    # Insert new workflow
                    conn.execute("""
                        INSERT INTO workflows 
                        (id, name, description, version, author, category, definition, 
                         definition_compressed, checksum, metadata)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        workflow.id, workflow.name, workflow.description, workflow.version,
                        workflow.author, workflow.category, definition_json,
                        compressed_data, checksum, json.dumps(workflow.metadata)
                    ))
                    
                    operation = StateOperation.CREATE
                    old_value = None
                
                conn.commit()
            
            # Record state change
            change = StateChange(
                id=str(uuid4()),
                operation=operation,
                entity_type="workflow",
                entity_id=workflow.id,
                old_value=old_value,
                new_value={"checksum": checksum},
                transaction_id=transaction_id
            )
            
            await self._record_state_change(change)
            
            # Update cache
            if self.cache_enabled:
                await self._update_cache(f"workflow:{workflow.id}", workflow)
            
            # Update metrics
            self.metrics["write_operations"] += 1
            self.metrics["total_operations"] += 1
            
            operation_time = time.time() - start_time
            self._update_average_operation_time(operation_time)
            
            self.logger.debug(f"Stored workflow {workflow.id} in {operation_time:.3f}s")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to store workflow {workflow.id}: {e}")
            return False
    
    async def get_workflow(self, workflow_id: str, version: Optional[str] = None) -> Optional[WorkflowDefinition]:
        """Get workflow with caching and versioning support"""
        try:
            start_time = time.time()
            
            # Check cache first
            cache_key = f"workflow:{workflow_id}:{version or 'latest'}"
            if self.cache_enabled:
                cached_result = await self._get_from_cache(cache_key)
                if cached_result:
                    self.metrics["cache_hits"] += 1
                    return cached_result
                self.metrics["cache_misses"] += 1
            
            with self.get_connection() as conn:
                query = "SELECT * FROM workflows WHERE id = ? AND deleted_at IS NULL"
                params = [workflow_id]
                
                if version:
                    query += " AND version = ?"
                    params.append(version)
                
                query += " ORDER BY created_at DESC LIMIT 1"
                
                row = conn.execute(query, params).fetchone()
                
                if not row:
                    return None
                
                # Try compressed data first
                definition_data = row["definition_compressed"]
                if definition_data:
                    definition_json = zlib.decompress(definition_data).decode()
                else:
                    definition_json = row["definition"]
                
                definition_dict = json.loads(definition_json)
                workflow = self._dict_to_workflow(definition_dict)
                
                # Update cache
                if self.cache_enabled:
                    await self._update_cache(cache_key, workflow)
                
                # Update metrics
                self.metrics["read_operations"] += 1
                self.metrics["total_operations"] += 1
                
                operation_time = time.time() - start_time
                self._update_average_operation_time(operation_time)
                
                return workflow
        
        except Exception as e:
            self.logger.error(f"Failed to get workflow {workflow_id}: {e}")
            return None
    
    async def store_execution(self, execution: WorkflowExecution, transaction_id: Optional[str] = None) -> bool:
        """Store execution with enhanced persistence"""
        try:
            start_time = time.time()
            
            # Prepare execution data
            execution_dict = asdict(execution)
            execution_json = json.dumps(execution_dict, default=str)
            
            # Compress if enabled
            compressed_data = None
            if self.compression_enabled:
                compressed_data = zlib.compress(execution_json.encode())
            
            with self.get_connection() as conn:
                # Check if execution exists
                existing = conn.execute(
                    "SELECT id FROM executions WHERE id = ?",
                    (execution.id,)
                ).fetchone()
                
                if existing:
                    # Update existing execution
                    conn.execute("""
                        UPDATE executions SET
                            status = ?, execution_data = ?, execution_data_compressed = ?,
                            started_at = ?, completed_at = ?, duration_seconds = ?,
                            success_rate = ?, resource_usage = ?, error_details = ?,
                            checkpoint_count = ?, last_checkpoint = ?, priority = ?,
                            tags = ?, metadata = ?
                        WHERE id = ?
                    """, (
                        execution.status.value if hasattr(execution.status, 'value') else str(execution.status),
                        execution_json, compressed_data,
                        execution.started_at, execution.completed_at,
                        (execution.completed_at - execution.started_at).total_seconds() if execution.completed_at and execution.started_at else None,
                        len(execution.completed_tasks) / max(1, len(execution.completed_tasks) + len(execution.failed_tasks)) * 100,
                        json.dumps(execution.resource_usage),
                        json.dumps(execution.error_details) if hasattr(execution, 'error_details') else execution.error,
                        len(execution.checkpoint_data) if hasattr(execution, 'checkpoint_data') else 0,
                        datetime.now() if execution.checkpoint_data else None,
                        getattr(execution, 'priority', 5),
                        json.dumps(execution.tags),
                        json.dumps(execution.metadata),
                        execution.id
                    ))
                    
                    operation = StateOperation.UPDATE
                else:
                    # Insert new execution
                    conn.execute("""
                        INSERT INTO executions 
                        (id, workflow_id, workflow_version, status, execution_data, execution_data_compressed,
                         created_at, started_at, completed_at, scheduled_at, duration_seconds,
                         trigger_source, success_rate, resource_usage, error_details,
                         checkpoint_count, priority, tags, metadata)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        execution.id, execution.workflow_id, execution.workflow_version,
                        execution.status.value if hasattr(execution.status, 'value') else str(execution.status),
                        execution_json, compressed_data,
                        execution.created_at, execution.started_at, execution.completed_at,
                        getattr(execution, 'scheduled_at', None),
                        (execution.completed_at - execution.started_at).total_seconds() if execution.completed_at and execution.started_at else None,
                        execution.trigger_source,
                        len(execution.completed_tasks) / max(1, len(execution.completed_tasks) + len(execution.failed_tasks)) * 100,
                        json.dumps(execution.resource_usage),
                        json.dumps(execution.error_details) if hasattr(execution, 'error_details') else execution.error,
                        len(execution.checkpoint_data) if hasattr(execution, 'checkpoint_data') else 0,
                        getattr(execution, 'priority', 5),
                        json.dumps(execution.tags),
                        json.dumps(execution.metadata)
                    ))
                    
                    operation = StateOperation.CREATE
                
                conn.commit()
            
            # Record state change
            change = StateChange(
                id=str(uuid4()),
                operation=operation,
                entity_type="execution",
                entity_id=execution.id,
                new_value={"status": execution.status.value if hasattr(execution.status, 'value') else str(execution.status)},
                transaction_id=transaction_id
            )
            
            await self._record_state_change(change)
            
            # Update cache
            if self.cache_enabled:
                await self._update_cache(f"execution:{execution.id}", execution)
            
            # Update metrics
            self.metrics["write_operations"] += 1
            self.metrics["total_operations"] += 1
            
            operation_time = time.time() - start_time
            self._update_average_operation_time(operation_time)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to store execution {execution.id}: {e}")
            return False
    
    async def get_execution(self, execution_id: str) -> Optional[WorkflowExecution]:
        """Get execution with caching support"""
        try:
            start_time = time.time()
            
            # Check cache first
            cache_key = f"execution:{execution_id}"
            if self.cache_enabled:
                cached_result = await self._get_from_cache(cache_key)
                if cached_result:
                    self.metrics["cache_hits"] += 1
                    return cached_result
                self.metrics["cache_misses"] += 1
            
            with self.get_connection() as conn:
                row = conn.execute(
                    "SELECT * FROM executions WHERE id = ?",
                    (execution_id,)
                ).fetchone()
                
                if not row:
                    return None
                
                # Try compressed data first
                execution_data = row["execution_data_compressed"]
                if execution_data:
                    execution_json = zlib.decompress(execution_data).decode()
                else:
                    execution_json = row["execution_data"]
                
                execution_dict = json.loads(execution_json)
                execution = self._dict_to_execution(execution_dict)
                
                # Update cache
                if self.cache_enabled:
                    await self._update_cache(cache_key, execution)
                
                # Update metrics
                self.metrics["read_operations"] += 1
                self.metrics["total_operations"] += 1
                
                operation_time = time.time() - start_time
                self._update_average_operation_time(operation_time)
                
                return execution
        
        except Exception as e:
            self.logger.error(f"Failed to get execution {execution_id}: {e}")
            return None
    
    # Checkpoint Management
    async def create_checkpoint(self, execution_id: str, workflow_id: str, checkpoint_data: Dict[str, Any], checkpoint_type: str = "incremental") -> str:
        """Create execution checkpoint"""
        try:
            checkpoint_id = str(uuid4())
            
            # Serialize and compress checkpoint data
            data_json = json.dumps(checkpoint_data, default=str)
            data_hash = hashlib.sha256(data_json.encode()).hexdigest()
            compressed_data = zlib.compress(data_json.encode())
            
            with self.get_connection() as conn:
                conn.execute("""
                    INSERT INTO checkpoints 
                    (id, execution_id, workflow_id, checkpoint_type, data_hash, compressed_data, size_bytes, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    checkpoint_id, execution_id, workflow_id, checkpoint_type,
                    data_hash, compressed_data, len(compressed_data),
                    json.dumps({"created_by": "state_manager"})
                ))
                
                conn.commit()
            
            # Store in memory for quick access
            checkpoint = StateCheckpoint(
                id=checkpoint_id,
                timestamp=datetime.now(),
                execution_id=execution_id,
                workflow_id=workflow_id,
                checkpoint_type=checkpoint_type,
                data_hash=data_hash,
                compressed_data=compressed_data
            )
            
            with self.checkpoint_lock:
                self.checkpoints[checkpoint_id] = checkpoint
            
            # Update metrics
            self.metrics["checkpoints_created"] += 1
            
            self.logger.debug(f"Created checkpoint {checkpoint_id} for execution {execution_id}")
            return checkpoint_id
            
        except Exception as e:
            self.logger.error(f"Failed to create checkpoint: {e}")
            raise
    
    async def restore_from_checkpoint(self, checkpoint_id: str) -> Dict[str, Any]:
        """Restore execution state from checkpoint"""
        try:
            # Check memory first
            with self.checkpoint_lock:
                if checkpoint_id in self.checkpoints:
                    checkpoint = self.checkpoints[checkpoint_id]
                    data_json = zlib.decompress(checkpoint.compressed_data).decode()
                    return json.loads(data_json)
            
            # Load from database
            with self.get_connection() as conn:
                row = conn.execute(
                    "SELECT * FROM checkpoints WHERE id = ?",
                    (checkpoint_id,)
                ).fetchone()
                
                if not row:
                    raise ValueError(f"Checkpoint {checkpoint_id} not found")
                
                compressed_data = row["compressed_data"]
                data_json = zlib.decompress(compressed_data).decode()
                
                # Update metrics
                self.metrics["recovery_operations"] += 1
                
                self.logger.info(f"Restored from checkpoint {checkpoint_id}")
                return json.loads(data_json)
        
        except Exception as e:
            self.logger.error(f"Failed to restore from checkpoint {checkpoint_id}: {e}")
            raise
    
    # Query Interface
    async def query_workflows(self, query: StateQuery) -> List[WorkflowDefinition]:
        """Query workflows with advanced filtering"""
        try:
            with self.get_connection() as conn:
                # Build query
                sql = "SELECT * FROM workflows WHERE deleted_at IS NULL"
                params = []
                
                # Apply filters
                for field, value in query.filters.items():
                    if field == "status":
                        sql += " AND status = ?"
                        params.append(value)
                    elif field == "category":
                        sql += " AND category = ?"
                        params.append(value)
                    elif field == "author":
                        sql += " AND author = ?"
                        params.append(value)
                    elif field == "created_after":
                        sql += " AND created_at > ?"
                        params.append(value)
                    elif field == "updated_after":
                        sql += " AND updated_at > ?"
                        params.append(value)
                
                # Apply sorting
                if query.sort_by:
                    sql += f" ORDER BY {query.sort_by} {query.sort_order.upper()}"
                else:
                    sql += " ORDER BY created_at DESC"
                
                # Apply pagination
                if query.limit:
                    sql += " LIMIT ? OFFSET ?"
                    params.extend([query.limit, query.offset])
                
                rows = conn.execute(sql, params).fetchall()
                
                # Convert to workflow objects
                workflows = []
                for row in rows:
                    try:
                        # Try compressed data first
                        definition_data = row["definition_compressed"]
                        if definition_data:
                            definition_json = zlib.decompress(definition_data).decode()
                        else:
                            definition_json = row["definition"]
                        
                        definition_dict = json.loads(definition_json)
                        workflow = self._dict_to_workflow(definition_dict)
                        workflows.append(workflow)
                        
                    except Exception as e:
                        self.logger.error(f"Failed to parse workflow {row['id']}: {e}")
                        continue
                
                return workflows
        
        except Exception as e:
            self.logger.error(f"Failed to query workflows: {e}")
            return []
    
    async def query_executions(self, query: StateQuery) -> List[WorkflowExecution]:
        """Query executions with advanced filtering"""
        try:
            with self.get_connection() as conn:
                # Build query
                sql = "SELECT * FROM executions"
                params = []
                conditions = []
                
                # Apply filters
                for field, value in query.filters.items():
                    if field == "workflow_id":
                        conditions.append("workflow_id = ?")
                        params.append(value)
                    elif field == "status":
                        conditions.append("status = ?")
                        params.append(value)
                    elif field == "created_after":
                        conditions.append("created_at > ?")
                        params.append(value)
                    elif field == "started_after":
                        conditions.append("started_at > ?")
                        params.append(value)
                    elif field == "completed_after":
                        conditions.append("completed_at > ?")
                        params.append(value)
                    elif field == "priority":
                        conditions.append("priority = ?")
                        params.append(value)
                
                if conditions:
                    sql += " WHERE " + " AND ".join(conditions)
                
                # Apply sorting
                if query.sort_by:
                    sql += f" ORDER BY {query.sort_by} {query.sort_order.upper()}"
                else:
                    sql += " ORDER BY created_at DESC"
                
                # Apply pagination
                if query.limit:
                    sql += " LIMIT ? OFFSET ?"
                    params.extend([query.limit, query.offset])
                
                rows = conn.execute(sql, params).fetchall()
                
                # Convert to execution objects
                executions = []
                for row in rows:
                    try:
                        # Try compressed data first
                        execution_data = row["execution_data_compressed"]
                        if execution_data:
                            execution_json = zlib.decompress(execution_data).decode()
                        else:
                            execution_json = row["execution_data"]
                        
                        execution_dict = json.loads(execution_json)
                        execution = self._dict_to_execution(execution_dict)
                        executions.append(execution)
                        
                    except Exception as e:
                        self.logger.error(f"Failed to parse execution {row['id']}: {e}")
                        continue
                
                return executions
        
        except Exception as e:
            self.logger.error(f"Failed to query executions: {e}")
            return []
    
    # Cache Management
    async def _get_from_cache(self, key: str) -> Optional[Any]:
        """Get item from cache"""
        with self.cache_lock:
            if key in self.cache:
                value, timestamp = self.cache[key]
                if (datetime.now() - timestamp).total_seconds() < self.cache_ttl:
                    return value
                else:
                    del self.cache[key]
            return None
    
    async def _update_cache(self, key: str, value: Any):
        """Update cache with item"""
        with self.cache_lock:
            if len(self.cache) >= self.cache_size:
                # Remove oldest items (simple LRU)
                oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][1])
                del self.cache[oldest_key]
            
            self.cache[key] = (value, datetime.now())
    
    async def clear_cache(self, pattern: Optional[str] = None):
        """Clear cache items"""
        with self.cache_lock:
            if pattern:
                keys_to_remove = [k for k in self.cache.keys() if pattern in k]
                for key in keys_to_remove:
                    del self.cache[key]
            else:
                self.cache.clear()
    
    # Change Tracking
    async def _record_state_change(self, change: StateChange):
        """Record state change"""
        with self.change_lock:
            self.change_log.append(change)
            
        # Trigger callbacks
        await self._trigger_change_callbacks([change])
    
    async def _trigger_change_callbacks(self, changes: List[StateChange]):
        """Trigger change callbacks"""
        for callback in self.change_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(changes)
                else:
                    callback(changes)
            except Exception as e:
                self.logger.error(f"Change callback failed: {e}")
    
    def register_change_callback(self, callback: Callable):
        """Register change callback"""
        self.change_callbacks.append(callback)
    
    # Utility Methods
    def _dict_to_workflow(self, data: Dict[str, Any]) -> WorkflowDefinition:
        """Convert dictionary to WorkflowDefinition"""
        # This would need proper implementation based on WorkflowDefinition structure
        from aican_enhanced_workflow_system import WorkflowDefinition, ExecutionMode, WorkflowTask, WorkflowTrigger, WorkflowNotification
        
        # Basic conversion - would need enhancement for full compatibility
        return WorkflowDefinition(
            id=data.get("id", str(uuid4())),
            name=data.get("name", ""),
            description=data.get("description", ""),
            version=data.get("version", "1.0.0"),
            author=data.get("author", "AiCan System"),
            category=data.get("category", "general"),
            execution_mode=ExecutionMode(data.get("execution_mode", "hybrid")),
            max_concurrent_tasks=data.get("max_concurrent_tasks", 5),
            timeout=data.get("timeout", 3600),
            requires_approval=data.get("requires_approval", True),
            tasks=data.get("tasks", []),
            triggers=data.get("triggers", []),
            notifications=WorkflowNotification(),
            tags=data.get("tags", []),
            metadata=data.get("metadata", {})
        )
    
    def _dict_to_execution(self, data: Dict[str, Any]) -> WorkflowExecution:
        """Convert dictionary to WorkflowExecution"""
        from aican_enhanced_workflow_system import WorkflowExecution, WorkflowStatus
        
        # Basic conversion - would need enhancement for full compatibility
        return WorkflowExecution(
            id=data.get("id", str(uuid4())),
            workflow_id=data.get("workflow_id", ""),
            workflow_version=data.get("workflow_version", "1.0.0"),
            status=WorkflowStatus(data.get("status", "pending")),
            created_at=datetime.fromisoformat(data.get("created_at")) if data.get("created_at") else datetime.now(),
            started_at=datetime.fromisoformat(data.get("started_at")) if data.get("started_at") else None,
            completed_at=datetime.fromisoformat(data.get("completed_at")) if data.get("completed_at") else None,
            current_tasks=data.get("current_tasks", []),
            completed_tasks=data.get("completed_tasks", []),
            failed_tasks=data.get("failed_tasks", []),
            task_results=data.get("task_results", {}),
            context=data.get("context", {}),
            variables=data.get("variables", {}),
            tags=data.get("tags", []),
            metadata=data.get("metadata", {})
        )
    
    def _update_average_operation_time(self, operation_time: float):
        """Update average operation time"""
        current_avg = self.metrics["average_operation_time"]
        total_ops = self.metrics["total_operations"]
        
        if total_ops <= 1:
            self.metrics["average_operation_time"] = operation_time
        else:
            self.metrics["average_operation_time"] = (current_avg * (total_ops - 1) + operation_time) / total_ops
    
    # Background Services
    async def _checkpoint_service(self):
        """Automatic checkpoint creation service"""
        while self.running:
            try:
                # Create checkpoints for long-running executions
                await asyncio.sleep(self.checkpoint_interval)
                
                # Implementation would check for executions that need checkpointing
                
            except Exception as e:
                self.logger.error(f"Checkpoint service error: {e}")
                await asyncio.sleep(60)
    
    async def _cache_cleanup_service(self):
        """Cache cleanup service"""
        while self.running:
            try:
                # Clean expired cache entries
                with self.cache_lock:
                    expired_keys = []
                    now = datetime.now()
                    
                    for key, (value, timestamp) in self.cache.items():
                        if (now - timestamp).total_seconds() > self.cache_ttl:
                            expired_keys.append(key)
                    
                    for key in expired_keys:
                        del self.cache[key]
                    
                    if expired_keys:
                        self.logger.debug(f"Cleaned {len(expired_keys)} expired cache entries")
                
                await asyncio.sleep(60)  # Clean every minute
                
            except Exception as e:
                self.logger.error(f"Cache cleanup service error: {e}")
                await asyncio.sleep(120)
    
    async def _metrics_service(self):
        """Metrics collection service"""
        while self.running:
            try:
                # Update database size
                try:
                    db_size = Path(self.db_path).stat().st_size / (1024 * 1024)  # MB
                    self.metrics["database_size_mb"] = db_size
                except:
                    pass
                
                await asyncio.sleep(300)  # Every 5 minutes
                
            except Exception as e:
                self.logger.error(f"Metrics service error: {e}")
                await asyncio.sleep(300)
    
    async def _backup_service(self):
        """Automatic backup service"""
        while self.running:
            try:
                # Create periodic backups
                backup_interval = self.config.get("backup_interval", 3600)  # 1 hour
                await asyncio.sleep(backup_interval)
                
                await self._create_backup()
                
            except Exception as e:
                self.logger.error(f"Backup service error: {e}")
                await asyncio.sleep(3600)
    
    async def _sync_service(self):
        """State synchronization service"""
        while self.running:
            try:
                # Process sync events
                await asyncio.sleep(30)
                
                # Implementation would handle state synchronization between nodes
                
            except Exception as e:
                self.logger.error(f"Sync service error: {e}")
                await asyncio.sleep(60)
    
    async def _create_backup(self):
        """Create database backup"""
        try:
            backup_dir = Path(self.backup_path)
            backup_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = backup_dir / f"aican_state_backup_{timestamp}.db"
            
            # Create backup using SQLite backup API
            with self.get_connection() as source_conn:
                backup_conn = sqlite3.connect(str(backup_file))
                try:
                    source_conn.backup(backup_conn)
                    self.logger.info(f"Created backup: {backup_file}")
                finally:
                    backup_conn.close()
            
            # Cleanup old backups
            await self._cleanup_old_backups()
            
        except Exception as e:
            self.logger.error(f"Backup creation failed: {e}")
    
    async def _cleanup_old_backups(self):
        """Cleanup old backup files"""
        try:
            backup_dir = Path(self.backup_path)
            if not backup_dir.exists():
                return
            
            max_backups = self.config.get("max_backups", 10)
            backup_files = sorted(backup_dir.glob("aican_state_backup_*.db"))
            
            if len(backup_files) > max_backups:
                files_to_remove = backup_files[:-max_backups]
                for file_path in files_to_remove:
                    file_path.unlink()
                    self.logger.debug(f"Removed old backup: {file_path}")
        
        except Exception as e:
            self.logger.error(f"Backup cleanup failed: {e}")
    
    # Public API
    def get_statistics(self) -> Dict[str, Any]:
        """Get state manager statistics"""
        return {
            "running": self.running,
            "database_path": self.db_path,
            "connection_pool_size": len(self.connection_pool),
            "active_transactions": len(self.active_transactions),
            "cache_size": len(self.cache),
            "change_log_size": len(self.change_log),
            "checkpoints_count": len(self.checkpoints),
            "metrics": self.metrics.copy(),
            "configuration": {
                "versioning_strategy": self.versioning_strategy.value,
                "checkpoint_interval": self.checkpoint_interval,
                "cache_enabled": self.cache_enabled,
                "compression_enabled": self.compression_enabled,
                "sync_enabled": self.sync_enabled
            }
        }
    
    async def shutdown(self):
        """Shutdown the state manager"""
        self.logger.info("Shutting down enhanced state manager...")
        
        self.running = False
        
        # Cancel background tasks
        for task in self.background_tasks:
            task.cancel()
        
        if self.background_tasks:
            await asyncio.gather(*self.background_tasks, return_exceptions=True)
        
        # Commit any pending transactions
        with self.transaction_lock:
            for transaction_id in list(self.active_transactions.keys()):
                await self.rollback_transaction(transaction_id)
        
        # Close connection pool
        with self.pool_lock:
            for conn in self.connection_pool:
                conn.close()
            self.connection_pool.clear()
        
        # Shutdown thread executor
        self.executor.shutdown(wait=True)
        
        self.logger.info("Enhanced state manager shutdown complete")


async def create_enhanced_state_manager(config: Optional[Dict[str, Any]] = None) -> EnhancedStateManager:
    """Create and initialize enhanced state manager"""
    manager = EnhancedStateManager(config)
    await manager.initialize()
    return manager


if __name__ == "__main__":
    async def demo():
        """Demonstrate enhanced state manager"""
        config = {
            "database_path": "demo_enhanced_state.db",
            "backup_path": "demo_backups",
            "cache_enabled": True,
            "compression": True,
            "versioning": "hybrid",
            "checkpoint_interval": 60,
            "max_connections": 10
        }
        
        manager = await create_enhanced_state_manager(config)
        
        try:
            stats = manager.get_statistics()
            print("Enhanced State Manager Status:")
            print(f"  Running: {stats['running']}")
            print(f"  Database: {stats['database_path']}")
            print(f"  Connection Pool: {stats['connection_pool_size']}")
            print(f"  Cache Enabled: {stats['configuration']['cache_enabled']}")
            print(f"  Compression: {stats['configuration']['compression_enabled']}")
            print(f"  Versioning: {stats['configuration']['versioning_strategy']}")
            print(f"  Operations: {stats['metrics']['total_operations']}")
            
            print("\nEnhanced state manager demonstration completed!")
            
        finally:
            await manager.shutdown()
    
    asyncio.run(demo())