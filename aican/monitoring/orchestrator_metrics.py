#!/usr/bin/env python3
"""
Simple SQLite-backed persistence for orchestrator phase metrics and summaries.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict


@dataclass
class PhaseRecord:
    workflow_id: str
    phase: str
    duration: float
    status: str
    timestamp: str  # ISO string


class OrchestratorMetricsDB:
    def __init__(self, db_path: str = "orchestrator_metrics.db"):
        self.db_path = str(Path(__file__).resolve().parents[3] / db_path)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS phase_metrics (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  workflow_id TEXT NOT NULL,
                  phase TEXT NOT NULL,
                  duration REAL NOT NULL,
                  status TEXT NOT NULL,
                  ts TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_phase_ts ON phase_metrics(phase, ts)"
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS verification_events (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  workflow_id TEXT NOT NULL,
                  phase TEXT NOT NULL,
                  severity TEXT NOT NULL,
                  violations TEXT NOT NULL,
                  ts TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS llm_cost_ledger (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  provider TEXT NOT NULL,
                  family TEXT NOT NULL,
                  model TEXT NOT NULL,
                  phase TEXT NOT NULL,
                  workflow_id TEXT NOT NULL,
                  tokens_in INTEGER NOT NULL,
                  tokens_out INTEGER NOT NULL,
                  cost REAL NOT NULL,
                  ts TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_cost_ts ON llm_cost_ledger(provider, ts)"
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS approval_events (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  workflow_id TEXT NOT NULL,
                  environment TEXT NOT NULL,
                  requires_approval INTEGER NOT NULL,
                  approved INTEGER,
                  escalated INTEGER,
                  approved_by TEXT,
                  status TEXT NOT NULL,
                  reason TEXT,
                  score REAL,
                  ts TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_approval_wf ON approval_events(workflow_id, environment, ts)"
            )

    def record_phase(
        self, workflow_id: str, phase: str, duration: float, status: str, timestamp: str
    ) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO phase_metrics (workflow_id, phase, duration, status, ts) VALUES (?, ?, ?, ?, ?)",
                (workflow_id, phase, duration, status, timestamp),
            )

    def summary(self, last_n: int = 100) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(
                """
                SELECT phase,
                       COUNT(*) as count,
                       AVG(duration) as avg_s,
                       MAX(duration) as max_s,
                       MIN(duration) as min_s
                FROM (
                  SELECT * FROM phase_metrics ORDER BY id DESC LIMIT ?
                ) t
                GROUP BY phase
                """,
                (last_n,),
            )
            rows = cur.fetchall()
            return {
                r[0]: {
                    "count": r[1],
                    "avg_s": r[2] or 0.0,
                    "max_s": r[3] or 0.0,
                    "min_s": r[4] or 0.0,
                }
                for r in rows
            }

    def record_verification_event(
        self,
        workflow_id: str,
        phase: str,
        severity: str,
        violations: str,
        timestamp: str,
    ) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO verification_events (workflow_id, phase, severity, violations, ts) VALUES (?, ?, ?, ?, ?)",
                (workflow_id, phase, severity, violations, timestamp),
            )

    def verification_summary(self, last_n: int = 100) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(
                """
                SELECT phase,
                       COUNT(*) as events,
                       SUM(CASE WHEN severity IN ('error','critical','fatal') THEN 1 ELSE 0 END) as severe
                FROM (
                  SELECT * FROM verification_events ORDER BY id DESC LIMIT ?
                ) t
                GROUP BY phase
                """,
                (last_n,),
            )
            rows = cur.fetchall()
            return {r[0]: {"events": r[1], "severe": r[2]} for r in rows}

    def record_llm_cost(
        self,
        *,
        provider: str,
        family: str,
        model: str,
        phase: str,
        workflow_id: str,
        tokens_in: int,
        tokens_out: int,
        cost: float,
        timestamp: str,
    ) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO llm_cost_ledger
                (provider, family, model, phase, workflow_id, tokens_in, tokens_out, cost, ts)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    provider,
                    family,
                    model,
                    phase,
                    workflow_id,
                    int(tokens_in),
                    int(tokens_out),
                    float(cost),
                    timestamp,
                ),
            )

    def cost_summary_last_days(self, days: int = 30) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            cutoff = (datetime.now() - timedelta(days=days)).isoformat()
            cur = conn.execute(
                """
                SELECT provider, family, model, COUNT(*) as uses, SUM(cost) as total_cost,
                       SUM(tokens_in) as total_in, SUM(tokens_out) as total_out
                FROM llm_cost_ledger
                WHERE ts >= ?
                GROUP BY provider, family, model
                ORDER BY total_cost DESC
                """,
                (cutoff,),
            )
            rows = cur.fetchall()
            out: Dict[str, Any] = {}
            for provider, family, model, uses, total_cost, total_in, total_out in rows:
                key = provider
                prov = out.setdefault(
                    key,
                    {
                        "family": family,
                        "models": {},
                        "total_cost": 0.0,
                        "uses": 0,
                        "total_in": 0,
                        "total_out": 0,
                    },
                )
                prov["models"][model] = {
                    "uses": uses,
                    "total_cost": total_cost or 0.0,
                    "total_in": total_in or 0,
                    "total_out": total_out or 0,
                }
                prov["total_cost"] += float(total_cost or 0.0)
                prov["uses"] += int(uses or 0)
                prov["total_in"] += int(total_in or 0)
                prov["total_out"] += int(total_out or 0)
            return out

    def record_approval_event(
        self,
        *,
        workflow_id: str,
        environment: str,
        requires_approval: bool,
        approved: bool | None,
        escalated: bool | None,
        approved_by: str | None,
        status: str,
        timestamp: str,
        reason: str | None = None,
        score: float | None = None,
    ) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO approval_events
                (workflow_id, environment, requires_approval, approved, escalated, approved_by, status, reason, score, ts)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    workflow_id,
                    environment,
                    1 if requires_approval else 0,
                    None if approved is None else (1 if approved else 0),
                    None if escalated is None else (1 if escalated else 0),
                    approved_by,
                    status,
                    reason,
                    score,
                    timestamp,
                ),
            )

    def approval_summary_last_n(self, last_n: int = 100) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(
                """
                SELECT environment,
                       COUNT(*) as events,
                       SUM(CASE WHEN status = 'approved' THEN 1 ELSE 0 END) as approved,
                       SUM(CASE WHEN status = 'denied' THEN 1 ELSE 0 END) as denied,
                       SUM(CASE WHEN status = 'escalated_to_user' THEN 1 ELSE 0 END) as escalated
                FROM (
                  SELECT * FROM approval_events ORDER BY id DESC LIMIT ?
                ) t
                GROUP BY environment
                ORDER BY events DESC
                """,
                (last_n,),
            )
            rows = cur.fetchall()
            out: Dict[str, Any] = {}
            for env, events, approved, denied, escalated in rows:
                out[env] = {
                    "events": int(events or 0),
                    "approved": int(approved or 0),
                    "denied": int(denied or 0),
                    "escalated": int(escalated or 0),
                }
            return out

    def approval_events_last_n(
        self, last_n: int = 100, env: str | None = None, status: str | None = None
    ) -> list[dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            base_cols = [
                "workflow_id",
                "environment",
                "requires_approval",
                "approved",
                "escalated",
                "approved_by",
                "status",
                "reason",
                "score",
                "ts",
            ]
            where = []
            params: list[Any] = []
            if env:
                where.append("environment = ?")
                params.append(env)
            if status:
                where.append("status = ?")
                params.append(status)
            order_limit = " ORDER BY id DESC LIMIT ?"
            params.append(int(last_n))

            # Try new schema first; fallback to legacy without reason/score
            try:
                base = "SELECT " + ", ".join(base_cols) + " FROM approval_events"
                if where:
                    base += " WHERE " + " AND ".join(where)
                cur = conn.execute(base + order_limit, tuple(params))
                rows = cur.fetchall()
                out = []
                for (
                    wf,
                    environment,
                    req,
                    appr,
                    esc,
                    appr_by,
                    st,
                    reason,
                    score,
                    ts,
                ) in rows:
                    out.append(
                        {
                            "workflow_id": wf,
                            "environment": environment,
                            "requires_approval": bool(req),
                            "approved": None if appr is None else bool(appr),
                            "escalated": None if esc is None else bool(esc),
                            "approved_by": appr_by,
                            "status": st,
                            "reason": reason,
                            "score": score,
                            "timestamp": ts,
                        }
                    )
                return out
            except sqlite3.OperationalError:
                legacy_cols = [
                    "workflow_id",
                    "environment",
                    "requires_approval",
                    "approved",
                    "escalated",
                    "approved_by",
                    "status",
                    "ts",
                ]
                base = "SELECT " + ", ".join(legacy_cols) + " FROM approval_events"
                if where:
                    base += " WHERE " + " AND ".join(where)
                cur = conn.execute(base + order_limit, tuple(params))
                rows = cur.fetchall()
                out = []
                for wf, environment, req, appr, esc, appr_by, st, ts in rows:
                    out.append(
                        {
                            "workflow_id": wf,
                            "environment": environment,
                            "requires_approval": bool(req),
                            "approved": None if appr is None else bool(appr),
                            "escalated": None if esc is None else bool(esc),
                            "approved_by": appr_by,
                            "status": st,
                            "reason": None,
                            "score": None,
                            "timestamp": ts,
                        }
                    )
                return out

    def recent_approvals_with_phase(self, last_n: int = 50) -> list[dict[str, Any]]:
        """Return recent approval events correlated with the latest phase record per workflow.

        Includes latest phase name, duration, and status for quick triage.
        """
        out: list[dict[str, Any]] = []
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(
                "SELECT workflow_id, environment, requires_approval, approved, escalated, approved_by, status, ts\n"
                "FROM approval_events ORDER BY id DESC LIMIT ?",
                (int(last_n),),
            )
            rows = cur.fetchall()
            for wf, env, req, appr, esc, appr_by, st, ts in rows:
                # Latest phase for this workflow
                pcur = conn.execute(
                    "SELECT phase, duration, status, ts FROM phase_metrics WHERE workflow_id = ? ORDER BY id DESC LIMIT 1",
                    (wf,),
                )
                prow = pcur.fetchone()
                phase_info: Dict[str, Any] = {}
                if prow:
                    phase_info = {
                        "phase": prow[0],
                        "duration": prow[1],
                        "status": prow[2],
                        "timestamp": prow[3],
                    }
                out.append(
                    {
                        "workflow_id": wf,
                        "environment": env,
                        "requires_approval": bool(req),
                        "approved": None if appr is None else bool(appr),
                        "escalated": None if esc is None else bool(esc),
                        "approved_by": appr_by,
                        "status": st,
                        "timestamp": ts,
                        "latest_phase": phase_info,
                    }
                )
        return out
