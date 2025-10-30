#!/usr/bin/env python3
"""
Scientific Notebook Consolidation Script
Unified activity logging system for TAA1 autonomous analysis

Purpose:
- Consolidate scattered activity logs into single unified database
- Enable TAA1 to read and analyze complete system activities
- Provide verbatim record of all agent actions with timestamps
- Support TAA1 improvement recommendations

Architecture:
- SQLite database for efficiency and portability
- Structured schema with agent, action, timestamp, details
- Indexed for fast queries by agent, time range, action type
- Append-only semantics with audit trail
"""

import json
import logging
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class ScientificNotebook:
    """Unified Scientific Notebook database for TAA1 analysis"""

    DB_PATH = Path("/Users/nguythe/DevAge/scientific_notebook.db")

    # Source logs to consolidate
    SOURCE_LOGS = [
        "/Users/nguythe/DevAge/scientist.log",
        "/Users/nguythe/DevAge/statistician.log",
        "/Users/nguythe/DevAge/taa_advisory.log",
        "/Users/nguythe/DevAge/bus/message_bus.jsonl",
    ]

    def __init__(self):
        """Initialize Scientific Notebook database"""
        self.db_path = self.DB_PATH
        self.conn = None
        self.cursor = None

    def connect(self):
        """Connect to database, create if not exists"""
        try:
            self.conn = sqlite3.connect(str(self.db_path))
            self.cursor = self.conn.cursor()
            logger.info(f"Connected to Scientific Notebook: {self.db_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            return False

    def create_schema(self):
        """Create database schema for activity logging"""
        try:
            # Main activity log table
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS activities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    agent_name TEXT,
                    action_type TEXT NOT NULL,
                    action_detail TEXT,
                    status TEXT,
                    result TEXT,
                    metadata TEXT,
                    source_file TEXT,
                    correlation_id TEXT,
                    UNIQUE(timestamp, agent_id, action_type, source_file)
                )
            """
            )

            # Create indices for fast queries
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON activities(timestamp)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_agent_id ON activities(agent_id)")
            self.cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_action_type ON activities(action_type)"
            )
            self.cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_agent_timestamp ON activities(agent_id, timestamp)"
            )

            # Metrics/Summary table
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    metric_value REAL,
                    agent_id TEXT,
                    metadata TEXT,
                    UNIQUE(timestamp, metric_name, agent_id)
                )
            """
            )

            # Consolidation log table
            self.cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS consolidation_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    source_file TEXT NOT NULL,
                    lines_imported INTEGER,
                    status TEXT,
                    error_message TEXT
                )
            """
            )

            self.conn.commit()
            logger.info("Database schema created successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to create schema: {e}")
            return False

    def import_scientist_log(self, filepath: str) -> int:
        """Import scientist.log entries"""
        count = 0
        try:
            with open(filepath, "r") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        # Parse log line: timestamp - action detail
                        # Example: 2025-10-09 22:24:15,123 - scientist - INFO - Analysis complete
                        match = re.match(
                            r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),(\d+) - (\w+) - (\w+) - (.*)$",
                            line,
                        )
                        if match:
                            timestamp_str = f"{match.group(1)}.{match.group(2)}"
                            agent_name = match.group(3)
                            level = match.group(4)
                            detail = match.group(5)

                            self.cursor.execute(
                                """
                                INSERT OR IGNORE INTO activities
                                (timestamp, agent_id, agent_name, action_type, action_detail, status, source_file)
                                VALUES (?, ?, ?, ?, ?, ?, ?)
                            """,
                                (
                                    timestamp_str,
                                    "TAA_SCIENTIST",
                                    agent_name,
                                    level,
                                    detail,
                                    "logged",
                                    "scientist.log",
                                ),
                            )
                            count += 1
                    except Exception as e:
                        logger.debug(f"Skipped line {line_num} in {filepath}: {e}")
                        continue

            self.conn.commit()
            logger.info(f"Imported {count} entries from {filepath}")
            self._log_consolidation(filepath, count, "success")
            return count
        except Exception as e:
            logger.error(f"Failed to import {filepath}: {e}")
            self._log_consolidation(filepath, 0, "error", str(e))
            return 0

    def import_statistician_log(self, filepath: str) -> int:
        """Import statistician.log entries"""
        count = 0
        try:
            with open(filepath, "r") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        match = re.match(
                            r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),(\d+) - (\w+) - (\w+) - (.*)$",
                            line,
                        )
                        if match:
                            timestamp_str = f"{match.group(1)}.{match.group(2)}"
                            agent_name = match.group(3)
                            level = match.group(4)
                            detail = match.group(5)

                            self.cursor.execute(
                                """
                                INSERT OR IGNORE INTO activities
                                (timestamp, agent_id, agent_name, action_type, action_detail, status, source_file)
                                VALUES (?, ?, ?, ?, ?, ?, ?)
                            """,
                                (
                                    timestamp_str,
                                    "TAA_STATISTICIAN",
                                    agent_name,
                                    level,
                                    detail,
                                    "logged",
                                    "statistician.log",
                                ),
                            )
                            count += 1
                    except Exception as e:
                        logger.debug(f"Skipped line {line_num}: {e}")
                        continue

            self.conn.commit()
            logger.info(f"Imported {count} entries from {filepath}")
            self._log_consolidation(filepath, count, "success")
            return count
        except Exception as e:
            logger.error(f"Failed to import {filepath}: {e}")
            self._log_consolidation(filepath, 0, "error", str(e))
            return 0

    def import_taa_advisory_log(self, filepath: str) -> int:
        """Import taa_advisory.log entries"""
        count = 0
        try:
            with open(filepath, "r") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        match = re.match(
                            r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),(\d+) - ([\w_]+) - (\w+) - (.*)$",
                            line,
                        )
                        if match:
                            timestamp_str = f"{match.group(1)}.{match.group(2)}"
                            component = match.group(3)
                            level = match.group(4)
                            detail = match.group(5)

                            self.cursor.execute(
                                """
                                INSERT OR IGNORE INTO activities
                                (timestamp, agent_id, agent_name, action_type, action_detail, status, source_file)
                                VALUES (?, ?, ?, ?, ?, ?, ?)
                            """,
                                (
                                    timestamp_str,
                                    f"TAA_{component.upper()}",
                                    component,
                                    level,
                                    detail,
                                    "logged",
                                    "taa_advisory.log",
                                ),
                            )
                            count += 1
                    except Exception as e:
                        logger.debug(f"Skipped line {line_num}: {e}")
                        continue

            self.conn.commit()
            logger.info(f"Imported {count} entries from {filepath}")
            self._log_consolidation(filepath, count, "success")
            return count
        except Exception as e:
            logger.error(f"Failed to import {filepath}: {e}")
            self._log_consolidation(filepath, 0, "error", str(e))
            return 0

    def import_bus_messages(self, filepath: str) -> int:
        """Import message_bus.jsonl entries"""
        count = 0
        try:
            with open(filepath, "r") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        msg = json.loads(line)
                        timestamp = msg.get("timestamp", datetime.now().isoformat())
                        agent_id = msg.get("from", "UNKNOWN")
                        action_type = msg.get("type", "message")
                        correlation_id = msg.get("correlation_id", "")

                        # Extract key details
                        detail_parts = []
                        if msg.get("content"):
                            detail_parts.append(msg.get("content", "")[:200])
                        if msg.get("directive"):
                            detail_parts.append(f"Directive: {msg.get('directive', '')}")
                        action_detail = (
                            " | ".join(detail_parts) if detail_parts else json.dumps(msg)[:200]
                        )

                        self.cursor.execute(
                            """
                            INSERT OR IGNORE INTO activities
                            (timestamp, agent_id, action_type, action_detail, status, source_file, correlation_id, metadata)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                            (
                                timestamp,
                                agent_id,
                                action_type,
                                action_detail,
                                "communicated",
                                "message_bus.jsonl",
                                correlation_id,
                                json.dumps(msg)[:500],
                            ),
                        )
                        count += 1
                    except json.JSONDecodeError:
                        logger.debug(f"Skipped invalid JSON at line {line_num}")
                        continue
                    except Exception as e:
                        logger.debug(f"Skipped line {line_num}: {e}")
                        continue

            self.conn.commit()
            logger.info(f"Imported {count} bus messages from {filepath}")
            self._log_consolidation(filepath, count, "success")
            return count
        except Exception as e:
            logger.error(f"Failed to import bus messages: {e}")
            self._log_consolidation(filepath, 0, "error", str(e))
            return 0

    def _log_consolidation(
        self, source_file: str, lines_count: int, status: str, error: Optional[str] = None
    ):
        """Log consolidation operation"""
        try:
            self.cursor.execute(
                """
                INSERT INTO consolidation_log (timestamp, source_file, lines_imported, status, error_message)
                VALUES (?, ?, ?, ?, ?)
            """,
                (datetime.now().isoformat(), source_file, lines_count, status, error),
            )
            self.conn.commit()
        except Exception as e:
            logger.debug(f"Failed to log consolidation: {e}")

    def consolidate_all(self) -> Dict[str, Any]:
        """Consolidate all source logs into unified database"""
        logger.info("=" * 70)
        logger.info("SCIENTIFIC NOTEBOOK CONSOLIDATION - STARTING")
        logger.info("=" * 70)

        results = {
            "scientist_log": 0,
            "statistician_log": 0,
            "taa_advisory_log": 0,
            "bus_messages": 0,
            "total": 0,
            "success": False,
            "errors": [],
        }

        try:
            # Connect and create schema
            if not self.connect():
                results["errors"].append("Failed to connect to database")
                return results

            if not self.create_schema():
                results["errors"].append("Failed to create schema")
                return results

            # Import each source
            logger.info("\n1. Importing scientist.log...")
            results["scientist_log"] = self.import_scientist_log(
                "/Users/nguythe/DevAge/scientist.log"
            )

            logger.info("\n2. Importing statistician.log...")
            results["statistician_log"] = self.import_statistician_log(
                "/Users/nguythe/DevAge/statistician.log"
            )

            logger.info("\n3. Importing taa_advisory.log...")
            results["taa_advisory_log"] = self.import_taa_advisory_log(
                "/Users/nguythe/DevAge/taa_advisory.log"
            )

            logger.info("\n4. Importing message_bus.jsonl...")
            results["bus_messages"] = self.import_bus_messages(
                "/Users/nguythe/DevAge/bus/message_bus.jsonl"
            )

            # Calculate total
            results["total"] = (
                results["scientist_log"]
                + results["statistician_log"]
                + results["taa_advisory_log"]
                + results["bus_messages"]
            )

            results["success"] = True

            logger.info("\n" + "=" * 70)
            logger.info("CONSOLIDATION COMPLETE")
            logger.info("=" * 70)
            logger.info(f"Scientist Log:     {results['scientist_log']:6d} entries")
            logger.info(f"Statistician Log:  {results['statistician_log']:6d} entries")
            logger.info(f"TAA Advisory Log:  {results['taa_advisory_log']:6d} entries")
            logger.info(f"Bus Messages:      {results['bus_messages']:6d} entries")
            logger.info(f"{'─' * 40}")
            logger.info(f"TOTAL:             {results['total']:6d} entries")
            logger.info(f"Database:          {self.db_path}")
            logger.info("=" * 70)

            return results

        except Exception as e:
            logger.error(f"Consolidation failed: {e}")
            results["errors"].append(str(e))
            return results
        finally:
            if self.conn:
                self.conn.close()

    def verify_database(self) -> Dict[str, Any]:
        """Verify consolidated database integrity"""
        stats = {}
        try:
            if not self.connect():
                return {"error": "Failed to connect"}

            # Count total activities
            self.cursor.execute("SELECT COUNT(*) FROM activities")
            stats["total_activities"] = self.cursor.fetchone()[0]

            # Count by agent
            self.cursor.execute(
                "SELECT agent_id, COUNT(*) FROM activities GROUP BY agent_id ORDER BY COUNT(*) DESC"
            )
            stats["by_agent"] = {row[0]: row[1] for row in self.cursor.fetchall()}

            # Count by action type
            self.cursor.execute("SELECT action_type, COUNT(*) FROM activities GROUP BY action_type")
            stats["by_action_type"] = {row[0]: row[1] for row in self.cursor.fetchall()}

            # Count by source
            self.cursor.execute("SELECT source_file, COUNT(*) FROM activities GROUP BY source_file")
            stats["by_source"] = {row[0]: row[1] for row in self.cursor.fetchall()}

            # Date range
            self.cursor.execute("SELECT MIN(timestamp), MAX(timestamp) FROM activities")
            row = self.cursor.fetchone()
            stats["date_range"] = {"start": row[0], "end": row[1]} if row[0] else {}

            logger.info("\nDATABASE VERIFICATION")
            logger.info("=" * 70)
            logger.info(f"Total Activities: {stats['total_activities']}")
            logger.info(f"\nBy Agent:")
            for agent, count in sorted(stats["by_agent"].items(), key=lambda x: x[1], reverse=True)[
                :10
            ]:
                logger.info(f"  {agent:30s}: {count:6d}")
            logger.info(
                f"\nDate Range: {stats['date_range'].get('start', 'N/A')} to {stats['date_range'].get('end', 'N/A')}"
            )
            logger.info("=" * 70)

            return stats

        except Exception as e:
            logger.error(f"Verification failed: {e}")
            return {"error": str(e)}
        finally:
            if self.conn:
                self.conn.close()


def main():
    """Main entry point"""
    notebook = ScientificNotebook()

    # Run consolidation
    results = notebook.consolidate_all()

    if results["success"]:
        # Verify database
        verification = notebook.verify_database()

        # Print summary
        print("\n" + "=" * 70)
        print("SCIENTIFIC NOTEBOOK CONSOLIDATION - SUMMARY")
        print("=" * 70)
        print(f"Status: {'✅ SUCCESS' if results['success'] else '❌ FAILED'}")
        print(f"Total Entries Consolidated: {results['total']}")
        print(f"Database Location: {notebook.db_path}")
        print(f"\nEntries by Source:")
        print(f"  scientist.log:        {results['scientist_log']:6d}")
        print(f"  statistician.log:     {results['statistician_log']:6d}")
        print(f"  taa_advisory.log:     {results['taa_advisory_log']:6d}")
        print(f"  message_bus.jsonl:    {results['bus_messages']:6d}")
        print("=" * 70)

        return 0
    else:
        print(f"\n❌ Consolidation failed: {results['errors']}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
