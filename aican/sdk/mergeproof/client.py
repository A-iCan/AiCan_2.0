"""MergeProof API Client - Async/Sync Support"""

import httpx
import asyncio
from typing import Optional, Dict, Any
from aican.sdk.mergeproof.models import (
    EvaluationRequest,
    EvaluationResult,
    CodeLanguage,
    AuthenticationError,
    ValidationError,
    APIError,
)


class MergeProofClient:
    """Production-grade MergeProof API client with async/sync support"""

    def __init__(self, api_key: str, base_url: str = "http://localhost:8000", timeout: int = 30):
        """Initialize client with API key"""
        if not api_key:
            raise AuthenticationError("API key is required")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(timeout=self.timeout)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._client:
            await self._client.aclose()

    def _get_headers(self) -> Dict[str, str]:
        """Get request headers with authentication"""
        return {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json",
        }

    async def evaluate(self, code: str, language: str, **kwargs) -> EvaluationResult:
        """Async evaluate code"""
        if not self._client:
            self._client = httpx.AsyncClient(timeout=self.timeout)

        request = EvaluationRequest(code=code, language=language, **kwargs)
        try:
            response = await self._client.post(
                f"{self.base_url}/api/v1/mergeproof/evaluate",
                json=request.to_dict(),
                headers=self._get_headers(),
            )
            response.raise_for_status()
            return EvaluationResult.from_dict(response.json())
        except httpx.HTTPError as e:
            raise APIError(f"API request failed: {e}")

    def evaluate_sync(self, code: str, language: str, **kwargs) -> EvaluationResult:
        """Sync evaluate code (wrapper around async)"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self.evaluate(code, language, **kwargs))
        finally:
            loop.close()
