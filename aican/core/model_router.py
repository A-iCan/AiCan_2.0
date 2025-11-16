"""
AiCan Model Router
Based on AWS Bedrock Intelligent Prompt Routing and Google Gemini routing patterns
Implements 2-tier routing (Critical/Standard) with automatic fallback
"""

import time
import logging
from typing import Dict, Optional, List, Tuple
from dataclasses import dataclass
from enum import Enum
from collections import defaultdict

from .measurement import get_collector

logger = logging.getLogger(__name__)


class ModelTier(Enum):
    """Model tier classification"""
    CRITICAL = "critical"  # High-stakes tasks requiring best reasoning
    STANDARD = "standard"  # Regular tasks with good performance


class TaskComplexity(Enum):
    """Task complexity classification"""
    HIGH = "high"          # H0M validation, TAA assessment, code review
    MEDIUM = "medium"      # Coordination, integration, summarization
    LOW = "low"            # Logging, monitoring, simple queries


@dataclass
class ModelConfig:
    """Configuration for a specific model"""
    model_id: str
    tier: ModelTier
    provider: str
    max_tokens: int
    context_window: int
    cost_per_1m_input: float
    cost_per_1m_output: float
    rate_limit_rpm: int
    rate_limit_tpm: int


@dataclass
class RoutingDecision:
    """Result of routing decision"""
    model_id: str
    tier: ModelTier
    reasoning: str
    fallback_chain: List[str]


class RateLimiter:
    """Simple rate limiter with sliding window"""

    def __init__(self):
        self.windows: Dict[str, List[float]] = defaultdict(list)

    def check_limit(self, model_id: str, rpm_limit: int) -> bool:
        """
        Check if request would exceed rate limit

        Args:
            model_id: Model identifier
            rpm_limit: Requests per minute limit

        Returns:
            True if request is allowed, False otherwise
        """
        now = time.time()
        window = self.windows[model_id]

        # Remove old entries (> 60 seconds)
        window[:] = [t for t in window if now - t < 60]

        if len(window) >= rpm_limit:
            return False

        window.append(now)
        return True


class ModelRouter:
    """
    Production model router with intelligent routing
    Based on AWS Bedrock AgentCore and Anthropic best practices
    """

    def __init__(self):
        self.collector = get_collector()
        self.rate_limiter = RateLimiter()

        # Define available models (verified via API)
        self.models = {
            # Critical tier - Best reasoning
            "claude-3-5-sonnet-20241022": ModelConfig(
                model_id="claude-3-5-sonnet-20241022",
                tier=ModelTier.CRITICAL,
                provider="anthropic",
                max_tokens=8192,
                context_window=200_000,
                cost_per_1m_input=3.0,
                cost_per_1m_output=15.0,
                rate_limit_rpm=50,
                rate_limit_tpm=40_000
            ),
            "gpt-4o": ModelConfig(
                model_id="gpt-4o",
                tier=ModelTier.CRITICAL,
                provider="openai",
                max_tokens=16_384,
                context_window=128_000,
                cost_per_1m_input=2.5,
                cost_per_1m_output=10.0,
                rate_limit_rpm=500,
                rate_limit_tpm=150_000
            ),

            # Standard tier - Cost-effective
            "claude-3-5-haiku-20241022": ModelConfig(
                model_id="claude-3-5-haiku-20241022",
                tier=ModelTier.STANDARD,
                provider="anthropic",
                max_tokens=8192,
                context_window=200_000,
                cost_per_1m_input=0.25,
                cost_per_1m_output=1.25,
                rate_limit_rpm=50,
                rate_limit_tpm=50_000
            ),
            "gemini-1.5-flash": ModelConfig(
                model_id="gemini-1.5-flash",
                tier=ModelTier.STANDARD,
                provider="google",
                max_tokens=8192,
                context_window=1_000_000,
                cost_per_1m_input=0.10,
                cost_per_1m_output=0.40,
                rate_limit_rpm=1000,
                rate_limit_tpm=1_000_000
            ),
            "gpt-4o-mini": ModelConfig(
                model_id="gpt-4o-mini",
                tier=ModelTier.STANDARD,
                provider="openai",
                max_tokens=16_384,
                context_window=128_000,
                cost_per_1m_input=0.15,
                cost_per_1m_output=0.60,
                rate_limit_rpm=500,
                rate_limit_tpm=200_000
            ),
        }

        # Task type to complexity mapping
        self.task_complexity_map = {
            # High complexity - Requires critical tier
            "h0m_validation": TaskComplexity.HIGH,
            "taa_assessment": TaskComplexity.HIGH,
            "code_review": TaskComplexity.HIGH,
            "security_audit": TaskComplexity.HIGH,
            "architecture_design": TaskComplexity.HIGH,

            # Medium complexity - Can use standard tier
            "coordination": TaskComplexity.MEDIUM,
            "integration": TaskComplexity.MEDIUM,
            "summarization": TaskComplexity.MEDIUM,
            "classification": TaskComplexity.MEDIUM,
            "data_extraction": TaskComplexity.MEDIUM,

            # Low complexity - Always use standard tier
            "logging": TaskComplexity.LOW,
            "monitoring": TaskComplexity.LOW,
            "simple_query": TaskComplexity.LOW,
            "formatting": TaskComplexity.LOW,
        }

    def classify_task(self, task_type: str, metadata: Optional[Dict] = None) -> TaskComplexity:
        """
        Classify task complexity

        Args:
            task_type: Task type identifier
            metadata: Optional metadata for classification

        Returns:
            TaskComplexity enum
        """
        # Direct mapping
        if task_type in self.task_complexity_map:
            return self.task_complexity_map[task_type]

        # Heuristic-based classification from metadata
        if metadata:
            # Check for safety/security keywords
            if any(keyword in str(metadata).lower() for keyword in
                   ["safety", "security", "compliance", "legal", "financial"]):
                return TaskComplexity.HIGH

            # Check for large context
            if metadata.get("estimated_tokens", 0) > 100_000:
                return TaskComplexity.HIGH

        # Default to medium
        return TaskComplexity.MEDIUM

    def route(
        self,
        task_type: str,
        estimated_tokens: int = 10_000,
        metadata: Optional[Dict] = None,
        preferred_provider: Optional[str] = None
    ) -> RoutingDecision:
        """
        Route request to appropriate model

        Args:
            task_type: Task type identifier
            estimated_tokens: Estimated token count
            metadata: Optional task metadata
            preferred_provider: Preferred provider (anthropic, openai, google)

        Returns:
            RoutingDecision with selected model and fallback chain
        """
        complexity = self.classify_task(task_type, metadata)

        # Determine required tier
        if complexity == TaskComplexity.HIGH:
            required_tier = ModelTier.CRITICAL
        else:
            required_tier = ModelTier.STANDARD

        # Get models in the required tier
        tier_models = [
            m for m in self.models.values()
            if m.tier == required_tier
        ]

        # Filter by preferred provider if specified
        if preferred_provider:
            tier_models = [m for m in tier_models if m.provider == preferred_provider]
            if not tier_models:
                logger.warning(f"No models found for provider {preferred_provider}, using all")
                tier_models = [m for m in self.models.values() if m.tier == required_tier]

        # Sort by cost (ascending) for cost optimization
        tier_models.sort(key=lambda m: m.cost_per_1m_input + m.cost_per_1m_output)

        # Check rate limits and select first available
        selected_model = None
        for model in tier_models:
            if self.rate_limiter.check_limit(model.model_id, model.rate_limit_rpm):
                selected_model = model
                break

        # Fallback to critical tier if standard tier is rate-limited
        if selected_model is None and required_tier == ModelTier.STANDARD:
            logger.warning("Standard tier rate limited, falling back to critical tier")
            critical_models = [m for m in self.models.values() if m.tier == ModelTier.CRITICAL]
            critical_models.sort(key=lambda m: m.cost_per_1m_input + m.cost_per_1m_output)

            for model in critical_models:
                if self.rate_limiter.check_limit(model.model_id, model.rate_limit_rpm):
                    selected_model = model
                    break

        if selected_model is None:
            # All models rate limited - use cheapest and wait
            selected_model = tier_models[0] if tier_models else list(self.models.values())[0]
            logger.warning(f"All models rate limited, using {selected_model.model_id}")

        # Build fallback chain
        fallback_chain = [
            m.model_id for m in tier_models
            if m.model_id != selected_model.model_id
        ]

        reasoning = (
            f"Task '{task_type}' classified as {complexity.value} complexity, "
            f"routed to {required_tier.value} tier model '{selected_model.model_id}' "
            f"(cost: ${selected_model.cost_per_1m_input:.2f}/${selected_model.cost_per_1m_output:.2f} per 1M tokens)"
        )

        return RoutingDecision(
            model_id=selected_model.model_id,
            tier=required_tier,
            reasoning=reasoning,
            fallback_chain=fallback_chain
        )

    def get_model_config(self, model_id: str) -> Optional[ModelConfig]:
        """Get configuration for a specific model"""
        return self.models.get(model_id)

    def estimate_cost(
        self,
        model_id: str,
        input_tokens: int,
        output_tokens: int
    ) -> float:
        """
        Estimate cost for a request

        Args:
            model_id: Model identifier
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens

        Returns:
            Estimated cost in USD
        """
        model = self.models.get(model_id)
        if not model:
            return 0.0

        cost = (
            (input_tokens / 1_000_000) * model.cost_per_1m_input +
            (output_tokens / 1_000_000) * model.cost_per_1m_output
        )
        return cost


# Global singleton instance
_router = None


def get_router() -> ModelRouter:
    """Get the global model router instance"""
    global _router
    if _router is None:
        _router = ModelRouter()
    return _router
