# aican/mergeproof/service.py

"""
aican/mergeproof/service.py

Minimal MergeProof service API.

This module contains BOTH:
    - Minimal kernel (run_harness, get_last_summary) - P0 core
    - SaaS layer (register_repo, create_analysis_request, etc.) - P1+ features

The kernel functions are the minimal entrypoint for MergeProof.
The SaaS functions build on top of the kernel.
"""

from __future__ import annotations

import json
import subprocess
import sys
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Optional, Tuple, Any

from .models import (
    RepoProvider,
    MergeProofRepoConfig,
    MergeProofAnalysisRequest,
    MergeProofAnalysisResult,
    AnalysisStatus,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data" / "mergeproof"
DATA_DIR.mkdir(parents=True, exist_ok=True)

REPOS_FILE = DATA_DIR / "repos.jsonl"
REQUESTS_FILE = DATA_DIR / "requests.jsonl"
RESULTS_FILE = DATA_DIR / "results.jsonl"

# Minimal kernel paths
HARNESS_PATH = REPO_ROOT / "scripts" / "mergeproof_test_harness.py"
SUMMARY_PATH = REPO_ROOT / "DevAge" / "mergeproof_evals" / "latest_harness_summary.json"


# ---------------------------------------------------------------------------
# Minimal Kernel (P0 - Core MergeProof functionality)
# ---------------------------------------------------------------------------

@dataclass
class HarnessRunResult:
    status: str  # "pass" or "fail" or "error"
    returncode: int
    raw_summary: Dict[str, Any]
    summary_path: Path

    def ok_for_pilot(self) -> bool:
        """
        In V1, we require full test suite pass to consider this repo 'OK' for a MergeProof pilot.
        Later, we might downgrade some classes of failures.
        """
        return self.status == "pass"


def run_harness() -> HarnessRunResult:
    """
    Minimal kernel: Run the MergeProof test harness.
    
    This is the core MergeProof functionality that other layers build on.
    """
    if not HARNESS_PATH.exists():
        raise RuntimeError(f"Missing harness at {HARNESS_PATH}")

    cmd = [sys.executable, str(HARNESS_PATH)]
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    # Try to parse JSON from stdout; fallback to generic error if not parsable.
    try:
        data = json.loads(proc.stdout)
        status = data.get("status", "error")
        rc = int(data.get("returncode", proc.returncode))
    except Exception:
        data = {
            "mergeproof_harness_version": 1,
            "status": "error",
            "returncode": proc.returncode,
            "cmd": " ".join(cmd),
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
        status = "error"
        rc = proc.returncode

    return HarnessRunResult(
        status=status,
        returncode=rc,
        raw_summary=data,
        summary_path=SUMMARY_PATH,
    )


def get_last_summary() -> Optional[Dict[str, Any]]:
    """
    Minimal kernel: Get the last harness run summary.
    
    Returns None if no summary exists yet.
    """
    if not SUMMARY_PATH.exists():
        return None
    try:
        return json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None


# ---------------------------------------------------------------------------
# SaaS Layer (P1+ - Builds on kernel)
# ---------------------------------------------------------------------------

def _append_jsonl(path: Path, payload: Dict[str, object]) -> None:
    """Atomic append to JSONL file."""
    line = json.dumps(payload, sort_keys=True)
    # Use atomic write (write to temp, then move)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    tmp_path.replace(path)


def get_repo_by_id(repo_id: str) -> Optional[MergeProofRepoConfig]:
    """
    Look up a registered repo by its ID.

    Returns None if not found.
    """
    if not REPOS_FILE.exists():
        return None

    with REPOS_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                if data.get("repo_id") == repo_id:
                    return MergeProofRepoConfig(
                        repo_id=data["repo_id"],
                        provider=RepoProvider(data["provider"]),
                        external_repo_slug=data["external_repo_slug"],
                        tier=data.get("tier", "pilot"),
                        enabled=data.get("enabled", True),
                        created_by=data.get("created_by", "system"),
                        metadata=data.get("metadata"),
                    )
            except (json.JSONDecodeError, KeyError):
                continue
    return None


def register_repo(
    provider: RepoProvider,
    external_repo_slug: str,
    tier: str = "pilot",
    created_by: str = "system",
    metadata: Optional[Dict[str, str]] = None,
) -> MergeProofRepoConfig:
    """
    Register a customer repo for MergeProof SaaS-backed usage.
    """
    repo_id = str(uuid.uuid4())
    cfg = MergeProofRepoConfig(
        repo_id=repo_id,
        provider=provider,
        external_repo_slug=external_repo_slug,
        tier=tier,
        created_by=created_by,
        metadata=metadata or {},
    )
    _append_jsonl(REPOS_FILE, cfg.to_dict())
    return cfg


def create_analysis_request(
    repo_cfg: MergeProofRepoConfig,
    pr_number: Optional[int] = None,
    commit_sha: Optional[str] = None,
    triggered_by: str = "webhook",
) -> MergeProofAnalysisRequest:
    req_id = str(uuid.uuid4())
    req = MergeProofAnalysisRequest(
        request_id=req_id,
        repo_id=repo_cfg.repo_id,
        provider=repo_cfg.provider,
        external_repo_slug=repo_cfg.external_repo_slug,
        pr_number=pr_number,
        commit_sha=commit_sha,
        triggered_by=triggered_by,
        status=AnalysisStatus.PENDING,
    )
    _append_jsonl(REQUESTS_FILE, req.to_dict())
    return req


def _run_mergeproof_harness() -> Tuple[bool, Dict[str, object]]:
    """
    Calls the existing MergeProof harness in this repo.

    Assumes:
        - scripts/mergeproof_test_harness.py exists
        - It prints summary to stdout
    """
    script = REPO_ROOT / "scripts" / "mergeproof_test_harness.py"
    if not script.exists():
        return False, {"error": "mergeproof harness script not found"}

    cmd = [sys.executable, str(script), "--summary"]
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    ok = proc.returncode == 0
    meta: Dict[str, object] = {
        "cmd": " ".join(cmd),
        "rc": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }

    # Try to parse JSON if available, otherwise use raw output
    try:
        # If harness outputs JSON, parse it
        parsed = json.loads(proc.stdout.strip() or "{}")
        meta.update(parsed)
    except json.JSONDecodeError:
        # Otherwise use raw output
        pass

    return ok, meta


def run_analysis_request(req: MergeProofAnalysisRequest) -> MergeProofAnalysisResult:
    """
    Core logic that turns an analysis request into a concrete MergeProof run.
    This is the part your background worker will call.
    """
    success, meta = _run_mergeproof_harness()

    tests_passed = bool(success and meta.get("tests_passed", True))
    num_tests_run = int(meta.get("num_tests_run", 0) or meta.get("total_tests", 0))
    num_failures = int(meta.get("num_failures", 0) or meta.get("failed_tests", 0))
    num_flakes = int(meta.get("num_flakes", 0) or meta.get("flaky_tests", 0))
    ci_duration = float(meta.get("ci_duration_seconds", 0.0) or meta.get("duration", 0.0))

    status = AnalysisStatus.SUCCESS if success else AnalysisStatus.FAILED

    result = MergeProofAnalysisResult(
        request_id=req.request_id,
        repo_id=req.repo_id,
        status=status,
        tests_passed=tests_passed,
        num_tests_run=num_tests_run,
        num_failures=num_failures,
        num_flakes=num_flakes,
        ci_duration_seconds=ci_duration,
        details_url=None,  # integrate with your UI / dashboard later
    )
    _append_jsonl(RESULTS_FILE, result.to_dict())
    return result

