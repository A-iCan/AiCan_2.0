"""
API routes for MergeProof SaaS.

v0: Minimal set of endpoints
- POST /v1/mergeproof/evaluate-ci (main evaluation endpoint)
- POST /v1/mergeproof/register-repo (tenant registration)
- GET  /health (health check)
"""

import json
import logging
import time
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .auth import validate_api_key, generate_api_key
from .db import (
    get_db,
    create_tenant,
    log_api_call,
    CiEvaluation,
    Tenant,
)
from .models import (
    CiRunInput,
    CiEvaluationResponse,
    TenantRegisterInput,
    TenantResponse,
    GatingDecision,
    Signal,
    Recommendation,
    ErrorResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/mergeproof", tags=["mergeproof"])


# ============================================================================
# MAIN EVALUATION ENDPOINT
# ============================================================================

@router.post(
    "/evaluate-ci",
    response_model=CiEvaluationResponse,
    summary="Evaluate CI run using MergeProof",
    description="Accepts CI test results and returns gating decision + recommendations",
)
async def evaluate_ci(
    request: CiRunInput,
    tenant_id: int = Depends(validate_api_key),
    db: Session = Depends(get_db),
):
    """
    Evaluate a CI run and return MergeProof decision.

    This is the main endpoint called by GitHub Actions.

    Calls: mergeproof.core.evaluate_ci_run(request)

    TODO (for CU to implement):
      1. Call mergeproof.core.evaluate_ci_run(request) here
      2. Extract decision, signals, recommendations from result
      3. Store in database (CiEvaluation model)
      4. Return response
    """

    start_time = time.time()
    eval_id = f"eval_{tenant_id}_{int(time.time() * 1000)}"

    try:
        logger.info(f"[{eval_id}] Evaluating CI run: {request.repo_name} @ {request.commit_sha[:8]}")

        # ====================================================================
        # TODO: CALL MERGEPROOF CORE HERE
        # ====================================================================
        # from aican.mergeproof.core import evaluate_ci_run
        # core_result = evaluate_ci_run(request)
        #
        # Then extract:
        #   decision = core_result.decision  # "allow" | "block" | "review"
        #   confidence = core_result.confidence  # 0-100
        #   reason = core_result.reason
        #   signals = core_result.signals  # List of Signal objects
        #   recommendations = core_result.recommendations  # List of Recommendation objects
        # ====================================================================

        # STUB IMPLEMENTATION (remove when core is ready)
        # This is just to demonstrate the API shape
        test_pass_rate = (
            request.test_passed / request.test_count * 100
            if request.test_count > 0
            else 0
        )

        # Simple heuristic: allow if pass rate > 90%
        if test_pass_rate >= 90:
            decision_str = "allow"
            confidence = 95
            reason = "Test pass rate is acceptable"
        elif test_pass_rate >= 70:
            decision_str = "review"
            confidence = 70
            reason = "Test pass rate is borderline; manual review recommended"
        else:
            decision_str = "block"
            confidence = 95
            reason = "Test pass rate is too low; fix tests before merge"

        signals = [
            Signal(
                name="test_pass_rate",
                value=round(test_pass_rate, 1),
                status="pass" if test_pass_rate >= 90 else "fail",
                message=f"{request.test_passed} / {request.test_count} tests passed"
            ),
            Signal(
                name="flake_score",
                value=request.flake_score or 0.0,
                status="pass" if (request.flake_score or 0) < 0.2 else "warn",
                message="Reliability of tests" if request.flake_score else "Not provided"
            ),
        ]

        recommendations = []
        if test_pass_rate < 90:
            recommendations.append(
                Recommendation(
                    type="critical",
                    title="Improve test pass rate",
                    message=f"Only {test_pass_rate:.1f}% of tests passed. Debug failures and rerun.",
                    action="Fix failing tests and push new commit"
                )
            )

        # ====================================================================
        # STORE IN DATABASE
        # ====================================================================

        evaluation_time_ms = int((time.time() - start_time) * 1000)

        eval_record = CiEvaluation(
            tenant_id=tenant_id,
            repo_name=request.repo_name,
            commit_sha=request.commit_sha,
            branch=request.branch,
            pull_request_number=request.pull_request_number,
            decision=decision_str,
            confidence=confidence,
            signals_json=json.dumps([s.dict() for s in signals]),
            recommendations_json=json.dumps([r.dict() for r in recommendations]),
            evaluation_time_ms=evaluation_time_ms,
        )

        db.add(eval_record)
        db.commit()
        db.refresh(eval_record)

        logger.info(
            f"[{eval_id}] Evaluation complete: {decision_str} (confidence: {confidence}%) "
            f"in {evaluation_time_ms}ms"
        )

        # ====================================================================
        # RETURN RESPONSE
        # ====================================================================

        return CiEvaluationResponse(
            decision=GatingDecision(
                decision=decision_str,
                confidence=confidence,
                reason=reason
            ),
            signals=signals,
            recommendations=recommendations,
            evaluation_id=eval_id,
            evaluation_time_ms=evaluation_time_ms,
            repo_name=request.repo_name,
            commit_sha=request.commit_sha,
        )

    except Exception as e:
        logger.error(f"[{eval_id}] Evaluation failed: {str(e)}", exc_info=True)

        evaluation_time_ms = int((time.time() - start_time) * 1000)

        # Store error in database
        eval_record = CiEvaluation(
            tenant_id=tenant_id,
            repo_name=request.repo_name,
            commit_sha=request.commit_sha,
            decision="error",
            confidence=0,
            signals_json="{}",
            recommendations_json="{}",
            evaluation_time_ms=evaluation_time_ms,
            error_message=str(e),
            error_type=type(e).__name__,
        )
        db.add(eval_record)
        db.commit()

        raise HTTPException(
            status_code=500,
            detail=f"Evaluation failed: {str(e)}"
        )


# ============================================================================
# TENANT REGISTRATION (v0: Manual API call; v1: GitHub App)
# ============================================================================

@router.post(
    "/register-repo",
    response_model=TenantResponse,
    summary="Register a new repo",
    description="Create a new tenant and get API key",
)
async def register_repo(
    request: TenantRegisterInput,
    db: Session = Depends(get_db),
):
    """
    Register a new repository for MergeProof evaluation.

    v0: Simple endpoint that returns an API key
    v1: Integrate with GitHub App for auto-registration

    SECURITY WARNING: This endpoint should be behind additional authentication
    (e.g., admin API key, or GitHub OAuth). For v0, we keep it simple.
    """

    # Check if tenant already exists
    existing = db.query(Tenant).filter(Tenant.name == request.name).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Tenant '{request.name}' already exists"
        )

    # Generate API key
    api_key = generate_api_key()

    # Create tenant
    try:
        tenant = create_tenant(
            db,
            name=request.name,
            api_key=api_key,
            description=request.description,
            contact_email=request.contact_email,
        )

        logger.info(f"New tenant registered: {request.name}")

        return TenantResponse(
            id=tenant.id,
            name=tenant.name,
            api_key=api_key,  # Return it once (customer must save!)
            created_at=tenant.created_at.isoformat(),
            is_active=tenant.is_active,
            description=tenant.description,
            contact_email=tenant.contact_email,
        )

    except Exception as e:
        logger.error(f"Failed to register tenant: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to register tenant"
        )


# ============================================================================
# HEALTH CHECK
# ============================================================================

@router.get(
    "/health",
    summary="Health check",
    description="Check if the service is running",
)
async def health_check(db: Session = Depends(get_db)):
    """
    Simple health check for deployment and monitoring.

    Returns basic info about service status.
    """

    try:
        # Quick database check (verify connection works)
        from .db import Tenant
        db.query(Tenant).first()
        db_status = "ok"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = "error"

    return {
        "status": "healthy" if db_status == "ok" else "degraded",
        "version": "0.1.0",
        "timestamp": datetime.utcnow().isoformat(),
        "uptime_seconds": 0,  # TODO: Track actual uptime
        "database": db_status,
    }


# ============================================================================
# IMPORT FIX
# ============================================================================

from . import models  # noqa: E402, F401 (import after defining routes)
