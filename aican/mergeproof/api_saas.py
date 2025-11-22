# aican/mergeproof/api_saas.py

from __future__ import annotations

from typing import Dict, Optional

from .models import RepoProvider, MergeProofRepoConfig
from .service import (
    register_repo,
    create_analysis_request,
    run_analysis_request,
)


# NOTE:
# This module is intentionally framework-agnostic.
# You can wrap these handlers in FastAPI / Flask / Django views.
# Here we define pure functions that take/return dicts.


def api_register_repo(payload: Dict[str, object]) -> Dict[str, object]:
    """
    Register a customer repo for MergeProof.

    Expected payload:
        {
          "provider": "github",
          "external_repo_slug": "org/name",
          "tier": "pilot",
          "created_by": "user@example.com",
          "metadata": {...}
        }
    """
    provider_str = str(payload.get("provider", "github")).lower()
    external_repo_slug = str(payload.get("external_repo_slug", "")).strip()
    tier = str(payload.get("tier", "pilot"))
    created_by = str(payload.get("created_by", "system"))
    metadata = payload.get("metadata") or {}

    if not external_repo_slug:
        return {
            "ok": False,
            "error": "external_repo_slug is required",
        }

    if provider_str not in ("github", "gitlab"):
        return {
            "ok": False,
            "error": f"unsupported provider: {provider_str}",
        }

    provider = RepoProvider(provider_str)
    cfg = register_repo(
        provider=provider,
        external_repo_slug=external_repo_slug,
        tier=tier,
        created_by=created_by,
        metadata=metadata,
    )
    return {
        "ok": True,
        "repo": cfg.to_dict(),
    }


def api_trigger_analysis(payload: Dict[str, object]) -> Dict[str, object]:
    """
    Trigger a MergeProof analysis for a registered repo.

    Expected payload:
        {
          "repo_id": "<uuid>",
          "provider": "github",
          "external_repo_slug": "org/name",
          "pr_number": 123,          # optional
          "commit_sha": "<sha>",     # optional
          "triggered_by": "webhook"  # or "manual"
        }

    NOTE:
      - In a real system you'd fetch the repo config by repo_id from storage
        instead of re-accepting provider+slug; here we keep it simple.
    """
    repo_id = str(payload.get("repo_id", "")).strip()
    provider_str = str(payload.get("provider", "github")).lower()
    external_repo_slug = str(payload.get("external_repo_slug", "")).strip()
    triggered_by = str(payload.get("triggered_by", "webhook"))

    if not repo_id:
        return {"ok": False, "error": "repo_id is required"}

    if provider_str not in ("github", "gitlab"):
        return {"ok": False, "error": f"unsupported provider: {provider_str}"}

    provider = RepoProvider(provider_str)

    pr_number: Optional[int] = None
    if "pr_number" in payload:
        try:
            pr_number = int(payload["pr_number"])
        except (TypeError, ValueError):
            return {"ok": False, "error": "pr_number must be an integer"}

    commit_sha: Optional[str] = None
    if "commit_sha" in payload:
        commit_sha = str(payload["commit_sha"])

    # Minimal repo config stub (in a real system you'd look this up)
    repo_cfg = MergeProofRepoConfig(
        repo_id=repo_id,
        provider=provider,
        external_repo_slug=external_repo_slug,
        tier="pilot",
        created_by=triggered_by,
        metadata={},
    )

    req = create_analysis_request(
        repo_cfg=repo_cfg,
        pr_number=pr_number,
        commit_sha=commit_sha,
        triggered_by=triggered_by,
    )

    # In a real SaaS we'd enqueue this for background processing.
    # For pilot simplicity, we optionally run synchronously.
    result = run_analysis_request(req)

    return {
        "ok": True,
        "request": req.to_dict(),
        "result": result.to_dict(),
    }

