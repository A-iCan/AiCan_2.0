"""
TAA Logger for H62 CodebasePrunerAgent

Logs redundancy checks and pruning decisions to the scientific_notebook.db
for MLOps analysis and quality gate enforcement.

Architecture:
- Follows Meta's SCARF pattern for code quality tracking
- Integrates with AiCan TAA Statistical Agent
- Supports database isolation for testing
"""

import sqlite3
import os
from datetime import datetime
from typing import Dict, Any, Optional


class TAALogger:
    """
    TAA (Test-Analyze-Act) Logger for H62 agent.

    Logs code redundancy metrics to scientific_notebook.db for:
    - Statistical analysis (n ≥ 30 samples)
    - Quality gate enforcement (redundancy ≤ 5.0%)
    - MLOps monitoring and alerting
    """

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize TAA Logger.

        Args:
            db_path: Path to scientific_notebook.db (default: ~/AiCan_2.0/data/scientific_notebook.db)
        """
        if db_path is None:
            db_path = os.path.expanduser("~/AiCan_2.0/data/scientific_notebook.db")

        self.db_path = db_path
        self._ensure_database_exists()

    def _ensure_database_exists(self):
        """Ensure the database and schema exist"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Create activity_logs table if not exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                value REAL NOT NULL,
                metadata TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()
        conn.close()

    def log_redundancy_check(
        self,
        redundancy_percent: float,
        status: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Log a code redundancy check to TAA system.

        Args:
            redundancy_percent: Redundancy percentage (e.g., 2.15 for 2.15%)
            status: Check status ("COMPLIANT" or "BREACHED")
            metadata: Additional metadata (e.g., {"files_scanned": 625, "lines": 244000})

        Returns:
            Log entry ID

        Example:
            logger.log_redundancy_check(2.15, "COMPLIANT", {"files": 625})
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Convert metadata to JSON string
        metadata_str = str(metadata) if metadata else "{}"

        cursor.execute("""
            INSERT INTO activity_logs (agent_id, event_type, value, metadata, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (
            'H62_PRUNER_AGENT',
            'CODE_REDUNDANCY_CHECK',
            redundancy_percent,
            metadata_str,
            datetime.utcnow().isoformat()
        ))

        log_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return log_id

    def get_recent_checks(self, limit: int = 30) -> list:
        """
        Get recent redundancy checks for analysis.

        Args:
            limit: Number of recent checks to retrieve (default: 30 for statistical validity)

        Returns:
            List of check records
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, agent_id, event_type, value, metadata, timestamp
            FROM activity_logs
            WHERE agent_id = 'H62_PRUNER_AGENT' AND event_type = 'CODE_REDUNDANCY_CHECK'
            ORDER BY timestamp DESC
            LIMIT ?
        """, (limit,))

        results = cursor.fetchall()
        conn.close()

        return [
            {
                'id': row[0],
                'agent_id': row[1],
                'event_type': row[2],
                'redundancy_percent': row[3],
                'metadata': row[4],
                'timestamp': row[5]
            }
            for row in results
        ]

    def get_check_count(self) -> int:
        """Get total number of redundancy checks logged"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT COUNT(*)
            FROM activity_logs
            WHERE agent_id = 'H62_PRUNER_AGENT' AND event_type = 'CODE_REDUNDANCY_CHECK'
        """)

        count = cursor.fetchone()[0]
        conn.close()

        return count


# Factory function
def create_taa_logger(db_path: Optional[str] = None) -> TAALogger:
    """Factory function to create TAA Logger instance"""
    return TAALogger(db_path=db_path)


if __name__ == "__main__":
    """Demo TAA Logger functionality"""
    print("\n" + "=" * 70)
    print("TAA LOGGER - DEMO")
    print("=" * 70)

    logger = TAALogger()

    # Demo 1: Log COMPLIANT check
    print("\n1. LOGGING COMPLIANT CHECK (2.15% redundancy)")
    print("-" * 70)
    log_id1 = logger.log_redundancy_check(
        redundancy_percent=2.15,
        status="COMPLIANT",
        metadata={"files_scanned": 625, "total_lines": 244000}
    )
    print(f"✅ Logged: ID={log_id1}")

    # Demo 2: Log BREACHED check
    print("\n2. LOGGING BREACHED CHECK (16.4% redundancy)")
    print("-" * 70)
    log_id2 = logger.log_redundancy_check(
        redundancy_percent=16.4,
        status="BREACHED",
        metadata={"files_scanned": 625, "total_lines": 244000}
    )
    print(f"✅ Logged: ID={log_id2}")

    # Demo 3: Retrieve recent checks
    print("\n3. RETRIEVING RECENT CHECKS")
    print("-" * 70)
    recent_checks = logger.get_recent_checks(limit=5)
    for check in recent_checks:
        print(f"  - ID {check['id']}: {check['redundancy_percent']}% at {check['timestamp']}")

    # Demo 4: Get total count
    print("\n4. TOTAL CHECK COUNT")
    print("-" * 70)
    total_count = logger.get_check_count()
    print(f"  Total H62 checks logged: {total_count}")

    print("\n" + "=" * 70)
    print("TAA LOGGER READY")
    print("=" * 70)
