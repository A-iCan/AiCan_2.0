from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, Optional
from datetime import datetime


class ScientificNotebookLogger:
	"""
	Minimal writer for the Scientific Notebook, aligned to the read-only API schema.
	Writes to an `activities` table with correlation_id for cross-agent tracing.
	"""

	DB_PATH: Path = Path("/Users/nguythe/DevAge/scientific_notebook.db")

	def __init__(self, db_path: Optional[str] = None) -> None:
		self.db_path = Path(db_path) if db_path else self.DB_PATH
		self._ensure_schema()

	def _ensure_schema(self) -> None:
		self.db_path.parent.mkdir(parents=True, exist_ok=True)
		with sqlite3.connect(str(self.db_path)) as conn:
			cur = conn.cursor()
			cur.execute(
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
					correlation_id TEXT
				)
				"""
			)
			conn.commit()

	def log_activity(
		self,
		*,
		agent_id: str,
		action_type: str,
		action_detail: Optional[str] = None,
		status: Optional[str] = None,
		result: Optional[Dict[str, Any]] = None,
		agent_name: Optional[str] = None,
		correlation_id: Optional[str] = None,
	) -> None:
		ts = datetime.utcnow().isoformat()
		with sqlite3.connect(str(self.db_path)) as conn:
			cur = conn.cursor()
			cur.execute(
				"""
				INSERT INTO activities (timestamp, agent_id, agent_name, action_type, action_detail, status, result, correlation_id)
				VALUES (?, ?, ?, ?, ?, ?, ?, ?)
				""",
				(
					ts,
					agent_id,
					agent_name,
					action_type,
					action_detail,
					status,
					json.dumps(result) if result is not None else None,
					correlation_id,
				),
			)
			conn.commit()


