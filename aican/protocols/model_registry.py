"""
Model Registry

Central registry for managing all available AI models across providers.
Provides intelligent routing, fallback, and load balancing capabilities.

Features:
- Unified model catalog (MCP + native providers)
- Intelligent routing based on cost, latency, capabilities
- Automatic fallback chains
- Performance tracking and optimization
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional

from aican.protocols.mcp_client import ModelMetadata, ModelProvider, ModelCapability

logger = logging.getLogger(__name__)


class RoutingStrategy(Enum):
    """Model routing strategies"""
    COST_OPTIMIZED = "cost_optimized"  # Cheapest model first
    LATENCY_OPTIMIZED = "latency_optimized"  # Fastest model first
    CAPABILITY_MATCH = "capability_match"  # Best capability match
    ROUND_ROBIN = "round_robin"  # Distribute load evenly
    PROVIDER_PREFERENCE = "provider_preference"  # Prefer specific provider


@dataclass
class RoutingDecision:
    """Model routing decision"""
    selected_model_id: str
    reasoning: str
    alternatives: List[str]
    confidence: float
    timestamp: datetime


class ModelRegistry:
    """
    Central Model Registry

    Manages all available models and provides intelligent routing.

    Example:
        ```python
        registry = ModelRegistry()

        # Register models from MCP
        mcp_models = await mcp.discover_models()
        for model in mcp_models:
            registry.register_model(model)

        # Get best model for task
        decision = registry.route_model(
            capabilities=[ModelCapability.CHAT],
            strategy=RoutingStrategy.COST_OPTIMIZED
        )

        print(f"Using {decision.selected_model_id}: {decision.reasoning}")
        ```
    """

    def __init__(self):
        """Initialize model registry"""
        self._models: Dict[str, ModelMetadata] = {}
        self._performance_stats: Dict[str, Dict[str, float]] = {}

        logger.info("Model registry initialized")

    def register_model(self, model: ModelMetadata) -> None:
        """
        Register a model in the registry.

        Args:
            model: Model metadata to register
        """
        self._models[model.model_id] = model
        logger.info(f"Registered model: {model.model_id} ({model.provider.value})")

    def get_model(self, model_id: str) -> Optional[ModelMetadata]:
        """
        Get model metadata by ID.

        Args:
            model_id: Model identifier

        Returns:
            Model metadata or None if not found
        """
        return self._models.get(model_id)

    def list_models(
        self,
        providers: Optional[List[ModelProvider]] = None,
        capabilities: Optional[List[ModelCapability]] = None,
    ) -> List[ModelMetadata]:
        """
        List models with optional filtering.

        Args:
            providers: Filter by providers
            capabilities: Filter by capabilities

        Returns:
            List of matching models
        """
        models = list(self._models.values())

        if providers:
            models = [m for m in models if m.provider in providers]

        if capabilities:
            models = [m for m in models if any(cap in m.capabilities for cap in capabilities)]

        return models

    def route_model(
        self,
        capabilities: List[ModelCapability],
        strategy: RoutingStrategy = RoutingStrategy.COST_OPTIMIZED,
        max_cost_per_million: Optional[float] = None,
        max_latency_ms: Optional[float] = None,
    ) -> RoutingDecision:
        """
        Route to best model based on requirements and strategy.

        Args:
            capabilities: Required model capabilities
            strategy: Routing strategy to use
            max_cost_per_million: Maximum cost constraint
            max_latency_ms: Maximum latency constraint

        Returns:
            Routing decision with selected model

        Raises:
            ValueError: If no model matches requirements

        Example:
            ```python
            # Get cheapest model for chat
            decision = registry.route_model(
                capabilities=[ModelCapability.CHAT],
                strategy=RoutingStrategy.COST_OPTIMIZED,
                max_latency_ms=2000
            )
            ```
        """
        logger.info(f"Routing model with strategy: {strategy.value}")

        # Filter models by capabilities
        candidates = self.list_models(capabilities=capabilities)

        if not candidates:
            raise ValueError(f"No models found with capabilities: {capabilities}")

        # Apply constraints
        if max_cost_per_million:
            candidates = [m for m in candidates if m.cost_per_million_tokens <= max_cost_per_million]

        if max_latency_ms:
            candidates = [m for m in candidates if m.latency_p95_ms <= max_latency_ms]

        if not candidates:
            raise ValueError("No models match constraints")

        # Apply routing strategy
        if strategy == RoutingStrategy.COST_OPTIMIZED:
            candidates.sort(key=lambda m: m.cost_per_million_tokens)
            selected = candidates[0]
            reasoning = f"Lowest cost: ${selected.cost_per_million_tokens}/M tokens"

        elif strategy == RoutingStrategy.LATENCY_OPTIMIZED:
            candidates.sort(key=lambda m: m.latency_p95_ms)
            selected = candidates[0]
            reasoning = f"Lowest latency: {selected.latency_p95_ms:.0f}ms P95"

        elif strategy == RoutingStrategy.CAPABILITY_MATCH:
            # Score by number of matching capabilities
            candidates.sort(key=lambda m: len(m.capabilities), reverse=True)
            selected = candidates[0]
            reasoning = f"Most capabilities: {len(selected.capabilities)}"

        else:
            # Default to first candidate
            selected = candidates[0]
            reasoning = f"Default selection: {selected.name}"

        # Build alternative list
        alternatives = [m.model_id for m in candidates[1:4]]  # Top 3 alternatives

        logger.info(f"Routed to {selected.model_id}: {reasoning}")

        return RoutingDecision(
            selected_model_id=selected.model_id,
            reasoning=reasoning,
            alternatives=alternatives,
            confidence=0.9,  # TODO: Implement confidence scoring
            timestamp=datetime.now()
        )

    def update_performance_stats(
        self,
        model_id: str,
        latency_ms: float,
        success: bool,
    ) -> None:
        """
        Update performance statistics for a model.

        Args:
            model_id: Model identifier
            latency_ms: Actual latency observed
            success: Whether request succeeded
        """
        if model_id not in self._performance_stats:
            self._performance_stats[model_id] = {
                "total_requests": 0,
                "successful_requests": 0,
                "avg_latency_ms": 0,
            }

        stats = self._performance_stats[model_id]
        stats["total_requests"] += 1

        if success:
            stats["successful_requests"] += 1

        # Update rolling average latency
        current_avg = stats["avg_latency_ms"]
        total_requests = stats["total_requests"]
        stats["avg_latency_ms"] = (current_avg * (total_requests - 1) + latency_ms) / total_requests

    def get_performance_stats(self, model_id: str) -> Optional[Dict[str, float]]:
        """
        Get performance statistics for a model.

        Args:
            model_id: Model identifier

        Returns:
            Performance stats or None if no data
        """
        return self._performance_stats.get(model_id)


def create_model_registry() -> ModelRegistry:
    """
    Factory function to create model registry.

    Returns:
        New model registry instance
    """
    return ModelRegistry()
