#!/usr/bin/env python3
"""
MergeProof SDK Data Models - Request/Response types with validation.
"""

from typing import List, Dict, Any, Optional
from enum import Enum
from pydantic import BaseModel, Field


class CodeLanguage(str, Enum):
    """Supported programming languages for code evaluation."""

    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    JAVA = "java"
    CSHARP = "csharp"
    GOLANG = "golang"
    RUST = "rust"
    CPP = "cpp"
    BASH = "bash"
    SQL = "sql"


class EvaluationCriteria(str, Enum):
    """Code evaluation criteria."""

    QUALITY = "quality"
    PERFORMANCE = "performance"
    SECURITY = "security"
    MAINTAINABILITY = "maintainability"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    ALL = "all"


class SeverityLevel(str, Enum):
    """Issue severity levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Issue(BaseModel):
    """Code quality issue found during evaluation."""

    id: str = Field(..., description="Unique issue identifier")
    severity: SeverityLevel = Field(..., description="Issue severity level")
    category: str = Field(..., description="Issue category (e.g., 'security', 'performance')")
    title: str = Field(..., description="Issue title")
    description: str = Field(..., description="Detailed issue description")
    line: int = Field(..., description="Line number where issue found")
    column: Optional[int] = Field(None, description="Column number where issue found")
    code_snippet: Optional[str] = Field(None, description="Code snippet with issue")
    suggestion: Optional[str] = Field(None, description="Suggested fix")
    documentation_url: Optional[str] = Field(
        None, description="URL to documentation about this issue"
    )


class CodeMetric(BaseModel):
    """Code quality metric."""

    name: str = Field(..., description="Metric name")
    value: float = Field(..., description="Metric value")
    unit: Optional[str] = Field(None, description="Metric unit (e.g., '%', 'ms')")
    baseline: Optional[float] = Field(None, description="Baseline value for comparison")
    status: str = Field("neutral", description="Status: improved, degraded, or neutral")


class CodeEvaluationMetrics(BaseModel):
    """Metrics from code evaluation."""

    overall_score: float = Field(..., description="Overall code quality score (0-100)")
    quality_score: float = Field(..., description="Code quality score (0-100)")
    performance_score: float = Field(..., description="Performance score (0-100)")
    security_score: float = Field(..., description="Security score (0-100)")
    maintainability_score: float = Field(..., description="Maintainability score (0-100)")
    test_coverage: float = Field(..., description="Test coverage percentage (0-100)")
    metrics: List[CodeMetric] = Field(default_factory=list, description="Detailed metrics")
    issues_by_severity: Dict[str, int] = Field(
        default_factory=dict, description="Count of issues by severity"
    )


class EvaluationRequest(BaseModel):
    """Request to evaluate code."""

    code: str = Field(..., description="Code to evaluate")
    language: CodeLanguage = Field(..., description="Programming language")
    criteria: EvaluationCriteria = Field(
        default=EvaluationCriteria.ALL, description="Evaluation criteria"
    )
    context: Optional[str] = Field(None, description="Additional context about the code")
    include_suggestions: bool = Field(
        default=True, description="Include fix suggestions in response"
    )
    timeout: int = Field(default=300, description="Evaluation timeout in seconds")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Custom metadata")


class EvaluationResult(BaseModel):
    """Result from code evaluation."""

    evaluation_id: str = Field(..., description="Unique evaluation identifier")
    status: str = Field(..., description="Evaluation status: completed, in_progress, failed")
    code_snippet: str = Field(..., description="Original code evaluated")
    language: CodeLanguage = Field(..., description="Code language")
    metrics: CodeEvaluationMetrics = Field(..., description="Code evaluation metrics")
    issues: List[Issue] = Field(default_factory=list, description="Issues found")
    summary: str = Field(..., description="Human-readable evaluation summary")
    recommendations: List[str] = Field(
        default_factory=list, description="Improvement recommendations"
    )
    timestamp: str = Field(..., description="ISO-8601 timestamp of evaluation")
    processing_time_ms: float = Field(..., description="Evaluation processing time in ms")
    cost: float = Field(..., description="Cost of this evaluation in USD")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Custom metadata")


class PricingTier(str, Enum):
    """Pricing tiers."""

    STANDARD = "standard"
    RUSH = "rush"
    ENTERPRISE = "enterprise"


class PricingInfo(BaseModel):
    """Pricing information for MergeProof service."""

    tier: PricingTier = Field(..., description="Pricing tier")
    name: str = Field(..., description="Tier name")
    description: str = Field(..., description="Tier description")
    price_per_evaluation: float = Field(..., description="Price per evaluation in USD")
    max_code_length: int = Field(..., description="Maximum code length in characters")
    estimated_processing_time_ms: int = Field(
        ..., description="Estimated processing time in milliseconds"
    )
    features: List[str] = Field(default_factory=list, description="Features included in tier")
    support_level: str = Field(..., description="Support level (e.g., email, priority)")


class AuthenticationError(BaseModel):
    """Authentication error response."""

    error: str = Field(..., description="Error message")
    code: str = Field(default="AUTH_ERROR", description="Error code")
    details: Optional[str] = Field(None, description="Additional error details")


class APIError(BaseModel):
    """API error response."""

    error: str = Field(..., description="Error message")
    code: str = Field(..., description="Error code")
    status_code: int = Field(..., description="HTTP status code")
    details: Optional[str] = Field(None, description="Additional error details")
    request_id: Optional[str] = Field(None, description="Request ID for tracking")


class HealthCheckResponse(BaseModel):
    """Health check response."""

    status: str = Field(..., description="Health status: healthy, degraded, unhealthy")
    version: str = Field(..., description="API version")
    timestamp: str = Field(..., description="ISO-8601 timestamp")
    checks: Dict[str, Any] = Field(
        default_factory=dict, description="Individual component health checks"
    )


class BatchEvaluationRequest(BaseModel):
    """Request to evaluate multiple code snippets."""

    evaluations: List[EvaluationRequest] = Field(
        ..., description="List of evaluation requests", min_items=1
    )
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Batch metadata")


class BatchEvaluationResult(BaseModel):
    """Result from batch evaluation."""

    batch_id: str = Field(..., description="Unique batch identifier")
    status: str = Field(..., description="Batch status: completed, in_progress, failed")
    results: List[EvaluationResult] = Field(..., description="Evaluation results")
    failed_count: int = Field(default=0, description="Number of failed evaluations")
    total_cost: float = Field(..., description="Total cost of batch in USD")
    timestamp: str = Field(..., description="ISO-8601 timestamp")
