#!/usr/bin/env python3
"""
MergeProof SDK Client - Async/sync HTTP client for MergeProof API.
"""

import asyncio
import httpx
from typing import Optional, List, Union
from datetime import datetime, timezone

from aican.sdk.mergeproof.models import (
    EvaluationRequest,
    EvaluationResult,
    EvaluationCriteria,
    CodeLanguage,
    PricingInfo,
    PricingTier,
    BatchEvaluationRequest,
    BatchEvaluationResult,
    HealthCheckResponse,
)
from aican.sdk.mergeproof.exceptions import (
    MergeProofException,
    AuthenticationError,
    APIError,
    ValidationError,
)


class MergeProofClient:
    """
    Async-native client for MergeProof API.

    Supports both async and sync usage patterns. Implements automatic
    retry with exponential backoff and comprehensive error handling.

    Example:
        Async usage:
        ```python
        async with MergeProofClient(api_key="your-key") as client:
            result = await client.evaluate_code(
                code="def hello(): pass",
                language="python"
            )
            print(result.metrics.overall_score)
        ```

        Sync usage:
        ```python
        client = MergeProofClient(api_key="your-key")
        result = client.evaluate_code_sync(
            code="def hello(): pass",
            language="python"
        )
        print(result.metrics.overall_score)
        ```
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.mergeproof.com/v1",
        timeout: int = 300,
        max_retries: int = 3,
    ):
        """
        Initialize MergeProof client.

        Args:
            api_key: API key for authentication
            base_url: Base URL of MergeProof API
            timeout: Request timeout in seconds
            max_retries: Maximum number of retries on failure

        Raises:
            ValidationError: If api_key is empty
        """
        if not api_key:
            raise ValidationError("API key cannot be empty")

        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        """Async context manager entry."""
        self._client = httpx.AsyncClient(
            timeout=self.timeout,
            headers={"X-API-Key": self.api_key},
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self._client:
            await self._client.aclose()

    def _ensure_client(self) -> httpx.AsyncClient:
        """Ensure async client exists."""
        if not self._client:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                headers={"X-API-Key": self.api_key},
            )
        return self._client

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        json: Optional[dict] = None,
        **kwargs,
    ) -> dict:
        """
        Make HTTP request with retry logic.

        Args:
            method: HTTP method
            endpoint: API endpoint (without base URL)
            json: JSON body
            **kwargs: Additional arguments to pass to httpx

        Returns:
            Response JSON as dict

        Raises:
            AuthenticationError: If authentication fails
            APIError: If API request fails
        """
        client = self._ensure_client()
        url = f"{self.base_url}{endpoint}"
        last_error = None

        for attempt in range(self.max_retries):
            try:
                response = await client.request(method, url, json=json, **kwargs)

                if response.status_code == 401:
                    raise AuthenticationError("Authentication failed - invalid API key")

                if response.status_code >= 400:
                    try:
                        error_data = response.json()
                    except Exception:
                        error_data = {"error": response.text}

                    raise APIError(
                        f"API request failed: {response.status_code}",
                        code=str(response.status_code),
                        details=error_data.get("details", response.text),
                    )

                return response.json()

            except (httpx.TimeoutException, httpx.ConnectError) as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
                continue

        raise APIError(
            "Request failed after retries",
            code="NETWORK_ERROR",
            details=str(last_error),
        )

    async def evaluate_code(
        self,
        code: str,
        language: Union[str, CodeLanguage],
        criteria: Union[str, EvaluationCriteria] = EvaluationCriteria.ALL,
        context: Optional[str] = None,
        include_suggestions: bool = True,
    ) -> EvaluationResult:
        """
        Evaluate code asynchronously.

        Args:
            code: Code to evaluate
            language: Programming language
            criteria: Evaluation criteria
            context: Additional context about code
            include_suggestions: Include fix suggestions

        Returns:
            EvaluationResult with metrics and issues

        Raises:
            ValidationError: If input validation fails
            APIError: If API request fails
        """
        if not code or not code.strip():
            raise ValidationError("Code cannot be empty")

        if isinstance(language, str):
            try:
                language = CodeLanguage(language)
            except ValueError:
                raise ValidationError(f"Unsupported language: {language}")

        if isinstance(criteria, str):
            try:
                criteria = EvaluationCriteria(criteria)
            except ValueError:
                raise ValidationError(f"Unsupported criteria: {criteria}")

        request = EvaluationRequest(
            code=code,
            language=language,
            criteria=criteria,
            context=context,
            include_suggestions=include_suggestions,
        )

        response = await self._make_request(
            "POST", "/evaluations", json=request.model_dump()
        )

        return EvaluationResult(**response)

    def evaluate_code_sync(
        self,
        code: str,
        language: Union[str, CodeLanguage],
        criteria: Union[str, EvaluationCriteria] = EvaluationCriteria.ALL,
        context: Optional[str] = None,
        include_suggestions: bool = True,
    ) -> EvaluationResult:
        """
        Evaluate code synchronously (blocking).

        Args:
            code: Code to evaluate
            language: Programming language
            criteria: Evaluation criteria
            context: Additional context about code
            include_suggestions: Include fix suggestions

        Returns:
            EvaluationResult with metrics and issues
        """
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(
                self.evaluate_code(code, language, criteria, context, include_suggestions)
            )
        finally:
            loop.close()

    async def get_evaluation(self, evaluation_id: str) -> EvaluationResult:
        """
        Retrieve a previous evaluation by ID.

        Args:
            evaluation_id: Evaluation ID

        Returns:
            EvaluationResult

        Raises:
            ValidationError: If ID is invalid
            APIError: If retrieval fails
        """
        if not evaluation_id or not evaluation_id.strip():
            raise ValidationError("Evaluation ID cannot be empty")

        response = await self._make_request("GET", f"/evaluations/{evaluation_id}")
        return EvaluationResult(**response)

    async def batch_evaluate(
        self, requests: List[EvaluationRequest]
    ) -> BatchEvaluationResult:
        """
        Evaluate multiple code snippets in batch.

        Args:
            requests: List of evaluation requests

        Returns:
            BatchEvaluationResult with all results

        Raises:
            ValidationError: If requests invalid
            APIError: If batch fails
        """
        if not requests:
            raise ValidationError("At least one request is required")

        batch = BatchEvaluationRequest(evaluations=requests)
        response = await self._make_request(
            "POST", "/evaluations/batch", json=batch.model_dump()
        )

        return BatchEvaluationResult(**response)

    async def get_pricing(self) -> List[PricingInfo]:
        """
        Get current pricing information.

        Returns:
            List of pricing tiers

        Raises:
            APIError: If request fails
        """
        response = await self._make_request("GET", "/pricing")
        return [PricingInfo(**tier) for tier in response.get("tiers", [])]

    def get_pricing_sync(self) -> List[PricingInfo]:
        """Get pricing information synchronously."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self.get_pricing())
        finally:
            loop.close()

    async def health_check(self) -> HealthCheckResponse:
        """
        Check API health status.

        Returns:
            HealthCheckResponse with status and checks

        Raises:
            APIError: If health check fails
        """
        response = await self._make_request("GET", "/health")
        return HealthCheckResponse(**response)

    def health_check_sync(self) -> HealthCheckResponse:
        """Check API health synchronously."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self.health_check())
        finally:
            loop.close()

    async def close(self):
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    def __repr__(self) -> str:
        """String representation."""
        return f"MergeProofClient(base_url={self.base_url})"
