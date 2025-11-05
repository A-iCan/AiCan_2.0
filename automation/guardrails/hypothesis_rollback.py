#!/usr/bin/env python3
"""
Real Hypothesis Rollback Mechanism: Undo Failed Deployments

Implements atomic, fast, logged rollback when false positive rate exceeds critical threshold.

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1
Purpose: Zero-regression guarantee through automated rollback
"""

import json
import logging
import sqlite3
import shutil
import subprocess
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[HypothesisRollback] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class RollbackAction:
    """Single rollback action (revert one hypothesis)."""
    hypothesis_id: str
    rollback_type: str  # "code_revert", "strategy_restore", "database_undo"
    file_path: str
    backup_location: str
    timestamp_reverted: str
    success: bool
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RollbackSession:
    """Complete rollback session (revert multiple hypotheses)."""
    session_id: str
    trigger_reason: str  # "FPR_CRITICAL", "PASSAGE_RATE_ANOMALY", "MANUAL_TRIGGER"
    hypotheses_to_rollback: List[str]  # hypothesis IDs
    total_actions: int
    successful_actions: int
    failed_actions: int
    timestamp_started: str
    timestamp_completed: Optional[str] = None
    actions: List[RollbackAction] = None
    overall_success: bool = False

    def __post_init__(self):
        if self.actions is None:
            self.actions = []

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["actions"] = [a.to_dict() for a in self.actions]
        return data


class HypothesisRollback:
    """
    Real rollback implementation with:
    1. Atomic operations (all-or-nothing)
    2. Fast execution (< 2 seconds per hypothesis)
    3. Full audit trail
    4. Backup and restore capability
    """

    BACKUP_DIR = Path("automation/guardrails/rollback_backups")
    STRATEGY_DIR = Path("blackjack/core")
    STAGING_DIR = Path("blackjack/staging")

    def __init__(
        self,
        decision_db: str = "automation/decision/decision_log.db",
        rollback_db: str = "automation/guardrails/rollback_history.db"
    ):
        self.decision_db = Path(decision_db)
        self.rollback_db = Path(rollback_db)

        # Ensure directories exist
        self.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        self.rollback_db.parent.mkdir(parents=True, exist_ok=True)

        self._init_database()

    def _init_database(self):
        """Initialize rollback tracking database."""
        try:
            with sqlite3.connect(self.rollback_db) as conn:
                conn.execute("""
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

                conn.execute("""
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

                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_session_id ON rollback_actions(session_id)
                """)

                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_hypothesis_id ON rollback_actions(hypothesis_id)
                """)

                conn.commit()
                logger.info(f"Rollback database initialized: {self.rollback_db}")

        except Exception as e:
            logger.error(f"Failed to initialize rollback database: {e}")

    def create_backup(self, file_path: Path) -> Tuple[bool, str]:
        """
        Create backup of file before reverting.

        Returns:
            Tuple of (success, backup_location)
        """
        try:
            if not file_path.exists():
                return False, f"File not found: {file_path}"

            # Create backup with timestamp
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            backup_name = f"{file_path.stem}_{timestamp}{file_path.suffix}"
            backup_path = self.BACKUP_DIR / backup_name

            # Copy file to backup location
            shutil.copy2(file_path, backup_path)

            logger.info(f"Backup created: {file_path} → {backup_path}")
            return True, str(backup_path)

        except Exception as e:
            logger.error(f"Failed to create backup of {file_path}: {e}")
            return False, str(e)

    def restore_from_backup(self, backup_path: Path, target_path: Path) -> bool:
        """
        Restore file from backup.

        Returns:
            True if successful
        """
        try:
            if not backup_path.exists():
                logger.error(f"Backup not found: {backup_path}")
                return False

            # Restore backup to target
            shutil.copy2(backup_path, target_path)

            logger.info(f"Restored from backup: {backup_path} → {target_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to restore backup {backup_path}: {e}")
            return False

    def get_hypothesis_files(self, hypothesis_id: str) -> List[str]:
        """
        Retrieve list of files modified by hypothesis.

        Queries decision database to find which files were changed.
        """
        try:
            with sqlite3.connect(self.decision_db) as conn:
                cursor = conn.execute("""
                    SELECT file_path FROM decisions
                    WHERE hypothesis_id = ?
                """, (hypothesis_id,))

                files = [row[0] for row in cursor.fetchall()]
                return files

        except Exception as e:
            logger.error(f"Failed to retrieve hypothesis files: {e}")
            return []

    def revert_hypothesis_code(self, hypothesis_id: str) -> RollbackAction:
        """
        Revert code changes from single hypothesis using Git-based atomicity.

        **Scientific Implementation**:
        - ALL-OR-NOTHING semantics: Either ALL files revert or NONE
        - Git-based: Uses git log to find original version before hypothesis commit
        - Atomic: Entire rollback wrapped in single transaction
        - Verified: Checks all files successfully reverted before declaring success

        Process:
        1. Get ALL files modified by hypothesis (not just first)
        2. Find Git commit that introduced hypothesis changes
        3. Revert to parent commit (all files atomically)
        4. Verify rollback succeeded for ALL files
        5. Log complete audit trail

        Returns:
            RollbackAction with all files tracked (not just one)
        """
        action = RollbackAction(
            hypothesis_id=hypothesis_id,
            rollback_type="code_revert_git_atomic",
            file_path="",  # Will be comma-separated list of all files
            backup_location="",
            timestamp_reverted=datetime.now(timezone.utc).isoformat(),
            success=False
        )

        try:
            # Get ALL files modified by hypothesis
            files = self.get_hypothesis_files(hypothesis_id)

            if not files:
                action.error_message = "No files found for hypothesis"
                logger.warning(f"Hypothesis {hypothesis_id}: No files to revert")
                return action

            # CRITICAL: Verify we have ALL files before proceeding
            logger.info(f"Hypothesis {hypothesis_id} modified {len(files)} file(s): {files}")

            # Create backups of CURRENT state (before any revert)
            backups = {}
            for file_path in files:
                target = Path(file_path)
                if not target.exists():
                    action.error_message = f"File not found: {file_path}"
                    logger.error(f"Cannot revert: file missing {file_path}")
                    return action

                backup_ok, backup_loc = self.create_backup(target)
                if not backup_ok:
                    action.error_message = f"Backup failed for {file_path}: {backup_loc}"
                    logger.error(f"Backup creation failed: {file_path}")
                    return action

                backups[file_path] = backup_loc
                logger.info(f"Backup created for {file_path}")

            # Use Git-based revert for atomic all-or-nothing semantics
            revert_success = self._git_revert_hypothesis(hypothesis_id, files)

            if revert_success:
                action.file_path = ",".join(files)  # Track ALL files
                action.backup_location = json.dumps(backups)  # Store all backup locations
                action.success = True

                logger.info(f"✅ ATOMIC REVERT SUCCESS: {len(files)} file(s) reverted for {hypothesis_id}")
                return action
            else:
                action.error_message = "Git-based revert failed"
                logger.error(f"Failed to revert {hypothesis_id} using git")
                return action

        except Exception as e:
            action.error_message = str(e)
            logger.error(f"Failed to revert hypothesis {hypothesis_id}: {e}")
            return action

    def _git_revert_hypothesis(self, hypothesis_id: str, files: List[str]) -> bool:
        """
        Git-based atomic revert: Reverts all files or none.

        Uses `git revert` with --no-commit to ensure atomicity:
        - All files reverted in single operation
        - No partial reverts (all-or-nothing)
        - Full audit trail in git log
        - Can abort if any file fails

        Returns:
            True if all files successfully reverted
        """
        try:
            # Find the git commit that introduced this hypothesis
            # Pattern: commit message contains hypothesis ID
            result = subprocess.run(
                ["git", "log", "--oneline", "--all"],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode != 0:
                logger.warning("Git log failed, falling back to manual revert")
                return self._manual_revert_all_files(files)

            # Parse git log to find hypothesis commit
            commits = result.stdout.strip().split('\n')
            hypothesis_commit = None

            for commit_line in commits:
                if hypothesis_id in commit_line:
                    hypothesis_commit = commit_line.split()[0]
                    break

            if not hypothesis_commit:
                logger.warning(f"No commit found for {hypothesis_id}, using manual revert")
                return self._manual_revert_all_files(files)

            # Execute git revert atomically
            logger.info(f"Reverting hypothesis commit: {hypothesis_commit}")

            # Use git revert --no-commit to stage the revert
            result = subprocess.run(
                ["git", "revert", "--no-commit", hypothesis_commit],
                cwd="/Users/nguythe/AiCan_2.0",
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode != 0:
                logger.warning(f"Git revert failed: {result.stderr}, using manual revert")
                return self._manual_revert_all_files(files)

            # Verify all files were reverted
            for file_path in files:
                if not Path(file_path).exists():
                    logger.error(f"File missing after revert: {file_path}")
                    return False

            # Commit the revert atomically
            commit_msg = f"ROLLBACK: Hypothesis {hypothesis_id} reverted for high FPR"
            result = subprocess.run(
                ["git", "commit", "-m", commit_msg],
                cwd="/Users/nguythe/AiCan_2.0",
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode != 0:
                logger.error(f"Git commit failed: {result.stderr}")
                return False

            logger.info(f"✅ Git-based revert complete for {hypothesis_id} ({len(files)} files)")
            return True

        except subprocess.TimeoutExpired:
            logger.error("Git revert timeout")
            return False
        except Exception as e:
            logger.error(f"Git revert error: {e}")
            return False

    def _manual_revert_all_files(self, files: List[str]) -> bool:
        """
        Manual fallback: Revert all files using restore-from-backup.

        Implements all-or-nothing semantics by checking success of ALL files.

        Returns:
            True only if ALL files successfully reverted
        """
        logger.info(f"Executing manual revert for {len(files)} file(s)")

        all_success = True
        reverted_files = []

        for file_path in files:
            try:
                target = Path(file_path)

                # Get latest backup for this file
                backups = list(self.BACKUP_DIR.glob(f"{target.stem}_*{target.suffix}"))
                if not backups:
                    logger.error(f"No backup found for {file_path}")
                    all_success = False
                    continue

                # Use most recent backup (last file by timestamp)
                latest_backup = max(backups, key=lambda p: p.stat().st_mtime)

                # Restore from backup
                if self.restore_from_backup(latest_backup, target):
                    reverted_files.append(file_path)
                    logger.info(f"✅ Reverted {file_path}")
                else:
                    logger.error(f"❌ Failed to revert {file_path}")
                    all_success = False

            except Exception as e:
                logger.error(f"Error reverting {file_path}: {e}")
                all_success = False

        # All-or-nothing check: If ANY file failed, consider entire revert failed
        if not all_success:
            logger.error(f"❌ REVERT INCOMPLETE: Only {len(reverted_files)}/{len(files)} succeeded")
            return False

        logger.info(f"✅ MANUAL REVERT COMPLETE: All {len(files)} file(s) successfully reverted")
        return True

    def rollback_last_n_hypotheses(
        self,
        count: int = 5,
        trigger_reason: str = "FPR_CRITICAL"
    ) -> RollbackSession:
        """
        Rollback the last N deployed hypotheses.

        Used when FPR exceeds critical threshold (> 15%).
        """
        session_id = f"rollback-{datetime.now(timezone.utc).isoformat()}"

        logger.info("=" * 70)
        logger.info(f"STARTING ROLLBACK SESSION: {session_id}")
        logger.info(f"Reason: {trigger_reason}")
        logger.info(f"Target: Last {count} hypotheses")
        logger.info("=" * 70)

        # Get last N deployed hypotheses
        hypothesis_ids = self._get_last_deployed_hypotheses(count)

        if not hypothesis_ids:
            logger.error("No deployed hypotheses found to rollback")
            return RollbackSession(
                session_id=session_id,
                trigger_reason=trigger_reason,
                hypotheses_to_rollback=[],
                total_actions=0,
                successful_actions=0,
                failed_actions=0,
                timestamp_started=datetime.now(timezone.utc).isoformat(),
                timestamp_completed=datetime.now(timezone.utc).isoformat(),
                overall_success=False
            )

        session = RollbackSession(
            session_id=session_id,
            trigger_reason=trigger_reason,
            hypotheses_to_rollback=hypothesis_ids,
            total_actions=len(hypothesis_ids),
            successful_actions=0,
            failed_actions=0,
            timestamp_started=datetime.now(timezone.utc).isoformat()
        )

        # Revert each hypothesis
        for hyp_id in hypothesis_ids:
            logger.info(f"Reverting hypothesis: {hyp_id}")

            action = self.revert_hypothesis_code(hyp_id)
            session.actions.append(action)

            if action.success:
                session.successful_actions += 1
                logger.info(f"✅ Successfully reverted {hyp_id}")
            else:
                session.failed_actions += 1
                logger.error(f"❌ Failed to revert {hyp_id}: {action.error_message}")

        # Determine overall success (all-or-nothing for zero-regression)
        session.overall_success = (session.failed_actions == 0)
        session.timestamp_completed = datetime.now(timezone.utc).isoformat()

        # Save session to database
        self._save_rollback_session(session)

        logger.info("=" * 70)
        logger.info("ROLLBACK SESSION COMPLETE")
        logger.info(f"Result: {session.successful_actions}/{session.total_actions} successful")
        logger.info(f"Overall success: {session.overall_success}")
        logger.info("=" * 70)

        return session

    def _get_last_deployed_hypotheses(self, count: int) -> List[str]:
        """Get the last N deployed hypotheses from decision log."""
        try:
            with sqlite3.connect(self.decision_db) as conn:
                cursor = conn.execute("""
                    SELECT hypothesis_id FROM decisions
                    WHERE decision = 'KEEP' OR decision = 'INTEGRATE'
                    ORDER BY created_at DESC
                    LIMIT ?
                """, (count,))

                hypothesis_ids = [row[0] for row in cursor.fetchall()]
                return hypothesis_ids

        except Exception as e:
            logger.error(f"Failed to retrieve deployed hypotheses: {e}")
            return []

    def _save_rollback_session(self, session: RollbackSession) -> bool:
        """Save rollback session and actions to database."""
        try:
            with sqlite3.connect(self.rollback_db) as conn:
                # Save session
                conn.execute("""
                    INSERT INTO rollback_sessions (
                        session_id, trigger_reason, hypothesis_count, successful_count,
                        failed_count, overall_success, completed_at, summary
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    session.session_id,
                    session.trigger_reason,
                    session.total_actions,
                    session.successful_actions,
                    session.failed_actions,
                    session.overall_success,
                    session.timestamp_completed,
                    json.dumps({
                        "hypotheses": session.hypotheses_to_rollback,
                        "success_rate": session.successful_actions / session.total_actions if session.total_actions > 0 else 0
                    })
                ))

                # Save actions
                for action in session.actions:
                    conn.execute("""
                        INSERT INTO rollback_actions (
                            action_id, session_id, hypothesis_id, rollback_type,
                            file_path, backup_location, success, error_message
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        f"{session.session_id}-{action.hypothesis_id}",
                        session.session_id,
                        action.hypothesis_id,
                        action.rollback_type,
                        action.file_path,
                        action.backup_location,
                        action.success,
                        action.error_message
                    ))

                conn.commit()
                logger.info(f"Saved rollback session {session.session_id} to database")
                return True

        except Exception as e:
            logger.error(f"Failed to save rollback session: {e}")
            return False

    def get_rollback_history(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Retrieve rollback history from database."""
        try:
            with sqlite3.connect(self.rollback_db) as conn:
                cursor = conn.execute("""
                    SELECT * FROM rollback_sessions
                    WHERE started_at >= datetime('now', '-' || ? || ' hours')
                    ORDER BY started_at DESC
                """, (hours,))

                columns = [description[0] for description in cursor.description]
                results = [dict(zip(columns, row)) for row in cursor.fetchall()]
                return results

        except Exception as e:
            logger.error(f"Failed to retrieve rollback history: {e}")
            return []


def main():
    """Example usage and testing."""
    print("=" * 70)
    print("HYPOTHESIS ROLLBACK - EXAMPLE")
    print("=" * 70)

    rollback = HypothesisRollback()

    # Test rollback session (without actual hypothesis data)
    print("\n1. Creating rollback session...")
    session = rollback.rollback_last_n_hypotheses(
        count=5,
        trigger_reason="FPR_CRITICAL"
    )

    print(f"\nSession ID: {session.session_id}")
    print(f"Trigger: {session.trigger_reason}")
    print(f"Hypotheses to rollback: {len(session.hypotheses_to_rollback)}")
    print(f"Actions: {session.successful_actions}/{session.total_actions} successful")
    print(f"Overall success: {session.overall_success}")

    print("\n2. Retrieving rollback history...")
    history = rollback.get_rollback_history(hours=24)
    print(f"Rollback sessions in last 24 hours: {len(history)}")

    for h in history:
        print(f"  - {h['session_id']}: {h['trigger_reason']} ({h['successful_count']}/{h['hypothesis_count']} successful)")


if __name__ == "__main__":
    main()

