# aican_dev/dev_scientific_method.py

"""
aican_dev.dev_scientific_method

Drop-in module implementing the [A]iCan Dev Scientific Method loop:

- Experiments are first-class objects with hypotheses and expected value (EV).
- CI + monetization metrics are treated as the loss function.
- A DevAge subagent scheduler keeps R&D experiments running in parallel
  without touching production guardrails.

This module is intentionally self-contained and stdlib-only so it can be
vendored into any repo without new dependencies.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, asdict, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Literal, Optional, Tuple


# ---------------------------------------------------------------------------
# Core experiment model
# ---------------------------------------------------------------------------

ExperimentStage = Literal[
    "draft",           # Hypothesis only
    "queued",          # Ready to be picked up by a subagent
    "running",         # Currently executing
    "ci_gate",         # Awaiting / under CI evaluation
    "market_test",     # Monetization experiment in-flight
    "completed",       # Finished successfully
    "pruned",          # Explicitly pruned by Scientific Pruner
    "abandoned",       # Manually abandoned / superseded
]

ExperimentStatus = Literal[
    "pending",
    "in_progress",
    "succeeded",
    "failed",
    "blocked",
]


@dataclass
class MetricSnapshot:
    """
    Time-stamped metrics for an experiment.

    Metrics are arbitrary numeric key/value pairs; interpretation is delegated
    to the loss function. Examples:

    - "ci_pass_rate": 0.0–1.0
    - "build_duration_s": float (lower is better)
    - "revenue_usd": float
    - "signup_conversion_rate": 0.0–1.0
    """
    timestamp: str
    metrics: Dict[str, float]


@dataclass
class Experiment:
    """
    Experiment = immutable hypothesis + mutable metrics.

    NOTE: Experiments are intentionally generic. They do *not* assume a
    particular CI provider, CRM, or outbound channel. That wiring is
    handled by subagents / adapters.

    Fields:
        id: Stable UUIDv4 for tracking.
        hypothesis: Human-readable description.
        ev_score: Expected value (subjective) used for prioritization;
                  recommended scale: 0–10.
        stage: Where in the lifecycle this experiment is.
        status: Operational status (pending, running, succeeded, etc.).
        tags:  Arbitrary labels (e.g., ["monetization", "email", "LLM"]).
        owner: Optional human or agent identifier.
        created_at / updated_at: ISO8601 strings.
        last_metrics: Latest metric snapshot (if any).
        history: All past MetricSnapshot entries.
    """

    id: str
    hypothesis: str
    ev_score: float
    stage: ExperimentStage = "draft"
    status: ExperimentStatus = "pending"
    tags: List[str] = field(default_factory=list)
    owner: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    last_metrics: Optional[MetricSnapshot] = None
    history: List[MetricSnapshot] = field(default_factory=list)

    def record_metrics(self, metrics: Dict[str, float]) -> None:
        now = datetime.utcnow().isoformat()
        snapshot = MetricSnapshot(timestamp=now, metrics=dict(metrics))
        self.last_metrics = snapshot
        self.history.append(snapshot)
        self.updated_at = now

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        # dataclasses do not automatically convert nested dataclasses in lists;
        # ensure history + last_metrics are serialized cleanly.
        if self.last_metrics is not None:
            data["last_metrics"] = asdict(self.last_metrics)
        data["history"] = [asdict(h) for h in self.history]
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Experiment":
        data = dict(data)  # shallow copy
        last_metrics_raw = data.get("last_metrics")
        history_raw = data.get("history", [])

        if last_metrics_raw:
            data["last_metrics"] = MetricSnapshot(
                timestamp=last_metrics_raw["timestamp"],
                metrics=dict(last_metrics_raw.get("metrics", {})),
            )
        history: List[MetricSnapshot] = []
        for h in history_raw:
            if "timestamp" in h and "metrics" in h:
                history.append(
                    MetricSnapshot(timestamp=h["timestamp"], metrics=dict(h["metrics"]))
                )
        data["history"] = history
        return cls(**data)


# ---------------------------------------------------------------------------
# Experiment registry (filesystem-backed, append-only JSONL)
# ---------------------------------------------------------------------------

class ExperimentRegistry:
    """
    Very small, append-only JSONL registry.

    Design goals:
    - No external dependencies.
    - Safe for low-concurrency DevAge use (not a full DB).
    - Human-greppable log format.

    The registry tracks *all* mutations; the latest version of each experiment
    is reconstructed by replaying the log.
    """

    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.log_path = self.root / "experiments.log"

    # --- low-level helpers -------------------------------------------------

    def _append_event(self, payload: Dict[str, Any]) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload, separators=(",", ":")) + "\n")

    def _iter_events(self) -> Iterable[Dict[str, Any]]:
        if not self.log_path.exists():
            return []
        with self.log_path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    # Corruption should not crash the whole system; skip.
                    continue

    # --- public API --------------------------------------------------------

    def create_experiment(
        self,
        hypothesis: str,
        ev_score: float,
        tags: Optional[List[str]] = None,
        owner: Optional[str] = None,
    ) -> Experiment:
        exp = Experiment(
            id=str(uuid.uuid4()),
            hypothesis=hypothesis,
            ev_score=float(ev_score),
            tags=tags or [],
            owner=owner,
        )
        self._append_event({"type": "create", "experiment": exp.to_dict()})
        return exp

    def update_experiment(
        self,
        experiment_id: str,
        *,
        stage: Optional[ExperimentStage] = None,
        status: Optional[ExperimentStatus] = None,
        metrics: Optional[Dict[str, float]] = None,
        tags: Optional[List[str]] = None,
    ) -> Optional[Experiment]:
        exps = self.get_all_experiments()
        exp = exps.get(experiment_id)
        if exp is None:
            return None

        if stage is not None:
            exp.stage = stage
        if status is not None:
            exp.status = status
        if tags is not None:
            exp.tags = tags
        if metrics is not None:
            exp.record_metrics(metrics)

        self._append_event(
            {
                "type": "update",
                "experiment_id": experiment_id,
                "experiment": exp.to_dict(),
            }
        )
        return exp

    def get_all_experiments(self) -> Dict[str, Experiment]:
        latest: Dict[str, Experiment] = {}
        for event in self._iter_events():
            etype = event.get("type")
            if etype == "create":
                exp_dict = event.get("experiment") or {}
                exp = Experiment.from_dict(exp_dict)
                latest[exp.id] = exp
            elif etype == "update":
                exp_dict = event.get("experiment") or {}
                exp = Experiment.from_dict(exp_dict)
                latest[exp.id] = exp
        return latest

    def list_experiments(
        self,
        *,
        stage: Optional[ExperimentStage] = None,
        status: Optional[ExperimentStatus] = None,
        tag: Optional[str] = None,
    ) -> List[Experiment]:
        exps = list(self.get_all_experiments().values())
        if stage is not None:
            exps = [e for e in exps if e.stage == stage]
        if status is not None:
            exps = [e for e in exps if e.status == status]
        if tag is not None:
            exps = [e for e in exps if tag in e.tags]
        # Newest first
        exps.sort(key=lambda e: e.updated_at, reverse=True)
        return exps


# ---------------------------------------------------------------------------
# Loss function (CI + monetization metrics)
# ---------------------------------------------------------------------------

class LossFunction:
    """
    Combines CI and monetization metrics into a single scalar "loss".

    You should treat this as a *policy surface*, not as a fixed truth.
    The default implementation is conservative and monotone:

    - Experiments that break CI are heavily penalized.
    - Experiments that increase failure rate or latency are penalized.
    - Experiments that generate more revenue and conversion are rewarded.

    Lower loss is better.
    """

    def __init__(
        self,
        *,
        # Weight of each metric in the final scalar. Positive = we want higher;
        # Negative = we want lower.
        weights: Optional[Dict[str, float]] = None,
        # Hard constraints that, if violated, cause an infinite loss.
        hard_constraints: Optional[Dict[str, Tuple[Literal[">=", "<="], float]]] = None,
    ) -> None:
        self.weights = weights or {
            "ci_pass_rate": 2.0,
            "ci_failure_rate": -2.0,
            "build_duration_s": -0.1,
            "revenue_usd": 1.5,
            "signup_conversion_rate": 1.0,
        }
        self.hard_constraints = hard_constraints or {
            # Never accept experiments that drop CI pass rate below 99%.
            "ci_pass_rate": (">=", 0.99),
        }

    def evaluate(self, metrics: Dict[str, float]) -> float:
        # Hard constraints first.
        for name, (op, thresh) in self.hard_constraints.items():
            if name not in metrics:
                continue
            value = metrics[name]
            if op == ">=" and value < thresh:
                return float("inf")
            if op == "<=" and value > thresh:
                return float("inf")

        loss = 0.0
        for name, weight in self.weights.items():
            if name not in metrics:
                continue
            value = metrics[name]
            # loss -= weight * value would make "better metrics => lower loss"
            loss -= weight * value
        return loss


# ---------------------------------------------------------------------------
# DevAge subagent scheduler
# ---------------------------------------------------------------------------

@dataclass
class DevTask:
    """
    Logical unit of work for a DevAge subagent.

    This is intentionally abstract; actual execution is handled by the agent
    runtime (Cursor, custom Orchestrator, etc.).

    Examples:
        - "generate outbound email sequence for X"
        - "refine CI workflow for Y"
        - "run growth experiment Z"
    """

    id: str
    experiment_id: str
    kind: str                # e.g. "monetization.email", "ci.refactor", etc.
    payload: Dict[str, Any]  # Free-form agent-specific data.
    priority: int = 0        # Higher = executed earlier.
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    status: Literal["queued", "running", "done", "failed"] = "queued"
    result_summary: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DevTask":
        return cls(**data)


class DevAgeSubagentScheduler:
    """
    Minimal scheduler that:

    - Keeps a queue of DevTasks for subagents.
    - Ensures we don't oversubscribe core agents by enforcing a max_inflight
      limit per task kind.
    - Writes everything to disk so Scientific Pruner / analytics can
      post-hoc analyze experiment throughput.

    The scheduler is deliberately CLI-friendly: it operates on JSON so CU
    / other orchestrators can interact via stdin/stdout or simple file I/O.
    """

    def __init__(
        self,
        root: Path,
        *,
        max_inflight_per_kind: Optional[Dict[str, int]] = None,
    ) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.tasks_path = self.root / "devage_tasks.log"
        self.max_inflight_per_kind = max_inflight_per_kind or {
            # R&D should never starve production; keep this conservative.
            "monetization.email": 2,
            "monetization.outreach": 2,
            "ci.refactor": 1,
            "research.spike": 1,
        }

    # --- internal helpers --------------------------------------------------

    def _append_task_event(self, payload: Dict[str, Any]) -> None:
        self.tasks_path.parent.mkdir(parents=True, exist_ok=True)
        with self.tasks_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload, separators=(",", ":")) + "\n")

    def _iter_task_events(self) -> Iterable[Dict[str, Any]]:
        if not self.tasks_path.exists():
            return []
        with self.tasks_path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    continue

    def _rebuild_task_state(self) -> Dict[str, DevTask]:
        tasks: Dict[str, DevTask] = {}
        for event in self._iter_task_events():
            ttype = event.get("type")
            if ttype == "create":
                tdata = event.get("task") or {}
                task = DevTask.from_dict(tdata)
                tasks[task.id] = task
            elif ttype == "update":
                tdata = event.get("task") or {}
                task = DevTask.from_dict(tdata)
                tasks[task.id] = task
        return tasks

    # --- public API --------------------------------------------------------

    def enqueue_task(
        self,
        experiment_id: str,
        kind: str,
        payload: Dict[str, Any],
        priority: int = 0,
    ) -> DevTask:
        task = DevTask(
            id=str(uuid.uuid4()),
            experiment_id=experiment_id,
            kind=kind,
            payload=dict(payload),
            priority=int(priority),
        )
        self._append_task_event({"type": "create", "task": task.to_dict()})
        return task

    def list_tasks(
        self,
        *,
        status: Optional[str] = None,
        kind: Optional[str] = None,
    ) -> List[DevTask]:
        tasks = list(self._rebuild_task_state().values())
        if status is not None:
            tasks = [t for t in tasks if t.status == status]
        if kind is not None:
            tasks = [t for t in tasks if t.kind == kind]
        tasks.sort(key=lambda t: (t.status != "queued", -t.priority, t.created_at))
        return tasks

    def _count_inflight_by_kind(self, tasks: Iterable[DevTask]) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for t in tasks:
            if t.status == "running":
                counts[t.kind] = counts.get(t.kind, 0) + 1
        return counts

    def lease_next_task(self) -> Optional[DevTask]:
        """
        Returns the highest-priority task that does not exceed inflight limits,
        and marks it as "running".

        This is designed to be called by CU / a worker loop:

            while True:
                task = scheduler.lease_next_task()
                if not task:
                    break
                ... run task ...
                scheduler.complete_task(task.id, success=True, summary="...")

        """
        tasks = self._rebuild_task_state()
        all_tasks = list(tasks.values())
        inflight = self._count_inflight_by_kind(all_tasks)

        # Highest-priority queued first.
        queued = [t for t in all_tasks if t.status == "queued"]
        queued.sort(key=lambda t: (-t.priority, t.created_at))

        for task in queued:
            limit = self.max_inflight_per_kind.get(task.kind)
            if limit is not None and inflight.get(task.kind, 0) >= limit:
                continue
            # Lease this task.
            task.status = "running"
            task_dict = task.to_dict()
            self._append_task_event({"type": "update", "task": task_dict})
            return task

        return None

    def complete_task(
        self,
        task_id: str,
        *,
        success: bool,
        summary: Optional[str] = None,
    ) -> Optional[DevTask]:
        tasks = self._rebuild_task_state()
        task = tasks.get(task_id)
        if task is None:
            return None
        task.status = "done" if success else "failed"
        task.result_summary = summary
        self._append_task_event({"type": "update", "task": task.to_dict()})
        return task


# ---------------------------------------------------------------------------
# Minimal CLI helpers
# ---------------------------------------------------------------------------

def _load_registry_and_scheduler(
    root: Path,
) -> Tuple[ExperimentRegistry, DevAgeSubagentScheduler]:
    reg = ExperimentRegistry(root / "experiments")
    sched = DevAgeSubagentScheduler(root / "scheduler")
    return reg, sched


def submit_experiment_and_task(
    root: Path,
    *,
    hypothesis: str,
    ev_score: float,
    kind: str,
    payload: Dict[str, Any],
    tags: Optional[List[str]] = None,
    owner: Optional[str] = None,
) -> Tuple[Experiment, DevTask]:
    """
    Convenience entry point for CU:

    - Creates an Experiment with the given hypothesis + EV.
    - Moves it directly into "queued" + "pending" state.
    - Enqueues a DevTask for execution by a subagent.
    """
    reg, sched = _load_registry_and_scheduler(root)
    exp = reg.create_experiment(
        hypothesis=hypothesis,
        ev_score=ev_score,
        tags=tags,
        owner=owner,
    )
    reg.update_experiment(exp.id, stage="queued", status="pending")
    task = sched.enqueue_task(
        experiment_id=exp.id,
        kind=kind,
        payload=payload,
        priority=int(ev_score),
    )
    return exp, task


def recompute_losses(
    root: Path,
    *,
    loss_fn: Optional[LossFunction] = None,
) -> List[Tuple[Experiment, float]]:
    """
    Convenience utility for Scientific Pruner:

    - Reads all experiments.
    - Applies loss function to their latest metrics (if available).
    - Returns a sorted list: lowest loss (best) first.
    """
    loss_fn = loss_fn or LossFunction()
    reg, _ = _load_registry_and_scheduler(root)
    exps = reg.get_all_experiments().values()
    scored: List[Tuple[Experiment, float]] = []
    for exp in exps:
        metrics = exp.last_metrics.metrics if exp.last_metrics else {}
        if not metrics:
            # Treat "no metrics" as neutral but non-preferred.
            scored.append((exp, float("inf")))
        else:
            scored.append((exp, loss_fn.evaluate(metrics)))
    scored.sort(key=lambda pair: pair[1])
    return scored

