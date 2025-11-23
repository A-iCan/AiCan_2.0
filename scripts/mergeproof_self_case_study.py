#!/usr/bin/env python3
"""
mergeproof_self_case_study.py

Internal harness to run MergeProof on the AiCan_2.0 repo as Case Study 0.

What this does:
- Runs the existing MergeProof evaluation command against THIS repo.
- Reads CI metadata (commit, branch, PR) from env vars when present.
- Measures runtime and exit code.
- Appends a JSON record to:
    DevAge/mergeproof_notebook/experiments/self_case_study_runs.jsonl

What this does NOT do:
- Does NOT touch customer repos.
- Does NOT auto-merge or auto-fix PRs.
- Does NOT make any external claims; this is internal evidence only.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Optional


REPO_ROOT = Path(__file__).resolve().parent.parent

# Use mergeproof_evaluate_pr.py for self-case-study (evaluates MergeProof as CI audit product)
# This is the canonical MergeProof evaluation entrypoint that:
# - Runs pytest
# - Converts results to MergeProof CiRunInput format
# - Evaluates using MergeProof core algorithm (evaluate_ci_run)
# - Makes gate decision (decide_gate)
# - Returns exit code based on gate decision
MERGEPROOF_CMD: List[str] = ["python3", "scripts/mergeproof_evaluate_pr.py"]

LOG_DIR = REPO_ROOT / "DevAge" / "mergeproof_notebook" / "experiments"
LOG_FILE = LOG_DIR / "self_case_study_runs.jsonl"


@dataclass
class SelfRunRecord:
    ts: float
    repo: str
    branch: Optional[str]
    commit: Optional[str]
    pr_number: Optional[str]
    ci_provider: Optional[str]
    cmd: List[str]
    exit_code: int
    duration_seconds: float
    notes: Optional[str] = None


def _git_current_branch(repo_root: Path) -> Optional[str]:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=str(repo_root),
            stderr=subprocess.DEVNULL,
        )
        return out.decode("utf-8").strip()
    except Exception:
        return None


def _detect_ci_metadata() -> dict:
    """
    Best-effort PR / CI metadata.
    Works in GitHub Actions; degrades gracefully elsewhere.
    """
    # GitHub Actions
    pr_number = None
    ci_provider = None
    if os.getenv("GITHUB_ACTIONS") == "true":
        ci_provider = "github-actions"
        ref = os.getenv("GITHUB_REF", "")
        # refs/pull/<pr_number>/merge
        if ref.startswith("refs/pull/"):
            parts = ref.split("/")
            if len(parts) >= 3:
                pr_number = parts[2]

    return {
        "pr_number": pr_number,
        "ci_provider": ci_provider,
    }


def _run_mergeproof_workflow(repo_root: Path, cmd: List[str]) -> SelfRunRecord:
    meta = _detect_ci_metadata()
    start = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            check=False,
        )
        duration = time.time() - start

        # Stream output to stdout/stderr so logs remain visible.
        sys.stdout.write(proc.stdout)
        sys.stderr.write(proc.stderr)

        return SelfRunRecord(
            ts=time.time(),
            repo="A-iCan/AiCan_2.0",
            branch=_git_current_branch(repo_root),
            commit=os.getenv("GITHUB_SHA"),
            pr_number=meta["pr_number"],
            ci_provider=meta["ci_provider"],
            cmd=cmd,
            exit_code=proc.returncode,
            duration_seconds=duration,
            notes=None,
        )
    except Exception as exc:
        duration = time.time() - start
        return SelfRunRecord(
            ts=time.time(),
            repo="A-iCan/AiCan_2.0",
            branch=_git_current_branch(repo_root),
            commit=os.getenv("GITHUB_SHA"),
            pr_number=meta["pr_number"],
            ci_provider=meta["ci_provider"],
            cmd=cmd,
            exit_code=999,
            duration_seconds=duration,
            notes=f"Exception while running MergeProof eval: {exc}",
        )


def _append_log(record: SelfRunRecord) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")


def main() -> int:
    record = _run_mergeproof_workflow(REPO_ROOT, MERGEPROOF_CMD)
    _append_log(record)

    if record.exit_code == 0:
        print(
            f"[MergeProof Self-Case-Study] SUCCESS in {record.duration_seconds:.1f}s "
            f"on branch={record.branch or '?'} commit={record.commit or '?'} "
            f"pr={record.pr_number or '-'}"
        )
    else:
        print(
            f"[MergeProof Self-Case-Study] FAILURE (exit={record.exit_code}) "
            f"in {record.duration_seconds:.1f}s on branch={record.branch or '?'} "
            f"commit={record.commit or '?'} pr={record.pr_number or '-'}",
            file=sys.stderr,
        )

    return record.exit_code


if __name__ == "__main__":
    raise SystemExit(main())

