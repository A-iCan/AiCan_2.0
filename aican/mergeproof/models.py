# aican/mergeproof/models.py

from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
from typing import Dict, List, Optional


class RepoProvider(str, Enum):
    GITHUB = "github"
    GITLAB = "gitlab"  # future-proofing


@dataclass
class MergeProofRepoConfig:
    """
    Configuration for a single customer repository using MergeProof.

    This is intentionally DV-light: persisted via your existing persistence layer
    (e.g., jsonl, sqlite, or your internal aican.db).
    """
    repo_id: str              # internal ID (e.g., UUID)
    provider: RepoProvider
    external_repo_slug: str   # e.g., "org/name"
    tier: str                 # "pilot" | "team" | "enterprise" (start with "pilot")
    enabled: bool = True
    created_by: str = "system"
    metadata: Optional[Dict[str, str]] = None

    def to_dict(self) -> Dict[str, object]:
        d = asdict(self)
        d["provider"] = self.provider.value
        return d


class AnalysisStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


@dataclass
class MergeProofAnalysisRequest:
    """
    A single analysis request, typically mapped to a PR or commit range.
    """
    request_id: str
    repo_id: str
    provider: RepoProvider
    external_repo_slug: str
    pr_number: Optional[int] = None
    commit_sha: Optional[str] = None
    triggered_by: str = "webhook"
    status: AnalysisStatus = AnalysisStatus.PENDING
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, object]:
        d = asdict(self)
        d["provider"] = self.provider.value
        d["status"] = self.status.value
        return d


@dataclass
class MergeProofAnalysisResult:
    request_id: str
    repo_id: str
    status: AnalysisStatus
    tests_passed: bool
    num_tests_run: int
    num_failures: int
    num_flakes: int
    ci_duration_seconds: float
    details_url: Optional[str] = None

    def to_dict(self) -> Dict[str, object]:
        d = asdict(self)
        d["status"] = self.status.value
        return d


@dataclass
class MergeProofPilotMetrics:
    """
    Aggregated metrics for a pilot engagement. This should be aligned with whatever
    schema you use for mergeproof_pilot_results.json.
    """
    customer_id: str
    repo_slug: str
    baseline_pass_rate: float
    treatment_pass_rate: float
    baseline_ttg_seconds: float
    treatment_ttg_seconds: float
    num_prs_baseline: int
    num_prs_treatment: int

    def uplift_pass_rate(self) -> float:
        return self.treatment_pass_rate - self.baseline_pass_rate

    def uplift_ttg_seconds(self) -> float:
        return self.baseline_ttg_seconds - self.treatment_ttg_seconds

    def to_dict(self) -> Dict[str, object]:
        d = asdict(self)
        d["uplift_pass_rate"] = self.uplift_pass_rate()
        d["uplift_ttg_seconds"] = self.uplift_ttg_seconds()
        return d

