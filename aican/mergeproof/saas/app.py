"""
FastAPI application for MergeProof SaaS API.

Hosted harness that accepts CI run data and returns gating decisions.
"""

from __future__ import annotations

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional

from ..core import (
    CiRunInput,
    TestCaseResult,
    evaluate_ci_run,
    decide_gate,
)
from .config import get_settings, MergeProofSaasSettings


class TestCaseResultPayload(BaseModel):
    name: str
    status: str
    duration_seconds: float = Field(..., ge=0.0)
    flaky: bool = False
    file: Optional[str] = None
    nodeid: Optional[str] = None


class CiRunInputPayload(BaseModel):
    repo: str
    commit_sha: str
    branch: str
    provider: str = "github-actions"
    workflow_name: str
    run_id: str

    tests: List[TestCaseResultPayload] = []
    metrics: dict = {}


class GateDecisionPayload(BaseModel):
    allow: bool
    reason: str
    risk_score: float
    summary_metrics: dict
    recommendations: List[str]


def get_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="MergeProof SaaS (Internal Beta)",
        version="0.1.0",
        description=(
            "Internal/partner-only MergeProof CI analysis API. "
            "Not a public GA SaaS. Subject to change."
        ),
    )

    async def authenticate(
        x_api_key: str = Header(..., alias="X-API-Key"),
        _settings: MergeProofSaasSettings = Depends(get_settings),
    ) -> None:
        if not x_api_key or x_api_key != _settings.api_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing API key.",
            )

    @app.get("/health")
    async def health():
        return {
            "status": "ok",
            "service": "mergeproof-saas",
            "env": settings.environment,
        }

    @app.post(
        "/v1/mergeproof/evaluate-ci",
        response_model=GateDecisionPayload,
        dependencies=[Depends(authenticate)],
    )
    async def evaluate_ci(payload: CiRunInputPayload):
        # Map payload into core model
        tests = [
            TestCaseResult(
                name=t.name,
                status=t.status,
                duration_seconds=t.duration_seconds,
                flaky=t.flaky,
                file=t.file,
                nodeid=t.nodeid,
            )
            for t in payload.tests
        ]

        ci = CiRunInput(
            repo=payload.repo,
            commit_sha=payload.commit_sha,
            branch=payload.branch,
            provider=payload.provider,
            workflow_name=payload.workflow_name,
            run_id=payload.run_id,
            tests=tests,
            metrics=payload.metrics or {},
        )

        analysis = evaluate_ci_run(ci)
        decision = decide_gate(analysis)

        return GateDecisionPayload(
            allow=decision.allow,
            reason=decision.reason,
            risk_score=decision.risk_score,
            summary_metrics=decision.summary_metrics,
            recommendations=decision.recommendations,
        )

    return app


app = get_app()

