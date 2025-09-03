"""
SQLite implementation of workflow repository following Repository Pattern.

This implementation handles all database operations for workflows and executions,
separating data persistence concerns from business logic (SRP).
"""

import json
import logging
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

from ..core.interfaces import IWorkflowRepository


class SqliteWorkflowRepository(IWorkflowRepository):
    """SQLite implementation of workflow repository."""

    def __init__(self, db_path: str = "aican_workflows.db"):
        """Initialize repository with database path."""
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        self._initialize_database()

    def _initialize_database(self) -> None:
        """Initialize database tables."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("PRAGMA foreign_keys = ON")

                # Workflows table
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS workflows (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        definition TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        version TEXT DEFAULT '1.0.0',
                        status TEXT DEFAULT 'active'
                    )
                """
                )

                # Executions table
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS executions (
                        id TEXT PRIMARY KEY,
                        workflow_id TEXT NOT NULL,
                        status TEXT NOT NULL,
                        execution_data TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        started_at TIMESTAMP,
                        completed_at TIMESTAMP,
                        FOREIGN KEY (workflow_id) REFERENCES workflows (id)
                    )
                """
                )

                # Execution logs table for better tracking
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS execution_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        execution_id TEXT NOT NULL,
                        log_level TEXT NOT NULL,
                        message TEXT NOT NULL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        task_id TEXT,
                        FOREIGN KEY (execution_id) REFERENCES executions (id)
                    )
                """
                )

                conn.commit()
                self.logger.info("Database initialized successfully")

        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
            raise

    async def save_workflow(self, workflow_data: Dict[str, Any]) -> str:
        """Save workflow definition and return workflow ID."""
        try:
            workflow_id = workflow_data.get("id")
            if not workflow_id:
                raise ValueError("Workflow ID is required")

            name = workflow_data.get("name", "Unnamed Workflow")
            definition_json = json.dumps(workflow_data, default=str)

            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO workflows 
                    (id, name, definition, updated_at) 
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                """,
                    (workflow_id, name, definition_json),
                )
                conn.commit()

            self.logger.info(f"Saved workflow {workflow_id}")
            return workflow_id

        except Exception as e:
            self.logger.error(f"Failed to save workflow: {e}")
            raise

    async def get_workflow(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve workflow definition by ID."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    "SELECT definition FROM workflows WHERE id = ?", (workflow_id,)
                )
                row = cursor.fetchone()

                if row:
                    return json.loads(row[0])
                return None

        except Exception as e:
            self.logger.error(f"Failed to get workflow {workflow_id}: {e}")
            raise

    async def list_workflows(self) -> List[Dict[str, Any]]:
        """List all workflow definitions."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT id, name, created_at, updated_at, version, status 
                    FROM workflows 
                    ORDER BY updated_at DESC
                """
                )

                workflows = []
                for row in cursor.fetchall():
                    workflows.append(
                        {
                            "id": row[0],
                            "name": row[1],
                            "created_at": row[2],
                            "updated_at": row[3],
                            "version": row[4],
                            "status": row[5],
                        }
                    )

                return workflows

        except Exception as e:
            self.logger.error(f"Failed to list workflows: {e}")
            raise

    async def delete_workflow(self, workflow_id: str) -> bool:
        """Delete workflow definition."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Check if workflow exists
                cursor = conn.execute(
                    "SELECT COUNT(*) FROM workflows WHERE id = ?", (workflow_id,)
                )
                if cursor.fetchone()[0] == 0:
                    return False

                # Delete related executions first
                conn.execute(
                    "DELETE FROM execution_logs WHERE execution_id IN "
                    "(SELECT id FROM executions WHERE workflow_id = ?)",
                    (workflow_id,),
                )
                conn.execute(
                    "DELETE FROM executions WHERE workflow_id = ?", (workflow_id,)
                )

                # Delete workflow
                conn.execute("DELETE FROM workflows WHERE id = ?", (workflow_id,))

                conn.commit()
                self.logger.info(f"Deleted workflow {workflow_id}")
                return True

        except Exception as e:
            self.logger.error(f"Failed to delete workflow {workflow_id}: {e}")
            raise

    async def save_execution(self, execution_data: Dict[str, Any]) -> str:
        """Save workflow execution state."""
        try:
            execution_id = execution_data.get("id")
            if not execution_id:
                raise ValueError("Execution ID is required")

            workflow_id = execution_data.get("workflow_id")
            if not workflow_id:
                raise ValueError("Workflow ID is required")

            status = execution_data.get("status", "pending")
            execution_json = json.dumps(execution_data, default=str)

            # Extract timestamps for indexing
            started_at = execution_data.get("started_at")
            completed_at = execution_data.get("completed_at")

            # Convert datetime objects to ISO strings if needed
            if isinstance(started_at, datetime):
                started_at = started_at.isoformat()
            if isinstance(completed_at, datetime):
                completed_at = completed_at.isoformat()

            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO executions 
                    (id, workflow_id, status, execution_data, started_at, completed_at) 
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (
                        execution_id,
                        workflow_id,
                        status,
                        execution_json,
                        started_at,
                        completed_at,
                    ),
                )
                conn.commit()

            self.logger.info(f"Saved execution {execution_id}")
            return execution_id

        except Exception as e:
            self.logger.error(f"Failed to save execution: {e}")
            raise

    async def get_execution(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve workflow execution by ID."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    "SELECT execution_data FROM executions WHERE id = ?",
                    (execution_id,),
                )
                row = cursor.fetchone()

                if row:
                    return json.loads(row[0])
                return None

        except Exception as e:
            self.logger.error(f"Failed to get execution {execution_id}: {e}")
            raise

    async def list_executions(
        self, workflow_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List workflow executions, optionally filtered by workflow ID."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                if workflow_id:
                    cursor = conn.execute(
                        """
                        SELECT id, workflow_id, status, created_at, started_at, completed_at 
                        FROM executions 
                        WHERE workflow_id = ?
                        ORDER BY created_at DESC
                    """,
                        (workflow_id,),
                    )
                else:
                    cursor = conn.execute(
                        """
                        SELECT id, workflow_id, status, created_at, started_at, completed_at 
                        FROM executions 
                        ORDER BY created_at DESC
                    """
                    )

                executions = []
                for row in cursor.fetchall():
                    executions.append(
                        {
                            "id": row[0],
                            "workflow_id": row[1],
                            "status": row[2],
                            "created_at": row[3],
                            "started_at": row[4],
                            "completed_at": row[5],
                        }
                    )

                return executions

        except Exception as e:
            self.logger.error(f"Failed to list executions: {e}")
            raise

    async def add_execution_log(
        self, execution_id: str, level: str, message: str, task_id: Optional[str] = None
    ) -> None:
        """Add a log entry for an execution."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO execution_logs 
                    (execution_id, log_level, message, task_id) 
                    VALUES (?, ?, ?, ?)
                """,
                    (execution_id, level, message, task_id),
                )
                conn.commit()

        except Exception as e:
            self.logger.error(f"Failed to add execution log: {e}")
            raise

    async def get_execution_logs(self, execution_id: str) -> List[Dict[str, Any]]:
        """Get all log entries for an execution."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT log_level, message, timestamp, task_id 
                    FROM execution_logs 
                    WHERE execution_id = ?
                    ORDER BY timestamp ASC
                """,
                    (execution_id,),
                )

                logs = []
                for row in cursor.fetchall():
                    logs.append(
                        {
                            "level": row[0],
                            "message": row[1],
                            "timestamp": row[2],
                            "task_id": row[3],
                        }
                    )

                return logs

        except Exception as e:
            self.logger.error(f"Failed to get execution logs: {e}")
            raise
