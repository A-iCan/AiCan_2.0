"""
AI Gateway Client - Simple client library for agents to call the gateway

Provides easy-to-use interface for agents to make LLM calls through the gateway.
"""

import logging
from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel

from .gateway import LLMRequest, LLMResponse

logger = logging.getLogger(__name__)


class AIGatewayClient:
    """
    Client for calling AI Gateway from agents

    Usage:
        client = AIGatewayClient(endpoint="https://ai-gateway.aican.internal")
        response = await client.call_model(
            agent_id="my-agent",
            intent="code_generation",
            messages=[
                {"role": "user", "content": "Write a Python function to reverse a string"}
            ]
        )

        if response.success:
            print(response.content)
        else:
            print(f"Error: {response.error}")
    """

    def __init__(
        self,
        endpoint: str,
        api_key: Optional[str] = None,
        timeout_seconds: int = 120,
    ):
        """
        Initialize AI Gateway client

        Args:
            endpoint: Gateway endpoint URL
            api_key: Optional API key for authentication
            timeout_seconds: Request timeout
        """
        self.endpoint = endpoint.rstrip("/")
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds

        # Create HTTP client
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        self.http_client = httpx.AsyncClient(
            headers=headers,
            timeout=timeout_seconds,
        )

    async def call_model(
        self,
        agent_id: str,
        intent: str,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
        context_pointers: Optional[Dict[str, str]] = None,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        **extra_config,
    ) -> LLMResponse:
        """
        Call LLM model through gateway

        Args:
            agent_id: Agent identifier
            intent: Intent/purpose of the call
            messages: List of messages (role, content)
            model: Optional specific model
            max_tokens: Optional max tokens
            temperature: Sampling temperature
            context_pointers: Optional pointers to context (URLs, etc.)
            correlation_id: Optional correlation ID for tracking
            user_id: Optional user ID
            **extra_config: Additional config passed to provider

        Returns:
            LLMResponse with result
        """
        try:
            request = LLMRequest(
                agent_id=agent_id,
                intent=intent,
                messages=messages,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                context_pointers=context_pointers or {},
                config=extra_config,
                correlation_id=correlation_id,
                user_id=user_id,
            )

            # Make HTTP call to gateway
            response = await self.http_client.post(
                f"{self.endpoint}/v1/completions",
                json=request.dict(),
            )

            response.raise_for_status()

            # Parse response
            result_data = response.json()
            return LLMResponse(**result_data)

        except httpx.HTTPStatusError as e:
            logger.error(f"Gateway HTTP error: {e.response.status_code} - {e.response.text}")
            return LLMResponse(
                request_id="error",
                agent_id=agent_id,
                success=False,
                error=f"Gateway error: {e.response.status_code}",
            )

        except Exception as e:
            logger.error(f"Unexpected error calling gateway: {e}", exc_info=True)
            return LLMResponse(
                request_id="error",
                agent_id=agent_id,
                success=False,
                error=f"Client error: {str(e)}",
            )

    async def get_metrics(self) -> Dict[str, Any]:
        """
        Get gateway metrics

        Returns:
            Dict with gateway metrics
        """
        try:
            response = await self.http_client.get(f"{self.endpoint}/v1/metrics")
            response.raise_for_status()
            return response.json()

        except Exception as e:
            logger.error(f"Error fetching metrics: {e}")
            return {"error": str(e)}

    async def health_check(self) -> bool:
        """
        Check gateway health

        Returns:
            True if healthy, False otherwise
        """
        try:
            response = await self.http_client.get(f"{self.endpoint}/health")
            return response.status_code == 200

        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False

    async def close(self):
        """Close HTTP client"""
        await self.http_client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


# Convenience function for simple calls
async def call_llm(
    agent_id: str,
    prompt: str,
    gateway_endpoint: str = "http://localhost:8000",
    **kwargs,
) -> str:
    """
    Convenience function for simple LLM calls

    Args:
        agent_id: Agent identifier
        prompt: User prompt
        gateway_endpoint: Gateway endpoint
        **kwargs: Additional arguments for call_model

    Returns:
        Response content as string

    Usage:
        content = await call_llm(
            agent_id="my-agent",
            prompt="What is Python?",
        )
    """
    async with AIGatewayClient(endpoint=gateway_endpoint) as client:
        response = await client.call_model(
            agent_id=agent_id,
            intent="simple_query",
            messages=[{"role": "user", "content": prompt}],
            **kwargs,
        )

        if response.success:
            return response.content or ""
        else:
            raise RuntimeError(f"LLM call failed: {response.error}")
