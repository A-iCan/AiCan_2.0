#!/usr/bin/env python3
"""
Database Initialization: Create decision_log and rollback_history databases

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1

Purpose: Initialize databases for hypothesis decision tracking and rollback audit trails
"""

import sqlite3
import logging
from pathlib import Path
from datetime import datetime, timezone

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[InitDatabases] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DatabaseInitializer:
    """Initialize decision_log and rollback_history databases."""

    def __init__(self):
        self.decision_db_path = Path("automation/decision/decision_log.db")
        self.rollback_db_path = Path("automation/guardrails/rollback_history.db")

    def init_decision_database(self) -> bool:
        """
        Initialize decision_log.db with schema for hypothesis decisions.

        Tables:
        - hypothesis_decisions: Records of NNP decisions for each hypothesis
        - decision_audit_trail: Audit trail for all decisions

        Returns:
            True if successful, False otherwise
        """
        try:
            # Ensure parent directory exists
            self.decision_db_path.parent.mkdir(parents=True, exist_ok=True)

            with sqlite3.connect(self.decision_db_path) as conn:
                cursor = conn.cursor()

                # Create hypothesis_decisions table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS hypothesis_decisions (
                        decision_id TEXT PRIMARY KEY,
                        hypothesis_id TEXT NOT NULL UNIQUE,
                        nnp_score REAL NOT NULL,
                        decision TEXT NOT NULL,
                        benefits REAL NOT NULL,
                        costs REAL NOT NULL,
                        confidence REAL NOT NULL,
                        decided_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        notes TEXT
                    )
                """)

                # Create decision_audit_trail table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS decision_audit_trail (
                        audit_id TEXT PRIMARY KEY,
                        decision_id TEXT NOT NULL,
                        old_decision TEXT,
                        new_decision TEXT NOT NULL,
                        changed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        reason TEXT,
                        FOREIGN KEY (decision_id) REFERENCES hypothesis_decisions(decision_id)
                    )
                """)

                # Create indexes for efficient querying
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_hypothesis_id
                    ON hypothesis_decisions(hypothesis_id)
                """)

                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_decision
                    ON hypothesis_decisions(decision)
                """)

                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_decided_at
                    ON hypothesis_decisions(decided_at)
                """)

                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_decision_id
                    ON decision_audit_trail(decision_id)
                """)

                conn.commit()
                logger.info(f"✅ Decision database initialized: {self.decision_db_path}")
                return True

        except Exception as e:
            logger.error(f"❌ Failed to initialize decision database: {e}")
            return False

    def init_rollback_database(self) -> bool:
        """
        Initialize rollback_history.db with schema for rollback tracking.

        Tables:
        - rollback_sessions: Records of rollback sessions
        - rollback_actions: Individual rollback actions within a session

        Returns:
            True if successful, False otherwise
        """
        try:
            # Ensure parent directory exists
            self.rollback_db_path.parent.mkdir(parents=True, exist_ok=True)

            with sqlite3.connect(self.rollback_db_path) as conn:
                cursor = conn.cursor()

                # Create rollback_sessions table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS rollback_sessions (
                        session_id TEXT PRIMARY KEY,
                        trigger_reason TEXT NOT NULL,
                        hypothesis_count INTEGER NOT NULL,
                        successful_count INTEGER NOT NULL,
                        failed_count INTEGER NOT NULL,
                        overall_success BOOLEAN NOT NULL,
                        started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        completed_at DATETIME,
                        summary TEXT
                    )
                """)

                # Create rollback_actions table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS rollback_actions (
                        action_id TEXT PRIMARY KEY,
                        session_id TEXT NOT NULL,
                        hypothesis_id TEXT NOT NULL,
                        rollback_type TEXT NOT NULL,
                        file_path TEXT NOT NULL,
                        backup_location TEXT,
                        success BOOLEAN NOT NULL,
                        error_message TEXT,
                        executed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (session_id) REFERENCES rollback_sessions(session_id)
                    )
                """)

                # Create indexes for efficient querying
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_session_id
                    ON rollback_actions(session_id)
                """)

                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_hypothesis_id
                    ON rollback_actions(hypothesis_id)
                """)

                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_started_at
                    ON rollback_sessions(started_at)
                """)

                conn.commit()
                logger.info(f"✅ Rollback database initialized: {self.rollback_db_path}")
                return True

        except Exception as e:
            logger.error(f"❌ Failed to initialize rollback database: {e}")
            return False

    def verify_databases(self) -> bool:
        """
        Verify that both databases were created successfully and have correct schema.

        Returns:
            True if both databases are valid, False otherwise
        """
        try:
            # Verify decision database
            if not self.decision_db_path.exists():
                logger.error(f"❌ Decision database not found: {self.decision_db_path}")
                return False

            with sqlite3.connect(self.decision_db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [row[0] for row in cursor.fetchall()]
                if "hypothesis_decisions" not in tables or "decision_audit_trail" not in tables:
                    logger.error(f"❌ Decision database missing required tables")
                    return False

            logger.info(f"✅ Decision database verified: {tables}")

            # Verify rollback database
            if not self.rollback_db_path.exists():
                logger.error(f"❌ Rollback database not found: {self.rollback_db_path}")
                return False

            with sqlite3.connect(self.rollback_db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [row[0] for row in cursor.fetchall()]
                if "rollback_sessions" not in tables or "rollback_actions" not in tables:
                    logger.error(f"❌ Rollback database missing required tables")
                    return False

            logger.info(f"✅ Rollback database verified: {tables}")
            return True

        except Exception as e:
            logger.error(f"❌ Database verification failed: {e}")
            return False

    def init_all(self) -> bool:
        """Initialize all databases. Returns True if all succeed."""
        logger.info("=" * 80)
        logger.info("INITIALIZING DECISION AND ROLLBACK DATABASES")
        logger.info("=" * 80)

        decision_ok = self.init_decision_database()
        rollback_ok = self.init_rollback_database()
        verify_ok = self.verify_databases()

        if decision_ok and rollback_ok and verify_ok:
            logger.info("=" * 80)
            logger.info("✅ ALL DATABASES INITIALIZED SUCCESSFULLY")
            logger.info(f"   Decision DB: {self.decision_db_path}")
            logger.info(f"   Rollback DB: {self.rollback_db_path}")
            logger.info("=" * 80)
            return True
        else:
            logger.error("=" * 80)
            logger.error("❌ DATABASE INITIALIZATION FAILED")
            logger.error("=" * 80)
            return False


if __name__ == "__main__":
    initializer = DatabaseInitializer()
    success = initializer.init_all()
    exit(0 if success else 1)
