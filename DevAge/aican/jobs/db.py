from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Tuple

DB_PATH = os.environ.get("AICAN_JOBS_DB", "jobs.db")


def _conn() -> sqlite3.Connection:
	conn = sqlite3.connect(DB_PATH, check_same_thread=False)
	conn.row_factory = sqlite3.Row
	return conn


def init_db() -> None:
	with _conn() as c:
		c.execute(
			"""
			CREATE TABLE IF NOT EXISTS jobs (
				task_id TEXT PRIMARY KEY,
				status TEXT,
				last_run TEXT,
				next_run TEXT
			)
			"""
		)
		c.execute(
			"""
			CREATE TABLE IF NOT EXISTS lead_queue (
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				email TEXT NOT NULL,
				payload TEXT,
				enqueued_at TEXT
			)
			"""
		)
		c.commit()

		# Collaboration registry
		c.execute(
			"""
			CREATE TABLE IF NOT EXISTS collab_nodes (
				instance_id TEXT PRIMARY KEY,
				role TEXT,
				metadata TEXT,
				last_heartbeat TEXT
			)
			"""
		)
		c.execute(
			"""
			CREATE TABLE IF NOT EXISTS collab_messages (
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				instance_id TEXT,
				channel TEXT,
				payload TEXT,
				created_at TEXT
			)
			"""
		)
		c.commit()


def upsert_job(task_id: str, status: str, last_run: datetime | None, next_run: datetime | None) -> None:
	with _conn() as c:
		c.execute(
			"""
			INSERT INTO jobs(task_id, status, last_run, next_run)
			VALUES(?,?,?,?)
			ON CONFLICT(task_id) DO UPDATE SET
				status=excluded.status,
				last_run=excluded.last_run,
				next_run=excluded.next_run
			""",
			(
				task_id,
				status,
				last_run.isoformat() if last_run else None,
				next_run.isoformat() if next_run else None,
			),
		)
		c.commit()


def list_jobs() -> List[Dict[str, Any]]:
	with _conn() as c:
		rows = c.execute("SELECT task_id, status, last_run, next_run FROM jobs").fetchall()
		return [dict(r) for r in rows]


def enqueue_lead(email: str, payload: str | None = None) -> None:
	with _conn() as c:
		c.execute(
			"INSERT INTO lead_queue(email, payload, enqueued_at) VALUES(?,?,?)",
			(email, payload or "", datetime.utcnow().isoformat()),
		)
		c.commit()


def pop_lead() -> Tuple[int, str] | None:
	with _conn() as c:
		row = c.execute("SELECT id, email FROM lead_queue ORDER BY id LIMIT 1").fetchone()
		if not row:
			return None
		c.execute("DELETE FROM lead_queue WHERE id=?", (row["id"],))
		c.commit()
		return (row["id"], row["email"])


