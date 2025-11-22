"""
MergeProof Python SDK

Production-grade SDK for integrating with MergeProof code evaluation API.
Supports async/await and synchronous usage patterns.

Example:
    Async usage:
    >>> from mergeproof import MergeProofClient
    >>> async with MergeProofClient(api_key="key") as client:
    ...     result = await client.evaluate(
    ...         code="def hello(): pass",
    ...         language="python"
    ...     )

    Sync usage:
    >>> client = MergeProofClient(api_key="key")
    >>> result = client.evaluate_sync(code="...", language="python")
"""

from aican.sdk.mergeproof.client import MergeProofClient
from aican.sdk.mergeproof.models import (
    EvaluationRequest,
    EvaluationResult,
    CodeLanguage,
)

__version__ = "0.1.0"
__all__ = ["MergeProofClient", "EvaluationRequest", "EvaluationResult", "CodeLanguage"]
