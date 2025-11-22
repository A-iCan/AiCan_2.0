"""
Pydantic request/response models for MergeProof SaaS API.

Clean, validated interfaces for all endpoints.
"""

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


# ============================================================================
# REQUEST MODELS
# ============================================================================

class CiRunInput(BaseModel):
    """
    Input for /v1/mergeproof/evaluate-ci endpoint.

    This is what GitHub Actions sends to us.
    Maps to the structured format that mergeproof.core.evaluate_ci_run() expects.
    """

    # Context
    repo_name: str = Field(..., description="e.g., 'org/repo'")
    commit_sha: str = Field(..., description="Full commit SHA (40 chars)")
    branch: Optional[str] = Field(None, description="e.g., 'main' or 'feature/xyz'")
    pull_request_number: Optional[int] = Field(None, description="PR # if this is a PR")

    # CI results (what we need to evaluate)
    test_count: int = Field(..., ge=0, description="Total tests run")
    test_passed: int = Field(..., ge=0, description="Tests that passed")
    test_failed: int = Field(..., ge=0, description="Tests that failed")
    test_skipped: int = Field(..., ge=0, description="Tests that were skipped")

    # Performance metrics
    duration_seconds: float = Field(..., ge=0, description="Total execution time")

    # Flakiness / reliability signals
    flake_score: Optional[float] = Field(None, ge=0, le=1, description="0=reliable, 1=very flaky")

    # Code metrics (if available)
    coverage_percent: Optional[float] = Field(None, ge=0, le=100, description="Code coverage %")
    lines_changed: Optional[int] = Field(None, ge=0, description="Lines changed in commit")
    files_changed: Optional[int] = Field(None, ge=0, description="Files changed in commit")

    # Additional context
    tags: Optional[List[str]] = Field(None, description="Labels: 'draft', 'wip', 'hotfix', etc.")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Arbitrary CI context")


class TenantRegisterInput(BaseModel):
    """Input for registering a new tenant."""
    name: str = Field(..., description="e.g., 'org/repo'")
    description: Optional[str] = Field(None, description="What is this repo for?")
    contact_email: Optional[str] = Field(None, description="Support contact")


# ============================================================================
# RESPONSE MODELS
# ============================================================================

class GatingDecision(BaseModel):
    """The core recommendation from MergeProof."""
    decision: str = Field(..., description="'allow' | 'block' | 'review'")
    confidence: int = Field(..., ge=0, le=100, description="Confidence in decision (0-100%)")
    reason: str = Field(..., description="Human-readable explanation")


class Signal(BaseModel):
    """A single signal/metric used in the decision."""
    name: str = Field(..., description="e.g., 'test_pass_rate', 'flake_score'")
    value: Any = Field(..., description="Numeric or string value")
    status: str = Field(..., description="'pass' | 'warn' | 'fail'")
    message: Optional[str] = Field(None, description="Explanation of this signal")


class Recommendation(BaseModel):
    """An actionable recommendation for the developer."""
    type: str = Field(..., description="'info' | 'warning' | 'critical'")
    title: str = Field(..., description="Short title")
    message: str = Field(..., description="Full message with context")
    action: Optional[str] = Field(None, description="Suggested action")


class CiEvaluationResponse(BaseModel):
    """
    Response from /v1/mergeproof/evaluate-ci endpoint.

    This is what we return to GitHub Actions (or customer CI system).
    """

    # The decision
    decision: GatingDecision = Field(..., description="Allow/block/review")

    # Supporting data
    signals: List[Signal] = Field(default_factory=list, description="Metrics used")
    recommendations: List[Recommendation] = Field(
        default_factory=list,
        description="Actions for developer"
    )

    # Metadata
    evaluation_id: str = Field(..., description="Unique ID for this evaluation (for logs)")
    evaluation_time_ms: int = Field(..., ge=0, description="How long the evaluation took")

    # For dashboard / monitoring
    repo_name: str = Field(..., description="The repo we evaluated")
    commit_sha: str = Field(..., description="The commit we evaluated")

    # Error handling (if evaluation failed)
    error: Optional[str] = Field(None, description="Error message if evaluation failed")
    error_type: Optional[str] = Field(None, description="Error category")


class TenantResponse(BaseModel):
    """Info about a tenant."""
    id: int
    name: str
    api_key: str
    created_at: str
    is_active: bool
    description: Optional[str] = None
    contact_email: Optional[str] = None


class HealthResponse(BaseModel):
    """Response from /health endpoint."""
    status: str = Field(..., description="'healthy' | 'degraded' | 'unhealthy'")
    version: str = Field(..., description="API version")
    timestamp: str = Field(..., description="ISO 8601 timestamp")
    uptime_seconds: float = Field(..., description="How long the service has been running")
    database: str = Field(..., description="Database status: 'ok' | 'error'")
    message: Optional[str] = Field(None, description="Additional status info")


# ============================================================================
# ERROR RESPONSES
# ============================================================================

class ErrorResponse(BaseModel):
    """Standard error response."""
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Human-readable message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional context")
    request_id: Optional[str] = Field(None, description="For support/debugging")
