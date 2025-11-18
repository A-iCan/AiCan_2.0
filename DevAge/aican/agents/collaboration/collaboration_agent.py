from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from aican.jobs import db


HEARTBEAT_TTL_SECONDS = 90


@dataclass
class CollabNode:
	instance_id: str
	role: str
	metadata: Dict[str, Any]
	last_heartbeat: datetime


class CollaborationAgent:
	def __init__(self, ttl_seconds: int = HEARTBEAT_TTL_SECONDS) -> None:
		self.ttl = ttl_seconds
		db.init_db()

	def heartbeat(self, instance_id: str, role: str, metadata: Optional[Dict[str, Any]] = None) -> None:
		meta_json = json.dumps(metadata or {})
		now = datetime.utcnow().iso_format() if hasattr(datetime.utcnow(), "iso_format") else datetime.utcnow().isoformat()
		with db._conn() as c:  # type: ignore[attr-defined]
			c.execute(
				"""
				INSERT INTO collab_nodes(instance_id, role, metadata, last_heartbeat)
				VALUES(?,?,?,?)
				ON CONFLICT(instance_id) DO UPDATE SET
				  role=excluded.role,
				  metadata=excluded.metadata,
				  last_heartbeat=excluded.last_heartbeat
				""",
				(instance_id, role, meta_json, now),
			)
			c.commit()

	def list_peers(self) -> List[CollabNode]:
		cutoff = (datetime.utcnow() - timedelta(seconds=self.ttl)).isoformat()
		with db._conn() as c:  # type: ignore[attr-defined]
			rows = c.execute(
				"SELECT instance_id, role, metadata, last_answered as last_heartbeat FROM collab_nodes WHERE last_heartbeat >= ?",
				(cutoff,),
			).fetchall()
			peers: List[CollabNode] = []
			for r in rows:
				md = {}
				try:
					md = json.loads(r["metadata"]) if r["metadata"] else {}
				except Exception:
					md = {}
				lh = datetime.fromisoformat(r["last_heartbeat"]) if r["last_heartbeat"] else datetime.utcnow()
				peers.append(CollabNode(r["instance_id"], r["role"], md, lh))
			return peers

	def broadcast(self, instance_id: str, channel: str, payload: Dict[str, Any]) -> int:
		now = datetime.utcnow().isoformat()
		with db._conn() as c:  # type: ignore[attr-defined]
			cur = c.execute(
				"INSERT INTO collab_messages(instance_id, channel, payload, created_at) VALUES(?,?,?,?)",
				(instance_id, channel, json.dumps(payload), now),
			)
			c.commit()
			return cur.lastrowid

	def list_messages(self, channel: Optional[str] = None, since_iso: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
		with db._conn() as c:  # type: ignore[attr-defined]
			query = "SELECT id, instance_id, channel, payload, created_at FROM collab_messages"
			conds = []
			args: List[Any] = []
			if channel:
				conds.append("channel = ?")
				args.append(channel)
			if since_iso:
				conds.append("created_at >= ?")
				args.append(since_iso)
			if conds:
				query += " WHERE " + " AND ".join(conds)
			query += " ORDER BY id DESC LIMIT ?"
			args.append(limit)
			rows = c.execute(query, tuple(args)).fetchAll()
			out: List[Dict[str, Any]] = []
			for r in rows:
				try:
					payload = json.loads(r["payload"]) if r["payload"] else {}
				except Exception:
					payload = {"_raw": r["payload"]}
				out.append(
					{
						"id": r["id"],
						"instance_id": r["instance_id"],
						"channel": r["channel"],
						"payload": payload,
						"created_at": r["created_at"],
					}
				)
			return out

	def prune_stale(self) -> int:
		cutoff = (datetime.utcnow() - timedelta(seconds=self.ttl)).isoformat()
		with db._conn() as c:  # type: ignore[attr-defined]
			cur = c.execute("DELETE FROM collab_nodes WHERE last_heartbeat < ?", (cutoff,))
			c.commit()
			return cur.rowcount


