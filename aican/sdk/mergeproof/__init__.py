"""
MergeProof SDK - Python client for code evaluation and analysis.
"""

from aican.sdk.mergeproof.client import MergeProofClient
from aican.sdk.mergeproof.models import (
    EvaluationRequest,
    EvaluationResult,
    PricingInfo,
    CodeEvaluationMetrics,
)
from aican.sdk.mergeproof.exceptions import (
    MergeProofException,
    AuthenticationError,
    APIError,
    ValidationError,
)

__version__ = "0.1.0"
__all__ = [
    "MergeProofClient",
    "EvaluationRequest",
    "EvaluationResult",
    "PricingInfo",
    "CodeEvaluationMetrics",
    "MergeProofException",
    "AuthenticationError",
    "APIError",
    "ValidationError",
]
