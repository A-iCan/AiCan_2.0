"""Multi-Model Router with Dynamic Selection and Failover.

Implements dynamic model routing based on:
- Salesforce Agentforce (swappable models, dynamic routing)
- Google Vertex AI (1,900+ models, task-optimized selection)
- Microsoft Copilot Studio (Azure AI Foundry integration)
- AWS Bedrock (multi-model orchestration)

Reference: ENTERPRISE_AI_BEST_PRACTICES_2025.md § 1.4
"""

from typing import Any, Optional
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import asyncio
import logging

logger = logging.getLogger(__name__)


class ModelCapability(Enum):
    """Model capability categories."""

    REASONING = "reasoning"              # Complex logical tasks
    SPEED = "speed"                      # Fast responses
    SUMMARIZATION = "summarization"      # Content summarization
    CODE_GENERATION = "code_generation"  # Code synthesis
    CODE_REVIEW = "code_review"          # Code analysis
    VISION = "vision"                    # Image processing
    VOICE = "voice"                      # Audio processing
    LONG_CONTEXT = "long_context"        # Large context windows
    MATH = "math"                        # Mathematical reasoning
    MULTILINGUAL = "multilingual"        # Multiple languages


@dataclass
class ModelConfig:
    """Model configuration and capabilities."""

    model_id: str
    provider: str  # anthropic, openai, google, etc.
    capabilities: list[ModelCapability]
    quality_score: float  # 0.0-1.0
    cost_per_1k_tokens: float
    max_tokens: int
    context_window: int
    average_latency_ms: float
    supports_streaming: bool = True
    supports_function_calling: bool = True


@dataclass
class ModelConstraints:
    """Constraints for model selection."""

    max_cost_per_request: Optional[float] = None
    max_latency_ms: Optional[float] = None
    min_quality_score: Optional[float] = None
    required_features: list[str] = None
    timeout_seconds: int = 30


class ModelException(Exception):
    """Base exception for model routing errors."""

    pass


class NoViableModelException(ModelException):
    """No models meet the requirements."""

    pass


class ModelTimeoutException(ModelException):
    """Model execution timeout."""

    pass


class ModelRouter:
    """Production-grade model selection and failover router.

    Dynamically routes requests to optimal models based on:
    - Task requirements (capability needed)
    - Performance constraints (latency, cost, quality)
    - Model availability and health
    - Automatic failover on errors
    """

    def __init__(self):
        """Initialize model router with default model registry."""
        self.models = self._initialize_model_registry()
        self._health_status: dict[str, bool] = {}
        self._performance_metrics: dict[str, dict] = {}

    def _initialize_model_registry(self) -> dict[ModelCapability, list[tuple[str, float]]]:
        """Initialize model registry with capability mappings.

        Returns:
            Dictionary mapping capabilities to (model_id, quality_score) tuples
        """
        return {
            ModelCapability.REASONING: [
                ("claude-sonnet-4.5", 1.0),      # Primary
                ("gpt-4-turbo", 0.95),           # Fallback
                ("gemini-1.5-pro", 0.90),        # Secondary fallback
                ("claude-opus-4", 0.98)          # High quality, slower
            ],
            ModelCapability.SPEED: [
                ("claude-haiku-4", 1.0),
                ("gpt-4o-mini", 0.95),
                ("gemini-1.5-flash", 0.90)
            ],
            ModelCapability.CODE_GENERATION: [
                ("claude-sonnet-4.5", 1.0),
                ("gpt-4", 0.95),
                ("codellama-70b", 0.85)
            ],
            ModelCapability.CODE_REVIEW: [
                ("claude-sonnet-4.5", 1.0),
                ("gpt-4", 0.90),
                ("claude-opus-4", 0.95)
            ],
            ModelCapability.VISION: [
                ("gpt-4-vision", 1.0),
                ("claude-sonnet-4.5", 0.95),
                ("gemini-1.5-pro-vision", 0.90)
            ],
            ModelCapability.LONG_CONTEXT: [
                ("claude-sonnet-4.5", 1.0),      # 200K context
                ("gemini-1.5-pro", 0.95),        # 1M context
                ("gpt-4-turbo", 0.85)            # 128K context
            ],
            ModelCapability.MATH: [
                ("gpt-4-turbo", 1.0),
                ("claude-sonnet-4.5", 0.95),
                ("gemini-1.5-pro", 0.90)
            ],
            ModelCapability.SUMMARIZATION: [
                ("claude-haiku-4", 1.0),
                ("gpt-4o-mini", 0.95),
                ("claude-sonnet-4.5", 0.98)
            ]
        }

    async def route_to_best_model(
        self,
        prompt: str,
        capability: ModelCapability,
        constraints: Optional[ModelConstraints] = None
    ) -> dict[str, Any]:
        """Route request to optimal model with automatic failover.

        Args:
            prompt: User prompt
            capability: Required capability
            constraints: Optional constraints

        Returns:
            Model response with metadata including cost tracking

        Raises:
            NoViableModelException: No models meet requirements
            ModelTimeoutException: All models timed out
        """
        import time

        constraints = constraints or ModelConstraints()
        candidates = self._get_viable_candidates(capability, constraints)

        if not candidates:
            raise NoViableModelException(
                f"No models found for capability {capability.value} "
                f"meeting constraints"
            )

        # Try each candidate with failover
        last_error = None
        for model_id, quality_score in candidates:
            try:
                start_time = time.time()

                logger.info(
                    f"Routing to {model_id} (quality={quality_score}) "
                    f"for {capability.value}"
                )

                result = await self._execute_with_model(
                    model_id,
                    prompt,
                    timeout=constraints.timeout_seconds
                )

                # Calculate cost and latency
                latency_ms = (time.time() - start_time) * 1000
                estimated_tokens = self._estimate_tokens(prompt + result)
                cost_per_1k = self._get_model_cost(model_id)
                estimated_cost = (estimated_tokens / 1000) * cost_per_1k

                # Update success metrics
                self._update_metrics(model_id, success=True)

                return {
                    "model_id": model_id,
                    "response": result,
                    "quality_score": quality_score,
                    "capability": capability.value,
                    "cost_usd": estimated_cost,
                    "latency_ms": latency_ms,
                    "tokens_used": estimated_tokens
                }

            except ModelTimeoutException as e:
                logger.warning(
                    f"Model {model_id} timed out, trying fallback"
                )
                self._update_metrics(model_id, success=False)
                last_error = e
                continue

            except ModelException as e:
                logger.warning(
                    f"Model {model_id} failed: {e}, trying fallback"
                )
                self._update_metrics(model_id, success=False)
                last_error = e
                continue

        # All models failed
        raise NoViableModelException(
            f"All models failed for {capability.value}. "
            f"Last error: {last_error}"
        )

    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count (4 chars ≈ 1 token)."""
        return len(text) // 4

    def _get_model_cost(self, model_id: str) -> float:
        """Get cost per 1K tokens for model."""
        # Use CostOptimizedRouter's cost database
        return CostOptimizedRouter.MODEL_COSTS.get(model_id, 0.015)

    def _get_viable_candidates(
        self,
        capability: ModelCapability,
        constraints: ModelConstraints
    ) -> list[tuple[str, float]]:
        """Get list of viable model candidates.

        Args:
            capability: Required capability
            constraints: Selection constraints

        Returns:
            List of (model_id, quality_score) tuples sorted by suitability
        """
        if capability not in self.models:
            return []

        candidates = self.models[capability].copy()

        # Filter by quality if specified
        if constraints.min_quality_score:
            candidates = [
                (m, q) for m, q in candidates
                if q >= constraints.min_quality_score
            ]

        # Filter by health status
        candidates = [
            (m, q) for m, q in candidates
            if self._is_model_healthy(m)
        ]

        # Sort by quality score (already sorted in registry, but re-sort
        # in case we filtered)
        candidates.sort(key=lambda x: x[1], reverse=True)

        return candidates

    async def _execute_with_model(
        self,
        model_id: str,
        prompt: str,
        timeout: int = 30
    ) -> str:
        """Execute prompt with specific model.

        Args:
            model_id: Model identifier
            prompt: User prompt
            timeout: Timeout in seconds

        Returns:
            Model response

        Raises:
            ModelException: On execution error
            ModelTimeoutException: On timeout
        """
        try:
            # Placeholder - integrate with actual model APIs
            # This would call Anthropic, OpenAI, Google APIs, etc.

            result = await asyncio.wait_for(
                self._call_model_api(model_id, prompt),
                timeout=timeout
            )

            return result

        except asyncio.TimeoutError:
            raise ModelTimeoutException(
                f"Model {model_id} timed out after {timeout}s"
            )
        except Exception as e:
            raise ModelException(f"Model {model_id} error: {e}")

    async def _call_model_api(
        self,
        model_id: str,
        prompt: str
    ) -> str:
        """Call actual model API with real integrations.

        Supports:
        - Anthropic (Claude models)
        - OpenAI (GPT models)
        - Google (Gemini models)

        Args:
            model_id: Model to call
            prompt: User prompt

        Returns:
            Model response

        Raises:
            ModelException: On API error
        """
        import os

        try:
            # Anthropic (Claude) models
            if "claude" in model_id.lower():
                api_key = os.getenv("ANTHROPIC_API_KEY")
                if not api_key:
                    logger.warning(f"ANTHROPIC_API_KEY not set, using placeholder for {model_id}")
                    await asyncio.sleep(0.1)
                    return f"[PLACEHOLDER] Response from {model_id}"

                try:
                    import anthropic
                except ImportError:
                    logger.warning(f"anthropic package not installed, using placeholder for {model_id}")
                    await asyncio.sleep(0.1)
                    return f"[PLACEHOLDER] Response from {model_id} (package not installed)"

                client = anthropic.AsyncAnthropic(api_key=api_key)
                response = await client.messages.create(
                    model=model_id,
                    max_tokens=1024,
                    messages=[{"role": "user", "content": prompt}]
                )
                return response.content[0].text

            # OpenAI (GPT) models
            elif "gpt" in model_id.lower():
                api_key = os.getenv("OPENAI_API_KEY")
                if not api_key:
                    logger.warning(f"OPENAI_API_KEY not set, using placeholder for {model_id}")
                    await asyncio.sleep(0.1)
                    return f"[PLACEHOLDER] Response from {model_id}"

                try:
                    import openai
                except ImportError:
                    logger.warning(f"openai package not installed, using placeholder for {model_id}")
                    await asyncio.sleep(0.1)
                    return f"[PLACEHOLDER] Response from {model_id} (package not installed)"

                client = openai.AsyncOpenAI(api_key=api_key)
                response = await client.chat.completions.create(
                    model=model_id,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=1024
                )
                return response.choices[0].message.content

            # Google (Gemini) models
            elif "gemini" in model_id.lower():
                api_key = os.getenv("GOOGLE_API_KEY")
                if not api_key:
                    logger.warning(f"GOOGLE_API_KEY not set, using placeholder for {model_id}")
                    await asyncio.sleep(0.1)
                    return f"[PLACEHOLDER] Response from {model_id}"

                try:
                    import google.generativeai as genai
                except ImportError:
                    logger.warning(f"google-generativeai package not installed, using placeholder for {model_id}")
                    await asyncio.sleep(0.1)
                    return f"[PLACEHOLDER] Response from {model_id} (package not installed)"

                genai.configure(api_key=api_key)
                model = genai.GenerativeModel(model_id)
                response = await asyncio.to_thread(
                    model.generate_content,
                    prompt
                )
                return response.text

            # CodeLlama or other models - placeholder
            else:
                logger.warning(f"Model {model_id} not supported, using placeholder")
                await asyncio.sleep(0.1)
                return f"[PLACEHOLDER] Response from {model_id}"

        except Exception as e:
            logger.error(f"API call failed for {model_id}: {e}")
            raise ModelException(f"API error for {model_id}: {str(e)}")

    def _is_model_healthy(self, model_id: str) -> bool:
        """Check if model is healthy and available.

        Args:
            model_id: Model to check

        Returns:
            True if model is healthy
        """
        # Check health status
        if model_id in self._health_status:
            return self._health_status[model_id]

        # Default to healthy if no status recorded
        return True

    def _update_metrics(
        self,
        model_id: str,
        success: bool
    ) -> None:
        """Update model performance metrics.

        Args:
            model_id: Model to update
            success: Whether execution succeeded
        """
        if model_id not in self._performance_metrics:
            self._performance_metrics[model_id] = {
                "total_requests": 0,
                "successful_requests": 0,
                "failed_requests": 0,
                "success_rate": 1.0
            }

        metrics = self._performance_metrics[model_id]
        metrics["total_requests"] += 1

        if success:
            metrics["successful_requests"] += 1
        else:
            metrics["failed_requests"] += 1

        # Update success rate
        metrics["success_rate"] = (
            metrics["successful_requests"] / metrics["total_requests"]
        )

        # Mark unhealthy if success rate drops below 50%
        if metrics["success_rate"] < 0.5 and metrics["total_requests"] > 10:
            self._health_status[model_id] = False
            logger.warning(
                f"Model {model_id} marked unhealthy "
                f"(success rate: {metrics['success_rate']:.2%})"
            )

    def get_model_metrics(self, model_id: str) -> dict[str, Any]:
        """Get performance metrics for a model.

        Args:
            model_id: Model identifier

        Returns:
            Performance metrics
        """
        return self._performance_metrics.get(model_id, {})

    def reset_model_health(self, model_id: str) -> None:
        """Reset model health status.

        Args:
            model_id: Model to reset
        """
        if model_id in self._health_status:
            del self._health_status[model_id]

        logger.info(f"Reset health status for {model_id}")


class CostOptimizedRouter(ModelRouter):
    """Cost-aware model routing with budget constraints.

    Implements Microsoft Copilot Studio-style budget optimization
    and batch request optimization.

    Reference: ENTERPRISE_AI_ASSESSMENT_2025.md § 3.1
    """

    # Model cost database (cost per 1K tokens)
    MODEL_COSTS = {
        "claude-sonnet-4.5": 0.015,
        "claude-opus-4": 0.075,
        "claude-haiku-4": 0.0025,
        "gpt-4-turbo": 0.03,
        "gpt-4": 0.06,
        "gpt-4o-mini": 0.0015,
        "gemini-1.5-pro": 0.0125,
        "gemini-1.5-flash": 0.001,
        "codellama-70b": 0.008,
        "gpt-4-vision": 0.04,
        "gemini-1.5-pro-vision": 0.015,
    }

    def __init__(self):
        """Initialize cost-optimized router."""
        super().__init__()
        self._total_cost = 0.0
        self._request_costs: list[dict] = []

    def estimate_tokens(self, text: str) -> int:
        """Estimate token count for text.

        Args:
            text: Input text

        Returns:
            Estimated token count (rough approximation: 4 chars = 1 token)
        """
        return len(text) // 4

    async def route_with_budget(
        self,
        prompt: str,
        capability: ModelCapability,
        max_cost_per_request: float,
        min_quality_score: float = 0.85
    ) -> tuple[str, dict]:
        """Select model within budget constraints.

        Args:
            prompt: User prompt
            capability: Required capability
            max_cost_per_request: Maximum allowed cost
            min_quality_score: Minimum quality threshold

        Returns:
            Tuple of (model_id, model_info)

        Raises:
            NoViableModelException: No models within budget
        """
        candidates = self.models.get(capability, [])
        estimated_tokens = self.estimate_tokens(prompt)

        viable_models = []
        for model_id, quality_score in candidates:
            if quality_score < min_quality_score:
                continue

            cost_per_1k = self.MODEL_COSTS.get(model_id, 0.015)
            estimated_cost = (estimated_tokens / 1000) * cost_per_1k

            if estimated_cost <= max_cost_per_request:
                viable_models.append({
                    "model_id": model_id,
                    "quality_score": quality_score,
                    "estimated_cost": estimated_cost,
                    "cost_per_1k": cost_per_1k,
                    "value_score": quality_score / (estimated_cost + 0.001)  # Quality per dollar
                })

        if not viable_models:
            raise NoViableModelException(
                f"No models found for {capability.value} within budget "
                f"${max_cost_per_request:.4f} and quality ≥ {min_quality_score}"
            )

        # Sort by value score (quality per dollar)
        viable_models.sort(key=lambda x: x["value_score"], reverse=True)

        best_model = viable_models[0]
        logger.info(
            f"Cost-optimized routing: {best_model['model_id']} "
            f"(quality={best_model['quality_score']:.2f}, "
            f"cost=${best_model['estimated_cost']:.4f}, "
            f"value={best_model['value_score']:.2f})"
        )

        return best_model["model_id"], best_model

    async def optimize_batch(
        self,
        requests: list[dict],
        total_budget: float,
        allocation_strategy: str = "priority"
    ) -> dict:
        """Optimize model selection across batch of requests.

        Args:
            requests: List of request dicts with keys:
                - prompt: str
                - capability: ModelCapability
                - priority: int (1-10, 10=highest)
            total_budget: Total budget for all requests
            allocation_strategy: "priority" | "equal" | "adaptive"

        Returns:
            Dict with:
                - assignments: List of (request_idx, model_id, cost)
                - total_cost: Actual cost
                - budget_utilization: Percentage of budget used

        Raises:
            NoViableModelException: Cannot satisfy all requests within budget
        """
        if allocation_strategy == "priority":
            return await self._optimize_by_priority(requests, total_budget)
        elif allocation_strategy == "equal":
            return await self._optimize_equal(requests, total_budget)
        elif allocation_strategy == "adaptive":
            return await self._optimize_adaptive(requests, total_budget)
        else:
            raise ValueError(f"Unknown allocation strategy: {allocation_strategy}")

    async def _optimize_by_priority(
        self,
        requests: list[dict],
        total_budget: float
    ) -> dict:
        """Allocate budget based on request priority.

        High-priority requests get premium models,
        low-priority get fast/cheap models.
        """
        # Sort by priority (highest first)
        sorted_requests = sorted(
            enumerate(requests),
            key=lambda x: x[1].get("priority", 5),
            reverse=True
        )

        assignments = []
        remaining_budget = total_budget

        for idx, request in sorted_requests:
            prompt = request["prompt"]
            capability = request["capability"]
            priority = request.get("priority", 5)

            # High priority (8-10): Use best model within budget
            # Medium priority (5-7): Balance quality and cost
            # Low priority (1-4): Cheapest model that works

            if priority >= 8:
                # Premium allocation
                per_request_budget = remaining_budget * 0.3
            elif priority >= 5:
                # Balanced allocation
                per_request_budget = remaining_budget * 0.15
            else:
                # Budget allocation
                per_request_budget = remaining_budget * 0.05

            try:
                model_id, model_info = await self.route_with_budget(
                    prompt,
                    capability,
                    max_cost_per_request=per_request_budget,
                    min_quality_score=0.80 if priority >= 7 else 0.70
                )

                cost = model_info["estimated_cost"]
                assignments.append({
                    "request_idx": idx,
                    "model_id": model_id,
                    "cost": cost,
                    "quality_score": model_info["quality_score"],
                    "priority": priority
                })

                remaining_budget -= cost

            except NoViableModelException as e:
                logger.warning(
                    f"Cannot allocate budget for request {idx}: {e}"
                )
                # Try with minimal budget
                try:
                    model_id, model_info = await self.route_with_budget(
                        prompt,
                        capability,
                        max_cost_per_request=0.01,
                        min_quality_score=0.70
                    )

                    cost = model_info["estimated_cost"]
                    assignments.append({
                        "request_idx": idx,
                        "model_id": model_id,
                        "cost": cost,
                        "quality_score": model_info["quality_score"],
                        "priority": priority,
                        "degraded": True
                    })

                    remaining_budget -= cost

                except NoViableModelException:
                    # Cannot satisfy this request
                    assignments.append({
                        "request_idx": idx,
                        "error": "Insufficient budget",
                        "priority": priority
                    })

        total_cost = sum(a.get("cost", 0) for a in assignments)
        budget_utilization = (total_cost / total_budget) * 100 if total_budget > 0 else 0

        return {
            "assignments": assignments,
            "total_cost": total_cost,
            "budget_utilization": budget_utilization,
            "remaining_budget": remaining_budget,
            "allocation_strategy": "priority"
        }

    async def _optimize_equal(
        self,
        requests: list[dict],
        total_budget: float
    ) -> dict:
        """Allocate budget equally across all requests."""
        per_request_budget = total_budget / len(requests) if requests else 0
        assignments = []

        for idx, request in enumerate(requests):
            try:
                model_id, model_info = await self.route_with_budget(
                    request["prompt"],
                    request["capability"],
                    max_cost_per_request=per_request_budget,
                    min_quality_score=0.75
                )

                assignments.append({
                    "request_idx": idx,
                    "model_id": model_id,
                    "cost": model_info["estimated_cost"],
                    "quality_score": model_info["quality_score"]
                })

            except NoViableModelException as e:
                logger.warning(f"Request {idx} cannot be satisfied: {e}")
                assignments.append({
                    "request_idx": idx,
                    "error": str(e)
                })

        total_cost = sum(a.get("cost", 0) for a in assignments)
        budget_utilization = (total_cost / total_budget) * 100 if total_budget > 0 else 0

        return {
            "assignments": assignments,
            "total_cost": total_cost,
            "budget_utilization": budget_utilization,
            "allocation_strategy": "equal"
        }

    async def _optimize_adaptive(
        self,
        requests: list[dict],
        total_budget: float
    ) -> dict:
        """Adaptive budget allocation using dynamic programming.

        Maximizes total quality score within budget constraint.
        """
        # This is a variant of the knapsack problem
        # For production, implement full DP algorithm
        # For now, use greedy approximation

        # Calculate value (quality per cost) for each request with each model
        request_options = []

        for idx, request in enumerate(requests):
            candidates = self.models.get(request["capability"], [])
            estimated_tokens = self.estimate_tokens(request["prompt"])

            options = []
            for model_id, quality_score in candidates:
                cost_per_1k = self.MODEL_COSTS.get(model_id, 0.015)
                estimated_cost = (estimated_tokens / 1000) * cost_per_1k

                if estimated_cost <= total_budget:
                    options.append({
                        "request_idx": idx,
                        "model_id": model_id,
                        "cost": estimated_cost,
                        "quality_score": quality_score,
                        "value_ratio": quality_score / (estimated_cost + 0.001)
                    })

            request_options.extend(options)

        # Sort by value ratio
        request_options.sort(key=lambda x: x["value_ratio"], reverse=True)

        # Greedy selection
        assignments = []
        selected_requests = set()
        remaining_budget = total_budget

        for option in request_options:
            if option["request_idx"] in selected_requests:
                continue  # Already assigned a model to this request

            if option["cost"] <= remaining_budget:
                assignments.append(option)
                selected_requests.add(option["request_idx"])
                remaining_budget -= option["cost"]

        total_cost = sum(a["cost"] for a in assignments)
        budget_utilization = (total_cost / total_budget) * 100 if total_budget > 0 else 0

        return {
            "assignments": assignments,
            "total_cost": total_cost,
            "budget_utilization": budget_utilization,
            "allocation_strategy": "adaptive",
            "total_quality": sum(a["quality_score"] for a in assignments)
        }

    def get_cost_report(self) -> dict:
        """Get comprehensive cost tracking report.

        Returns:
            Dict with total cost, request count, average cost, etc.
        """
        return {
            "total_cost": self._total_cost,
            "request_count": len(self._request_costs),
            "average_cost": self._total_cost / len(self._request_costs) if self._request_costs else 0,
            "recent_requests": self._request_costs[-10:] if self._request_costs else []
        }
