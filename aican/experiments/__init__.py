"""
AiCan Monetization Experiments Module

Provides configuration and tracking for monetization experiments
using the AiDSM (AI Development Scientific Method) framework.
"""

from .monetization_config import (
    MonetizationTier,
    OperationComplexity,
    PricingStrategy,
    TierLimits,
    MonetizationExperiment,
    TIER_CONFIGS,
    ACTIVE_EXPERIMENTS,
    get_tier_limits,
    calculate_overage_cost,
    get_total_monthly_cost,
    suggest_tier_upgrade,
    get_active_experiments,
    get_experiment_by_id,
)

__all__ = [
    "MonetizationTier",
    "OperationComplexity",
    "PricingStrategy",
    "TierLimits",
    "MonetizationExperiment",
    "TIER_CONFIGS",
    "ACTIVE_EXPERIMENTS",
    "get_tier_limits",
    "calculate_overage_cost",
    "get_total_monthly_cost",
    "suggest_tier_upgrade",
    "get_active_experiments",
    "get_experiment_by_id",
]
