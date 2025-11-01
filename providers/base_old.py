from __future__ import annotations

import asyncio
import hashlib
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential_jitter

from configs.settings import settings
from observability.metrics import COST, PROVIDER_ERRORS, TOKENS


class ProviderError(Exception): ...


class ProviderRateLimit(ProviderError): ...


class ProviderServerError(ProviderError): ...


class ProviderContentFiltered(ProviderError): ...


class ProviderBudgetExceeded(ProviderError): ...


@dataclass
class LLMRequest:
    model: str
    messages: list[dict[str, str]]
    temperature: float = 0.2
    max_tokens: int = 1024
    stream: bool = False
    extra: Dict[str, Any] | None = None


@dataclass
class LLMResponse:
    content: str
    tokens_in: int
    tokens_out: int
    model: str
    raw: Dict[str, Any]


def _cassette_key(req: LLMRequest) -> str:
    h = hashlib.sha256()
    h.update(req.model.encode())
    h.update(json.dumps(req.messages, sort_keys=True).encode())
    h.update(str(req.temperature).encode())
    h.update(str(req.max_tokens).encode())
    return h.hexdigest()


def _cassette_path(key: str) -> str:
    os.makedirs(settings.provider_cassette_path, exist_ok=True)
    return os.path.join(settings.provider_cassette_path, f"{key}.json")


class Budget:
    def __init__(self, tokens: int, cost_usd: float):
        self.tokens_remaining = tokens
        self.cost_remaining = cost_usd

    def check_and_debit(self, tokens_in: int, tokens_out: int, cost_usd: float) -> None:
        if tokens_in + tokens_out > self.tokens_remaining or cost_usd > self.cost_remaining:
            raise ProviderBudgetExceeded("Budget exhausted")
        self.tokens_remaining -= tokens_in + tokens_out
        self.cost_remaining -= cost_usd


class LLMClient:
    def __init__(
        self,
        api_base: str = "https://api.openai.com/v1",
        model_pricing: Dict[str, Dict[str, float]] | None = None,
    ):
        self.api_base = api_base
        self.client = httpx.AsyncClient(timeout=30.0)
        # USD per 1K tokens (example values)
        self.pricing = model_pricing or {"gpt-4o-mini": {"in": 0.00015, "out": 0.0006}}
        self.budget = Budget(settings.run_token_budget, settings.run_cost_budget_usd)

    async def close(self) -> None:
        await self.client.aclose()

    def _estimate_cost(self, model: str, tokens_in: int, tokens_out: int) -> float:
        p = self.pricing.get(model, {"in": 0.0001, "out": 0.0004})
        return (tokens_in / 1000.0) * p["in"] + (tokens_out / 1000.0) * p["out"]

    def _record(self, key: str, resp: LLMResponse) -> None:
        path = _cassette_path(key)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(resp.raw, f)

    def _replay(self, key: str) -> Optional[Dict[str, Any]]:
        path = _cassette_path(key)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    @retry(
        reraise=True,
        stop=stop_after_attempt(5),
        wait=wait_exponential_jitter(initial=0.5, max=8),
        retry=retry_if_exception_type((ProviderRateLimit, ProviderServerError)),
    )
    async def complete(self, req: LLMRequest) -> LLMResponse:
        key = _cassette_key(req)
        mode = settings.provider_mode

        if mode == "replay":
            raw = self._replay(key)
            if raw is None:
                raise ProviderError(f"No cassette found for key {key}")
            return LLMResponse(
                content=raw["content"],
                tokens_in=raw["tokens_in"],
                tokens_out=raw["tokens_out"],
                model=raw.get("model", req.model),
                raw=raw,
            )

        if mode == "record":
            resp = await self._live_call(req)
            self._record(key, resp)
            return resp

        # live
        return await self._live_call(req)

    async def _live_call(self, req: LLMRequest) -> LLMResponse:
        # Example: OpenAI Chat Completions format
        headers = {"Authorization": f"Bearer {os.getenv('OPENAI_API_KEY', '')}"}
        payload = {
            "model": req.model,
            "messages": req.messages,
            "temperature": req.temperature,
            "max_tokens": req.max_tokens,
            "stream": False,
        }

        try:
            r = await self.client.post(
                f"{self.api_base}/chat/completions", headers=headers, json=payload
            )
        except httpx.TransportError as e:
            PROVIDER_ERRORS.labels(type="transport", model=req.model).inc()
            raise ProviderServerError(str(e)) from e

        if r.status_code == 429:
            PROVIDER_ERRORS.labels(type="429", model=req.model).inc()
            raise ProviderRateLimit(r.text)
        if r.status_code >= 500:
            PROVIDER_ERRORS.labels(type="5xx", model=req.model).inc()
            raise ProviderServerError(r.text)
        if r.status_code >= 400:
            PROVIDER_ERRORS.labels(type="4xx", model=req.model).inc()
            raise ProviderError(r.text)

        data = r.json()
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {"prompt_tokens": 0, "completion_tokens": 0})
        tokens_in, tokens_out = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)

        est_cost = self._estimate_cost(req.model, tokens_in, tokens_out)
        self.budget.check_and_debit(tokens_in, tokens_out, est_cost)
        TOKENS.labels(direction="in", model=req.model).inc(tokens_in)
        TOKENS.labels(direction="out", model=req.model).inc(tokens_out)
        COST.labels(model=req.model).inc(est_cost)

        raw = {
            "content": content,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "model": req.model,
            "usage": usage,
        }
        return LLMResponse(
            content=content, tokens_in=tokens_in, tokens_out=tokens_out, model=req.model, raw=raw
        )


class TaskType(str, Enum):
    """Task types for intelligent routing."""

    PLANNING = "planning"
    REVIEW = "review"
    CODING = "coding"
    ANALYSIS = "analysis"
    SIMPLE_TASK = "simple_task"
    ROUTINE = "routine"
    COMPLEX = "complex"


class RiskLevel(str, Enum):
    """Risk levels for task assessment."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ModelCapabilities:
    """Model capabilities and characteristics."""

    context_length: int
    cost_per_1k_input: float
    cost_per_1k_output: float
    supports_tools: bool = True
    supports_vision: bool = False
    quality_tier: str = "standard"  # "economy", "standard", "premium"
    max_rpm: int = 3500  # requests per minute
    recommended_for: List[TaskType] = field(default_factory=list)


class BudgetExceededError(Exception):
    """Raised when provider budget is exceeded."""

    pass


class LLMRequest(BaseModel):
    """Standard LLM request format."""

    def __init__(self, **data):
        super().__init__(**data)
        self.model = data.get("model", "")
        self.messages = data.get("messages", [])
        self.temperature = data.get("temperature", 0.7)
        self.max_tokens = data.get("max_tokens")
        self.metadata = data.get("metadata", {})


class LLMResponse(BaseModel):
    """Standard LLM response format."""

    def __init__(self, **data):
        super().__init__(**data)
        self.content = data.get("content", "")
        self.model = data.get("model", "")
        self.usage = data.get("usage", {})
        self.metadata = data.get("metadata", {})
        self.cost_usd = data.get("cost_usd")


class LLMClient(ABC):
    """Base LLM client with record/replay and budget enforcement."""

    def __init__(
        self,
        name: str,
        record_enabled: bool = True,
        replay_enabled: bool = True,
        record_dir: str = "./cassettes",
        budget_enabled: bool = True,
        max_cost_usd: float = 100.0,
    ):
        self.name = name
        self.record_enabled = record_enabled
        self.replay_enabled = replay_enabled
        self.record_dir = Path(record_dir)
        self.budget_enabled = budget_enabled
        self.max_cost_usd = max_cost_usd
        self._total_cost = 0.0
        self._call_count = 0

        # Create record directory
        if self.record_enabled:
            self.record_dir.mkdir(parents=True, exist_ok=True)

    async def chat_completion(self, request: LLMRequest) -> LLMResponse:
        """Make chat completion with record/replay and budget checks."""
        self._call_count += 1

        # Check budget
        if self.budget_enabled and self._total_cost >= self.max_cost_usd:
            raise BudgetExceededError(
                f"Budget exceeded: ${self._total_cost:.4f} >= ${self.max_cost_usd:.4f}"
            )

        # Generate request signature for caching
        request_hash = self._generate_request_hash(request)
        cassette_path = self.record_dir / f"{self.name}_{request_hash}.json"

        # Try to replay from cassette
        if self.replay_enabled and cassette_path.exists():
            return await self._replay_from_cassette(cassette_path)

        # Make actual API call
        response = await self._make_request(request)

        # Track cost
        if response.cost_usd:
            self._total_cost += response.cost_usd

        # Record to cassette
        if self.record_enabled:
            await self._record_to_cassette(cassette_path, request, response)

        return response

    @abstractmethod
    async def _make_request(self, request: LLMRequest) -> LLMResponse:
        """Make actual API request."""
        pass

    @abstractmethod
    def _calculate_cost(self, request: LLMRequest, response: LLMResponse) -> float:
        """Calculate cost for the request/response."""
        pass

    def _generate_request_hash(self, request: LLMRequest) -> str:
        """Generate deterministic hash for request."""
        # Create a normalized version for hashing
        normalized = {
            "model": request.model,
            "messages": request.messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        content = json.dumps(normalized, sort_keys=True)
        return hashlib.md5(content.encode()).hexdigest()

    async def _record_to_cassette(
        self, cassette_path: Path, request: LLMRequest, response: LLMResponse
    ) -> None:
        """Record request/response to cassette file."""
        record = {
            "request": request.model_dump(),
            "response": response.model_dump(),
            "timestamp": datetime.utcnow().isoformat(),
            "provider": self.name,
        }

        with open(cassette_path, "w") as f:
            f.write(json.dumps(record, indent=2))

    async def _replay_from_cassette(self, cassette_path: Path) -> LLMResponse:
        """Replay response from cassette file."""
        with open(cassette_path, "r") as f:
            content = f.read()
            record = json.loads(content)
            return LLMResponse(**record["response"])

    def get_budget_status(self) -> Dict[str, Any]:
        """Get current budget status."""
        return {
            "provider": self.name,
            "total_cost_usd": self._total_cost,
            "max_cost_usd": self.max_cost_usd,
            "remaining_budget_usd": max(0, self.max_cost_usd - self._total_cost),
            "budget_exceeded": self._total_cost >= self.max_cost_usd,
            "call_count": self._call_count,
            "average_cost_per_call": self._total_cost / max(1, self._call_count),
        }

    def reset_budget(self) -> None:
        """Reset budget tracking."""
        self._total_cost = 0.0
        self._call_count = 0

    async def health_check(self) -> Dict[str, Any]:
        """Perform health check."""
        return {
            "provider": self.name,
            "status": "healthy",
            "budget_status": self.get_budget_status(),
            "record_enabled": self.record_enabled,
            "replay_enabled": self.replay_enabled,
            "timestamp": datetime.utcnow().isoformat(),
        }


class ProviderRegistry:
    """Registry for managing multiple LLM providers with intelligent routing."""

    def __init__(self):
        self.providers: Dict[str, LLMClient] = {}
        self.default_provider = "openai"
        self._performance_metrics: Dict[str, Dict[str, float]] = {}

    def register_provider(self, name: str, provider: LLMClient) -> None:
        """Register a new provider."""
        self.providers[name] = provider
        self._performance_metrics[name] = {
            "avg_latency": 0.0,
            "success_rate": 1.0,
            "total_requests": 0,
            "total_cost": 0.0,
        }

    def get_provider(self, name: str) -> Optional[LLMClient]:
        """Get a provider by name."""
        return self.providers.get(name)

    def select_optimal_provider(
        self,
        task_type: TaskType = TaskType.ROUTINE,
        risk_level: RiskLevel = RiskLevel.LOW,
        budget_preference: str = "balanced",
    ) -> str:
        """Select the optimal provider based on requirements."""

        # For now, always return OpenAI as it's the only implemented provider
        # In a real implementation, this would compare multiple providers
        if "openai" in self.providers:
            return "openai"

        return (
            self.default_provider
            if self.default_provider in self.providers
            else next(iter(self.providers))
        )

    async def chat_completion(
        self,
        request: LLMRequest,
        task_type: TaskType = TaskType.ROUTINE,
        risk_level: RiskLevel = RiskLevel.LOW,
        budget_preference: str = "balanced",
        provider_name: Optional[str] = None,
    ) -> LLMResponse:
        """Route request to optimal provider."""

        if provider_name is None:
            provider_name = self.select_optimal_provider(task_type, risk_level, budget_preference)

        provider = self.providers.get(provider_name)
        if not provider:
            raise ValueError(f"Provider {provider_name} not found")

        # Use enhanced routing if provider supports it
        if hasattr(provider, "chat_completion_with_routing"):
            return await provider.chat_completion_with_routing(
                request, task_type, risk_level, budget_preference
            )
        else:
            return await provider.chat_completion(request)

    def get_provider_stats(self) -> Dict[str, Any]:
        """Get statistics for all providers."""
        return {
            provider_name: {**metrics, "budget_status": provider.get_budget_status()}
            for provider_name, (provider, metrics) in zip(
                self.providers.keys(),
                zip(self.providers.values(), self._performance_metrics.values()),
            )
        }


# Global provider registry instance
_global_registry: Optional[ProviderRegistry] = None


def get_provider_registry() -> ProviderRegistry:
    """Get the global provider registry instance."""
    global _global_registry
    if _global_registry is None:
        _global_registry = ProviderRegistry()
    return _global_registry


def setup_default_providers(openai_api_key: str) -> ProviderRegistry:
    """Setup default providers with API keys."""
    registry = get_provider_registry()

    # Register OpenAI provider
    openai_provider = OpenAIProvider(
        api_key=openai_api_key, budget_enabled=True, max_cost_usd=1000.0
    )
    registry.register_provider("openai", openai_provider)

    return registry


class TaskType(str, Enum):
    """Task types for intelligent routing."""

    PLANNING = "planning"
    REVIEW = "review"
    CODING = "coding"
    ANALYSIS = "analysis"
    SIMPLE_TASK = "simple_task"
    ROUTINE = "routine"
    COMPLEX = "complex"


class RiskLevel(str, Enum):
    """Risk levels for task assessment."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ModelCapabilities:
    """Model capabilities and characteristics."""

    context_length: int
    cost_per_1k_input: float
    cost_per_1k_output: float
    supports_tools: bool = True
    supports_vision: bool = False
    quality_tier: str = "standard"  # "economy", "standard", "premium"
    max_rpm: int = 3500  # requests per minute
    recommended_for: List[TaskType] = field(default_factory=list)


class BudgetExceededError(Exception):
    """Raised when provider budget is exceeded."""

    pass


class TaskType(str, Enum):
    """Task types for intelligent routing."""

    PLANNING = "planning"
    REVIEW = "review"
    CODING = "coding"
    ANALYSIS = "analysis"
    SIMPLE_TASK = "simple_task"
    ROUTINE = "routine"
    COMPLEX = "complex"


class RiskLevel(str, Enum):
    """Risk levels for task assessment."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ModelCapabilities:
    """Model capabilities and characteristics."""

    context_length: int
    cost_per_1k_input: float
    cost_per_1k_output: float
    supports_tools: bool = True
    supports_vision: bool = False
    quality_tier: str = "standard"  # "economy", "standard", "premium"
    max_rpm: int = 3500  # requests per minute
    recommended_for: List[TaskType] = field(default_factory=list)


class OpenAIProvider(LLMClient):
    """Enhanced OpenAI provider with intelligent routing and long-context support."""

    def __init__(self, api_key: str, **kwargs):
        super().__init__("openai", **kwargs)
        self.api_key = api_key
        self._models = {
            # Long-context models for complex tasks
            "gpt-4o": ModelCapabilities(
                context_length=128_000,
                cost_per_1k_input=0.005,
                cost_per_1k_output=0.015,
                supports_tools=True,
                supports_vision=True,
                quality_tier="premium",
                max_rpm=5000,
                recommended_for=[TaskType.PLANNING, TaskType.COMPLEX, TaskType.REVIEW],
            ),
            "gpt-4o-mini": ModelCapabilities(
                context_length=128_000,
                cost_per_1k_input=0.00015,
                cost_per_1k_output=0.0006,
                supports_tools=True,
                quality_tier="economy",
                max_rpm=10000,
                recommended_for=[TaskType.ROUTINE, TaskType.SIMPLE_TASK, TaskType.CODING],
            ),
            "gpt-4-turbo": ModelCapabilities(
                context_length=128_000,
                cost_per_1k_input=0.01,
                cost_per_1k_output=0.03,
                supports_tools=True,
                supports_vision=True,
                quality_tier="standard",
                max_rpm=3500,
                recommended_for=[TaskType.ANALYSIS, TaskType.CODING, TaskType.REVIEW],
            ),
            "gpt-4": ModelCapabilities(
                context_length=8_192,
                cost_per_1k_input=0.03,
                cost_per_1k_output=0.06,
                supports_tools=True,
                quality_tier="premium",
                max_rpm=3500,
                recommended_for=[TaskType.PLANNING, TaskType.COMPLEX],
            ),
            "gpt-3.5-turbo": ModelCapabilities(
                context_length=16_385,
                cost_per_1k_input=0.0015,
                cost_per_1k_output=0.002,
                supports_tools=True,
                quality_tier="economy",
                max_rpm=10000,
                recommended_for=[TaskType.ROUTINE, TaskType.SIMPLE_TASK],
            ),
        }

        # Routing rules
        self._routing_rules = {
            TaskType.PLANNING: ["gpt-4o", "gpt-4"],
            TaskType.REVIEW: ["gpt-4o", "gpt-4-turbo"],
            TaskType.COMPLEX: ["gpt-4o", "gpt-4"],
            TaskType.ANALYSIS: ["gpt-4-turbo", "gpt-4o"],
            TaskType.CODING: ["gpt-4o-mini", "gpt-4-turbo"],
            TaskType.ROUTINE: ["gpt-4o-mini", "gpt-3.5-turbo"],
            TaskType.SIMPLE_TASK: ["gpt-4o-mini", "gpt-3.5-turbo"],
        }

        # Risk-based routing
        self._risk_routing = {
            RiskLevel.CRITICAL: ["gpt-4o", "gpt-4"],
            RiskLevel.HIGH: ["gpt-4o", "gpt-4-turbo"],
            RiskLevel.MEDIUM: ["gpt-4-turbo", "gpt-4o-mini"],
            RiskLevel.LOW: ["gpt-4o-mini", "gpt-3.5-turbo"],
        }

    def select_model(
        self,
        task_type: TaskType = TaskType.ROUTINE,
        risk_level: RiskLevel = RiskLevel.LOW,
        context_size: int = 0,
        budget_preference: str = "balanced",  # "economy", "balanced", "premium"
    ) -> str:
        """Intelligently select model based on task requirements."""

        # Start with task type recommendations
        candidate_models = self._routing_rules.get(task_type, ["gpt-4o-mini"])

        # Apply risk-based filtering
        risk_models = self._risk_routing.get(risk_level, candidate_models)

        # Find intersection
        valid_models = list(set(candidate_models) & set(risk_models))
        if not valid_models:
            valid_models = candidate_models

        # Filter by context requirements
        if context_size > 0:
            valid_models = [
                model
                for model in valid_models
                if self._models[model].context_length >= context_size
            ]

        # Apply budget preference
        if budget_preference == "economy":
            valid_models.sort(key=lambda m: self._models[m].cost_per_1k_input)
        elif budget_preference == "premium":
            valid_models.sort(key=lambda m: self._models[m].cost_per_1k_input, reverse=True)
        else:  # balanced
            # Sort by value (quality/cost ratio)
            def value_score(model: str) -> float:
                caps = self._models[model]
                quality_multiplier = {"economy": 1.0, "standard": 1.5, "premium": 2.0}[
                    caps.quality_tier
                ]
                return quality_multiplier / caps.cost_per_1k_input

            valid_models.sort(key=value_score, reverse=True)

        return valid_models[0] if valid_models else "gpt-4o-mini"

    def get_model_capabilities(self, model: str) -> Optional[ModelCapabilities]:
        """Get capabilities for a specific model."""
        return self._models.get(model)

    def estimate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Estimate cost for a request."""
        if model not in self._models:
            return 0.0

        caps = self._models[model]
        input_cost = (input_tokens / 1000) * caps.cost_per_1k_input
        output_cost = (output_tokens / 1000) * caps.cost_per_1k_output
        return input_cost + output_cost

    async def chat_completion_with_routing(
        self,
        request: LLMRequest,
        task_type: TaskType = TaskType.ROUTINE,
        risk_level: RiskLevel = RiskLevel.LOW,
        budget_preference: str = "balanced",
    ) -> LLMResponse:
        """Enhanced chat completion with intelligent model routing."""

        # Auto-select model if not specified or if optimization is requested
        if not request.model or request.metadata.get("auto_route", False):
            # Estimate context size
            context_size = (
                sum(len(msg.get("content", "")) for msg in request.messages) * 1.3
            )  # rough token estimate

            optimal_model = self.select_model(
                task_type=task_type,
                risk_level=risk_level,
                context_size=int(context_size),
                budget_preference=budget_preference,
            )
            request.model = optimal_model

        # Add routing metadata
        request.metadata.update(
            {
                "task_type": task_type.value,
                "risk_level": risk_level.value,
                "budget_preference": budget_preference,
                "routing_timestamp": datetime.utcnow().isoformat(),
            }
        )

        return await self.chat_completion(request)

    async def _make_request(self, request: LLMRequest) -> LLMResponse:
        """Make OpenAI API request with enhanced error handling."""
        # This would use actual OpenAI client in production
        # For now, return a mock response with routing info
        model_caps = self._models.get(request.model, self._models["gpt-4o-mini"])

        # Simulate token usage based on model capabilities
        input_tokens = (
            sum(len(msg.get("content", "")) for msg in request.messages) // 4
        )  # rough estimate
        output_tokens = min(150, input_tokens // 3)  # typical response ratio

        cost = self.estimate_cost(request.model, input_tokens, output_tokens)

        return LLMResponse(
            content=f"Mock response from {request.model} (Quality: {model_caps.quality_tier}, Context: {model_caps.context_length:,})",
            model=request.model,
            usage={
                "prompt_tokens": input_tokens,
                "completion_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
            },
            cost_usd=cost,
            metadata={
                "model_capabilities": {
                    "context_length": model_caps.context_length,
                    "quality_tier": model_caps.quality_tier,
                    "supports_tools": model_caps.supports_tools,
                    "supports_vision": model_caps.supports_vision,
                },
                "routing_info": request.metadata,
            },
        )

    def _calculate_cost(self, request: LLMRequest, response: LLMResponse) -> float:
        """Calculate cost based on token usage."""
        return response.cost_usd or 0.0

    def _calculate_cost_from_usage(
        self, model: str, input_tokens: int, output_tokens: int
    ) -> float:
        """Calculate cost from token usage using new model capabilities."""
        return self.estimate_cost(model, input_tokens, output_tokens)
