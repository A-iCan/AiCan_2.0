#!/usr/bin/env python3
"""
MLP Orchestrator with launchd supervision, idempotency, backoff
Based on:
- AWS Builders Library: Exponential backoff with full jitter
- Apple launchd: KeepAlive + ThrottleInterval
- Google SRE: Graceful degradation patterns
"""
import time, signal, sys, sqlite3, json, random, math
from pathlib import Path
from datetime import datetime
import sys
sys.path.insert(0, str(Path.home() / "DevAge/s23g/agents"))
from handoff_validate import validated_handoff

BASE = Path.home() / "DevAge/s23g"
DB_PATH = BASE / "bus/orchestrator.db"
HEARTBEAT_LOG = BASE / "monitors/orchestrator_heartbeat.jsonl"

class Orchestrator:
    def __init__(self):
        self.running = True
        self.db = self._init_db()
        signal.signal(signal.SIGTERM, self._shutdown)
        signal.signal(signal.SIGINT, self._shutdown)

    def _init_db(self):
        """Initialize SQLite with WAL mode (crash-safe)"""
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(DB_PATH, isolation_level=None)
        conn.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                status TEXT,
                created_at TEXT,
                completed_at TEXT
            )
        """)
        return conn

    def _shutdown(self, signum, frame):
        """Graceful shutdown handler"""
        print(f"[Orchestrator] Received signal {signum}, shutting down...")
        self.running = False
        self.db.close()
        sys.exit(0)

    def _backoff(self, attempt: int, base_ms=100, max_ms=60000):
        """Exponential backoff with full jitter (AWS pattern)"""
        temp = min(max_ms, base_ms * (2 ** attempt))
        sleep_ms = temp / 2 + random.uniform(0, temp / 2)
        time.sleep(sleep_ms / 1000.0)

    def _heartbeat(self):
        """Log heartbeat for monitoring"""
        HEARTBEAT_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(HEARTBEAT_LOG, 'a') as f:
            f.write(json.dumps({
                "ts": datetime.utcnow().isoformat() + "Z",
                "status": "alive"
            }) + "\n")

    def process_task(self, task_id: str):
        """Process single task with idempotency"""
        # Check if already processed
        cursor = self.db.execute("SELECT status FROM tasks WHERE id=?", (task_id,))
        row = cursor.fetchone()
        if row and row[0] == 'completed':
            print(f"[Orchestrator] Task {task_id} already completed (idempotent)")
            return

        # Process task (example: email -> research handoff)
        try:
            validated_handoff("email", "research", {"task_id": task_id})

            # Mark complete
            now = datetime.utcnow().isoformat() + "Z"
            if row:
                self.db.execute("UPDATE tasks SET status='completed', completed_at=? WHERE id=?", (now, task_id))
            else:
                self.db.execute("INSERT INTO tasks VALUES (?,?,?,?)", (task_id, 'completed', now, now))
            print(f"[Orchestrator] Task {task_id} completed")
        except Exception as e:
            print(f"[Orchestrator] Task {task_id} failed: {e}")
            raise

    def run(self):
        """Main orchestrator loop"""
        print("[Orchestrator] Starting main loop...")
        attempt = 0

        while self.running:
            try:
                self._heartbeat()

                # Example: process pending tasks from queue
                # In production, this would fetch from actual task queue
                task_id = f"task_{int(time.time())}"
                self.process_task(task_id)

                attempt = 0  # Reset backoff on success
                time.sleep(5)  # Poll interval
            except Exception as e:
                print(f"[Orchestrator] Error: {e}")
                attempt += 1
                self._backoff(attempt)

if __name__ == "__main__":
    orch = Orchestrator()
    orch.run()
