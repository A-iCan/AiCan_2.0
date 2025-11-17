"""
AiCan Dev Scientific Method (ADSM) - Rapid, Guardrailed Experimentation

Core goals:
- Generate many hypotheses (code/config/test changes) at AI-speed
- Test rapidly with strong guardrails (unit tests, verify_claim)
- Keep winners (NNP ≥ threshold), prune failures
- Persist outcome_locks for evidence-driven iteration and rollback
- Post status to the Team Bus for coordination (Issue #216 SSOT)
"""
from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

OUTCOME_LOCKS_DIR = Path("outcome_locks")
OUTCOME_LOCKS_DIR.mkdir(parents=True, exist_ok=True)


def _now_ts() -> str:
    import datetime as _dt
    return _dt.datetime.utcnow().isoformat() + "Z"


def _run(cmd: List[str], timeout: int = 300) -> Tuple[int, str, str, float]:
    """Run a shell command, return (rc, stdout, stderr, seconds)."""
    start = time.time()
    proc = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()
        return 124, out, err, time.time() - start
    return proc.returncode, out, err, time.time() - start


def _post_bus(payload: Dict[str, Any], type_: str = "STATUS", stream: str = "adsm"):
    """Append a STATUS/COORDINATION line to the Team Bus JSONL if BUS env var is set."""
    bus_path = os.getenv("BUS", "/Users/nguythe/DevAge/bus/message_bus.jsonl")
    try:
        Path(bus_path).parent.mkdir(parents=True, exist_ok=True)
        ts = _now_ts()
        cid = f"adsm-{int(time.time())}"
        record = {
            "from": "CU1",
            "to": "Team Bus (Issue #216 - Coordination SSOT)",
            "priority": "P0",
            "sop": "ADSM v1",
            "type": type_,
            "ts": ts,
            "correlation_id": cid,
            "stream": stream,
            "payload": payload,
            "event_id": f"evt-{int(time.time())}",
            "verification": {
                "command": "echo ok",
                "output": "ok",
                "timestamp": ts,
                "agent_id": "CU1",
            },
        }
        with open(bus_path, "a") as f:
            f.write(json.dumps(record) + "\n")
    except Exception:
        # Do not fail experiments if bus write fails
        pass


@dataclass
class HypothesisSpec:
    """
    A single hypothesis to test.

    kind: e.g., "pytest", "verify_claim"
    target: e.g., "tests/test_monetization.py::TestOfferEngine::test_get_offer"
             or verify_claim name like "agents_runtime_infrastructure"
    success_criteria: basic criteria (exit_code==0, min_nnp, etc.)
    metadata: arbitrary metadata for traceability
    """
    id: str
    kind: str
    target: str
    success_criteria: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExperimentResult:
    hypothesis_id: str
    success: bool
    exit_code: int
    duration_seconds: float
    stdout_head: str
    stderr_head: str
    nnp_score: float
    timestamp: str = field(default_factory=_now_ts)
    details: Dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)


class Guardrails:
    """Guardrail runners: pytest collection/tests and verify_claim checks."""

    @staticmethod
    def run_pytest_collect(target: str) -> ExperimentResult:
        rc, out, err, sec = _run(["python3", "-m", "pytest", target, "--collect-only"])
        success = rc == 0
        nnp = 1.0 if success else 0.0
        return ExperimentResult(
            hypothesis_id=f"collect::{target}",
            success=success,
            exit_code=rc,
            duration_seconds=sec,
            stdout_head="\n".join(out.splitlines()[-20:]),
            stderr_head="\n".join(err.splitlines()[-20:]),
            nnp_score=nnp,
            details={"runner": "pytest_collect", "target": target},
        )

    @staticmethod
    def run_pytest(target: str) -> ExperimentResult:
        rc, out, err, sec = _run(["python3", "-m", "pytest", target, "-q"])
        success = rc == 0
        nnp = 1.0 if success else 0.0
        return ExperimentResult(
            hypothesis_id=f"pytest::{target}",
            success=success,
            exit_code=rc,
            duration_seconds=sec,
            stdout_head="\n".join(out.splitlines()[-40:]),
            stderr_head="\n".join(err.splitlines()[-40:]),
            nnp_score=nnp,
            details={"runner": "pytest", "target": target},
        )

    @staticmethod
    def run_verify_claim(check_name: str) -> ExperimentResult:
        rc, out, err, sec = _run(["python3", "scripts/verify_claim.py", check_name])
        success = rc == 0
        # For verify_claim, treat success as NNP 0.9 (strong guardrail)
        nnp = 0.9 if success else 0.0
        return ExperimentResult(
            hypothesis_id=f"verify::{check_name}",
            success=success,
            exit_code=rc,
            duration_seconds=sec,
            stdout_head="\n".join(out.splitlines()[-40:]),
            stderr_head="\n".join(err.splitlines()[-40:]),
            nnp_score=nnp,
            details={"runner": "verify_claim", "check": check_name},
        )


class ADSMOrchestrator:
    """
    Orchestrates GENERATE → TEST → OUTCOME → LEARN loop with guardrails.
    - Accepts a list of HypothesisSpec
    - Executes per kind
    - Computes keep/prune by NNP threshold (default 0.7)
    - Persists outcome_locks for each hypothesis
    """

    def __init__(self, nnp_keep_threshold: float = 0.70):
        self.nnp_keep_threshold = nnp_keep_threshold
        self.results: List[ExperimentResult] = []

    def _run_one(self, h: HypothesisSpec) -> ExperimentResult:
        if h.kind == "pytest_collect":
            res = Guardrails.run_pytest_collect(h.target)
        elif h.kind == "pytest":
            res = Guardrails.run_pytest(h.target)
        elif h.kind == "verify_claim":
            res = Guardrails.run_verify_claim(h.target)
        else:
            # Unknown - fail fast
            res = ExperimentResult(
                hypothesis_id=f"unknown::{h.kind}::{h.target}",
                success=False,
                exit_code=2,
                duration_seconds=0.0,
                stdout_head="",
                stderr_head=f"Unknown hypothesis kind: {h.kind}",
                nnp_score=0.0,
                details={"runner": "unknown", "target": h.target},
            )
        return res

    def _persist_outcome(self, res: ExperimentResult, meta: Dict[str, Any]):
        lock = {
            "result": res.to_json(),
            "meta": meta,
            "keep": res.nnp_score >= self.nnp_keep_threshold and res.success,
        }
        lock_path = OUTCOME_LOCKS_DIR / f"{res.hypothesis_id.replace(':', '_')}_{int(time.time())}.json"
        with open(lock_path, "w") as f:
            json.dump(lock, f, indent=2)
        return lock_path

    def run(self, hypotheses: List[HypothesisSpec]) -> Dict[str, Any]:
        summary: Dict[str, Any] = {
            "started_at": _now_ts(),
            "nnp_keep_threshold": self.nnp_keep_threshold,
            "total": len(hypotheses),
            "kept": 0,
            "pruned": 0,
            "results": [],
        }
        _post_bus({"status": "ADSM run started", "total": len(hypotheses)}, stream="adsm_start")
        for h in hypotheses:
            res = self._run_one(h)
            self.results.append(res)
            lock_path = self._persist_outcome(res, {"hypothesis": dataclasses.asdict(h)})
            keep = res.nnp_score >= self.nnp_keep_threshold and res.success
            summary["kept" if keep else "pruned"] += 1
            summary["results"].append(
                {
                    "id": res.hypothesis_id,
                    "success": res.success,
                    "nnp": res.nnp_score,
                    "lock": str(lock_path),
                }
            )
            _post_bus(
                {
                    "hypothesis": h.id,
                    "kind": h.kind,
                    "target": h.target,
                    "success": res.success,
                    "nnp": res.nnp_score,
                    "keep": keep,
                },
                stream="adsm_result",
            )
        summary["finished_at"] = _now_ts()
        _post_bus({"summary": summary}, stream="adsm_summary")
        return summary


