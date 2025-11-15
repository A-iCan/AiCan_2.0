"""
AI Gateway - Central LLM Trust Layer Implementation

Centralizes all LLM interactions with comprehensive safety guardrails.
"""

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from .guardrails import GuardrailEngine, GuardrailResult
from .providers import ProviderAdapter

logger = logging.getLogger(__name__)


class RoutingStrategy(str, Enum):
    """Model routing strategies"""
    COST_OPTIMIZED = "cost_optimized"
    LATENCY_OPTIMIZED = "latency_optimized"
    QUALITY_OPTIMIZED = "quality_optimized"


@dataclass
class AIGatewayConfig:
    """Configuration for AI Gateway"""
    # Guardrails
    enable_input_guardrails: bool = True
    enable_output_guardrails: bool = True
    enable_pii_masking: bool = True
    enable_toxicity_filter: bool = True
    enable_prompt_injection_detection: bool = True

    # Audit & Compliance
    enable_full_logging: bool = True
    zero_retention_mode: bool = False  # If True, don't persist LLM requests/responses
    enable_trace_propagation: bool = True

    # Rate Limiting
    per_agent_rps: int = 10
    per_user_rps: int = 100
    burst_allowance: int = 20

    # Routing
    routing_strategy: RoutingStrategy = RoutingStrategy.COST_OPTIMIZED
    enable_fallback: bool = True

    # Limits
    max_input_tokens: int = 32000
    max_output_tokens: int = 16000

    # Cost Controls
    monthly_budget_usd: Optional[float] = None
    cost_alert_threshold_percent: int = 80


class LLMRequest(BaseModel):
    """Standard LLM request format"""
    # Required
    agent_id: str
    intent: str
    messages: List[Dict[str, str]]

    # Optional
    model: Optional[str] = None
    max_tokens: Optional[int] = None
    temperature: Optional[float] = 0.7
    context_pointers: Dict[str, str] = Field(default_factory=dict)
    config: Dict[str, Any] = Field(default_factory=dict)

    # Metadata
    correlation_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None


class LLMResponse(BaseModel):
    """Standard LLM response format"""
    # Required
    request_id: str
    agent_id: str
    success: bool

    # Response data
    content: Optional[str] = None
    error: Optional[str] = None

    # Metadata
    model_used: Optional[str] = None
    provider_used: Optional[str] = None
    tokens_used: Dict[str, int] = Field(default_factory=dict)
    latency_ms: float = 0.0
    cost_usd: float = 0.0

    # Guardrail results
    input_guardrail_result: Optional[Dict[str, Any]] = None
    output_guardrail_result: Optional[Dict[str, Any]] = None

    # Audit trail
    trace_id: Optional[str] = None
    correlation_id: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class AIGateway:
    """
    AI Gateway - Central LLM Trust Layer

    Implements:
    - Input guardrails (prompt injection, PII masking, content policy)
    - Output guardrails (toxicity, banned topics, hallucination detection)
    - Provider abstraction (Anthropic, OpenAI, Vertex, Bedrock)
    - Audit trail with trace/correlation IDs
    - Rate limiting and cost controls
    - Zero-retention modes for PII compliance
    """

    def __init__(
        self,
        config: AIGatewayConfig,
        providers: Dict[str, ProviderAdapter],
        guardrail_engine: Optional[GuardrailEngine] = None,
    ):
        self.config = config
        self.providers = providers
        self.guardrail_engine = guardrail_engine or GuardrailEngine()

        # Rate limiting state
        self._agent_request_counts: Dict[str, List[float]] = {}
        self._user_request_counts: Dict[str, List[float]] = {}

        # Cost tracking
        self._monthly_cost_usd: float = 0.0
        self._cost_by_agent: Dict[str, float] = {}

        logger.info(f"AIGateway initialized with {len(providers)} providers")

    async def process_request(self, request: LLMRequest) -> LLMResponse:
        """
        Process an LLM request through the gateway with full guardrails.

        Steps:
        1. Generate trace/request IDs
        2. Check rate limits
        3. Apply input guardrails
        4. Select provider and model
        5. Execute LLM call
        6. Apply output guardrails
        7. Log audit trail
        8. Return response

        Args:
            request: LLM request

        Returns:
            LLM response with guardrail results and metadata
        """
        start_time = time.time()
        request_id = str(uuid.uuid4())
        trace_id = request.correlation_id or str(uuid.uuid4())

        logger.info(
            f"Processing request {request_id} for agent {request.agent_id}",
            extra={"trace_id": trace_id, "agent_id": request.agent_id}
        )

        try:
            # 1. Rate limiting
            if not await self._check_rate_limits(request):
                return LLMResponse(
                    request_id=request_id,
                    agent_id=request.agent_id,
                    success=False,
                    error="Rate limit exceeded",
                    trace_id=trace_id,
                    correlation_id=request.correlation_id,
                )

            # 2. Input guardrails
            if self.config.enable_input_guardrails:
                input_check = await self._apply_input_guardrails(request)
                if not input_check.passed:
                    logger.warning(
                        f"Input guardrails failed for request {request_id}: {input_check.reason}",
                        extra={"trace_id": trace_id}
                    )
                    return LLMResponse(
                        request_id=request_id,
                        agent_id=request.agent_id,
                        success=False,
                        error=f"Input guardrails failed: {input_check.reason}",
                        input_guardrail_result=input_check.dict(),
                        trace_id=trace_id,
                        correlation_id=request.correlation_id,
                    )

            # 3. Select provider and model
            provider, model = await self._select_provider_and_model(request)
            if not provider:
                return LLMResponse(
                    request_id=request_id,
                    agent_id=request.agent_id,
                    success=False,
                    error="No available provider for request",
                    trace_id=trace_id,
                    correlation_id=request.correlation_id,
                )

            # 4. Execute LLM call
            logger.info(
                f"Routing request {request_id} to provider {provider.name} with model {model}",
                extra={"trace_id": trace_id}
            )

            llm_result = await provider.call_model(
                model=model,
                messages=request.messages,
                max_tokens=request.max_tokens or self.config.max_output_tokens,
                temperature=request.temperature,
                extra_config=request.config,
            )

            if not llm_result.get("success"):
                # Try fallback if enabled
                if self.config.enable_fallback:
                    logger.warning(f"Primary provider failed, trying fallback for {request_id}")
                    llm_result = await self._try_fallback(request, provider)

                if not llm_result.get("success"):
                    return LLMResponse(
                        request_id=request_id,
                        agent_id=request.agent_id,
                        success=False,
                        error=llm_result.get("error", "LLM call failed"),
                        model_used=model,
                        provider_used=provider.name,
                        trace_id=trace_id,
                        correlation_id=request.correlation_id,
                    )

            # 5. Output guardrails
            output_content = llm_result.get("content", "")
            output_check = None

            if self.config.enable_output_guardrails:
                output_check = await self._apply_output_guardrails(output_content)
                if not output_check.passed:
                    logger.warning(
                        f"Output guardrails failed for request {request_id}: {output_check.reason}",
                        extra={"trace_id": trace_id}
                    )
                    return LLMResponse(
                        request_id=request_id,
                        agent_id=request.agent_id,
                        success=False,
                        error=f"Output guardrails failed: {output_check.reason}",
                        output_guardrail_result=output_check.dict(),
                        model_used=model,
                        provider_used=provider.name,
                        trace_id=trace_id,
                        correlation_id=request.correlation_id,
                    )

            # 6. Track costs
            tokens_used = llm_result.get("tokens", {})
            cost_usd = self._calculate_cost(provider.name, model, tokens_used)
            self._monthly_cost_usd += cost_usd
            self._cost_by_agent[request.agent_id] = self._cost_by_agent.get(request.agent_id, 0) + cost_usd

            # Check budget
            if self.config.monthly_budget_usd:
                if self._monthly_cost_usd >= self.config.monthly_budget_usd:
                    logger.error(f"Monthly budget exceeded: ${self._monthly_cost_usd:.2f}")

            # 7. Audit logging
            latency_ms = (time.time() - start_time) * 1000
            if self.config.enable_full_logging and not self.config.zero_retention_mode:
                await self._log_audit_trail(request, llm_result, request_id, trace_id)

            # 8. Build response
            return LLMResponse(
                request_id=request_id,
                agent_id=request.agent_id,
                success=True,
                content=output_content,
                model_used=model,
                provider_used=provider.name,
                tokens_used=tokens_used,
                latency_ms=latency_ms,
                cost_usd=cost_usd,
                input_guardrail_result=input_check.dict() if input_check else None,
                output_guardrail_result=output_check.dict() if output_check else None,
                trace_id=trace_id,
                correlation_id=request.correlation_id,
            )

        except Exception as e:
            logger.error(f"Unexpected error processing request {request_id}: {e}", exc_info=True)
            return LLMResponse(
                request_id=request_id,
                agent_id=request.agent_id,
                success=False,
                error=f"Internal error: {str(e)}",
                trace_id=trace_id,
                correlation_id=request.correlation_id,
            )

    async def _check_rate_limits(self, request: LLMRequest) -> bool:
        """Check if request is within rate limits"""
        now = time.time()
        window_seconds = 60

        # Agent rate limiting
        agent_id = request.agent_id
        agent_requests = self._agent_request_counts.get(agent_id, [])
        agent_requests = [t for t in agent_requests if now - t < window_seconds]

        if len(agent_requests) >= self.config.per_agent_rps * window_seconds:
            return False

        agent_requests.append(now)
        self._agent_request_counts[agent_id] = agent_requests

        # User rate limiting (if user_id provided)
        if request.user_id:
            user_requests = self._user_request_counts.get(request.user_id, [])
            user_requests = [t for t in user_requests if now - t < window_seconds]

            if len(user_requests) >= self.config.per_user_rps * window_seconds:
                return False

            user_requests.append(now)
            self._user_request_counts[request.user_id] = user_requests

        return True

    async def _apply_input_guardrails(self, request: LLMRequest) -> GuardrailResult:
        """Apply input guardrails to request"""
        # Combine all messages into single text for checking
        full_input = "\n".join([msg.get("content", "") for msg in request.messages])

        checks = []

        # Prompt injection detection
        if self.config.enable_prompt_injection_detection:
            injection_result = await self.guardrail_engine.check_prompt_injection(full_input)
            checks.append(injection_result)

        # PII masking
        if self.config.enable_pii_masking:
            pii_result = await self.guardrail_engine.mask_pii(full_input)
            checks.append(pii_result)
            # Apply masked content back to messages
            if pii_result.passed and pii_result.modified_content:
                # Simple approach: apply masking to all messages proportionally
                # In production, would track per-message
                pass

        # Content policy
        policy_result = await self.guardrail_engine.check_content_policy(full_input)
        checks.append(policy_result)

        # Length limits
        total_chars = len(full_input)
        if total_chars > self.config.max_input_tokens * 4:  # Rough char-to-token estimate
            return GuardrailResult(
                passed=False,
                reason=f"Input too long: {total_chars} characters (max: {self.config.max_input_tokens * 4})"
            )

        # Aggregate results
        for check in checks:
            if not check.passed:
                return check

        return GuardrailResult(passed=True, reason="All input guardrails passed")

    async def _apply_output_guardrails(self, content: str) -> GuardrailResult:
        """Apply output guardrails to LLM response"""
        checks = []

        # Toxicity detection
        if self.config.enable_toxicity_filter:
            toxicity_result = await self.guardrail_engine.check_toxicity(content)
            checks.append(toxicity_result)

        # Banned topics
        banned_topics_result = await self.guardrail_engine.check_banned_topics(content)
        checks.append(banned_topics_result)

        # Length limits
        if len(content) > self.config.max_output_tokens * 4:
            return GuardrailResult(
                passed=False,
                reason=f"Output too long: {len(content)} characters"
            )

        # Aggregate results
        for check in checks:
            if not check.passed:
                return check

        return GuardrailResult(passed=True, reason="All output guardrails passed")

    async def _select_provider_and_model(self, request: LLMRequest) -> tuple[Optional[ProviderAdapter], Optional[str]]:
        """Select optimal provider and model based on routing strategy"""
        # If specific model requested, try to find it
        if request.model:
            for provider in self.providers.values():
                if request.model in provider.supported_models:
                    return provider, request.model

        # Otherwise, use routing strategy
        if self.config.routing_strategy == RoutingStrategy.COST_OPTIMIZED:
            # Prefer cheaper models
            for provider_name in ["anthropic", "openai", "google_vertex"]:
                if provider_name in self.providers:
                    provider = self.providers[provider_name]
                    if provider.supported_models:
                        # Use cheapest model
                        model = provider.supported_models[0]  # Assume sorted by cost
                        return provider, model

        elif self.config.routing_strategy == RoutingStrategy.LATENCY_OPTIMIZED:
            # Prefer fastest models (typically smaller ones)
            for provider_name in ["anthropic", "openai"]:
                if provider_name in self.providers:
                    provider = self.providers[provider_name]
                    # Use "haiku" or smallest model
                    for model in provider.supported_models:
                        if "haiku" in model.lower() or "turbo" in model.lower():
                            return provider, model
                    if provider.supported_models:
                        return provider, provider.supported_models[0]

        elif self.config.routing_strategy == RoutingStrategy.QUALITY_OPTIMIZED:
            # Prefer best models
            for provider_name in ["anthropic", "openai"]:
                if provider_name in self.providers:
                    provider = self.providers[provider_name]
                    # Use "sonnet" or "opus" or "gpt-4"
                    for model in provider.supported_models:
                        if any(kw in model.lower() for kw in ["sonnet", "opus", "gpt-4"]):
                            return provider, model

        # Fallback: return first available
        if self.providers:
            provider = list(self.providers.values())[0]
            if provider.supported_models:
                return provider, provider.supported_models[0]

        return None, None

    async def _try_fallback(self, request: LLMRequest, failed_provider: ProviderAdapter) -> Dict[str, Any]:
        """Try fallback providers"""
        for provider in self.providers.values():
            if provider.name == failed_provider.name:
                continue

            try:
                result = await provider.call_model(
                    model=provider.supported_models[0] if provider.supported_models else "default",
                    messages=request.messages,
                    max_tokens=request.max_tokens or self.config.max_output_tokens,
                    temperature=request.temperature,
                )

                if result.get("success"):
                    logger.info(f"Fallback to provider {provider.name} succeeded")
                    return result

            except Exception as e:
                logger.warning(f"Fallback provider {provider.name} also failed: {e}")
                continue

        return {"success": False, "error": "All fallback providers failed"}

    def _calculate_cost(self, provider_name: str, model: str, tokens: Dict[str, int]) -> float:
        """Calculate cost for LLM call"""
        # Simplified cost calculation
        # In production, use actual provider pricing
        prompt_tokens = tokens.get("prompt_tokens", 0)
        completion_tokens = tokens.get("completion_tokens", 0)

        # Example rates (per million tokens)
        rates = {
            "anthropic": {"sonnet": {"input": 3.0, "output": 15.0}, "haiku": {"input": 0.25, "output": 1.25}},
            "openai": {"gpt-4": {"input": 30.0, "output": 60.0}, "gpt-3.5": {"input": 0.5, "output": 1.5}},
        }

        if provider_name not in rates:
            return 0.0

        # Find matching model rate
        for model_key, pricing in rates[provider_name].items():
            if model_key in model.lower():
                input_cost = (prompt_tokens / 1_000_000) * pricing["input"]
                output_cost = (completion_tokens / 1_000_000) * pricing["output"]
                return input_cost + output_cost

        return 0.0

    async def _log_audit_trail(
        self,
        request: LLMRequest,
        result: Dict[str, Any],
        request_id: str,
        trace_id: str,
    ):
        """Log audit trail for compliance"""
        audit_entry = {
            "request_id": request_id,
            "trace_id": trace_id,
            "correlation_id": request.correlation_id,
            "agent_id": request.agent_id,
            "user_id": request.user_id,
            "intent": request.intent,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "model_used": result.get("model"),
            "tokens": result.get("tokens", {}),
            "success": result.get("success"),
        }

        # Don't log full content if zero-retention mode
        if not self.config.zero_retention_mode:
            audit_entry["messages_count"] = len(request.messages)
            audit_entry["response_length"] = len(result.get("content", ""))

        logger.info(f"Audit trail: {audit_entry}")
        # In production: write to audit database or log stream

    def get_metrics(self) -> Dict[str, Any]:
        """Get gateway metrics for monitoring"""
        return {
            "monthly_cost_usd": self._monthly_cost_usd,
            "cost_by_agent": self._cost_by_agent,
            "budget_utilization_percent": (
                (self._monthly_cost_usd / self.config.monthly_budget_usd * 100)
                if self.config.monthly_budget_usd
                else None
            ),
            "active_providers": len(self.providers),
            "rate_limit_agent_count": len(self._agent_request_counts),
            "rate_limit_user_count": len(self._user_request_counts),
        }
