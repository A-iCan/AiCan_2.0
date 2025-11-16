"""
Monetization Experiment Configuration Framework

Implements the AiCan monetization strategy with:
1. Tiered Pricing Model (Free/Pro/Team/Enterprise)
2. Usage-Based Metering for AI operations
3. Experiment Framework for A/B testing pricing strategies

Based on CG's monetization plan and best practices from:
- Microsoft 365 Copilot: Message-based pricing
- Salesforce Einstein: Tiered subscription model
- AWS Bedrock: Cost allocation tags
- Google Vertex AI: Request-based billing
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from decimal import Decimal
from enum import Enum

from aican.orchestrator.bus_monetization_v3 import (
    MonetizationTier,
    OperationComplexity,
)


class PricingStrategy(str, Enum):
    """Pricing strategy types for experiments."""
    USAGE_BASED = "USAGE_BASED"               # Pay per AI operation
    SUBSCRIPTION = "SUBSCRIPTION"             # Fixed monthly fee
    HYBRID = "HYBRID"                         # Base subscription + usage overage
    FREEMIUM = "FREEMIUM"                     # Free tier + paid upgrades


@dataclass
class TierLimits:
    """Usage limits for a monetization tier."""
    tier: MonetizationTier
    monthly_ai_tokens: int                    # Total AI tokens per month
    monthly_api_calls: int                    # Total API calls per month
    max_concurrent_sessions: int              # Concurrent active sessions
    max_team_members: int                     # Team size limit
    max_projects: int                         # Number of projects
    features: List[str]                       # Enabled features
    support_level: str                        # Support tier
    sla_uptime_pct: float                     # SLA uptime guarantee

    # Pricing
    base_monthly_usd: Decimal                 # Base monthly subscription
    overage_rate_per_1k_tokens: Optional[Decimal] = None  # Overage rate


# Tier configurations based on industry best practices
TIER_CONFIGS = {
    MonetizationTier.FREE: TierLimits(
        tier=MonetizationTier.FREE,
        monthly_ai_tokens=100_000,            # ~30 basic operations
        monthly_api_calls=1_000,
        max_concurrent_sessions=1,
        max_team_members=1,
        max_projects=3,
        features=["basic_ai", "code_review", "documentation"],
        support_level="community",
        sla_uptime_pct=95.0,
        base_monthly_usd=Decimal("0.00"),
        overage_rate_per_1k_tokens=None,      # No overages, hard limit
    ),

    MonetizationTier.PRO: TierLimits(
        tier=MonetizationTier.PRO,
        monthly_ai_tokens=1_000_000,          # ~300 operations
        monthly_api_calls=10_000,
        max_concurrent_sessions=3,
        max_team_members=1,
        max_projects=10,
        features=[
            "basic_ai", "code_review", "documentation",
            "advanced_ai", "deployment_automation", "testing_automation"
        ],
        support_level="email",
        sla_uptime_pct=99.0,
        base_monthly_usd=Decimal("30.00"),    # Microsoft Copilot pricing
        overage_rate_per_1k_tokens=Decimal("0.01"),  # $10 per 1M tokens
    ),

    MonetizationTier.TEAM: TierLimits(
        tier=MonetizationTier.TEAM,
        monthly_ai_tokens=5_000_000,          # ~1,500 operations
        monthly_api_calls=50_000,
        max_concurrent_sessions=10,
        max_team_members=10,
        max_projects=50,
        features=[
            "basic_ai", "code_review", "documentation",
            "advanced_ai", "deployment_automation", "testing_automation",
            "team_collaboration", "shared_knowledge_base", "analytics_dashboard"
        ],
        support_level="chat",
        sla_uptime_pct=99.5,
        base_monthly_usd=Decimal("100.00"),   # Team collaboration premium
        overage_rate_per_1k_tokens=Decimal("0.008"),  # $8 per 1M tokens
    ),

    MonetizationTier.ENTERPRISE: TierLimits(
        tier=MonetizationTier.ENTERPRISE,
        monthly_ai_tokens=50_000_000,         # ~15,000 operations
        monthly_api_calls=500_000,
        max_concurrent_sessions=100,
        max_team_members=1000,
        max_projects=1000,
        features=[
            "basic_ai", "code_review", "documentation",
            "advanced_ai", "deployment_automation", "testing_automation",
            "team_collaboration", "shared_knowledge_base", "analytics_dashboard",
            "custom_ai_models", "dedicated_infrastructure", "sso_integration",
            "audit_logs", "compliance_reporting", "api_access"
        ],
        support_level="dedicated",
        sla_uptime_pct=99.9,
        base_monthly_usd=Decimal("500.00"),   # Enterprise pricing
        overage_rate_per_1k_tokens=Decimal("0.005"),  # $5 per 1M tokens
    ),
}


@dataclass
class MonetizationExperiment:
    """Configuration for a monetization A/B test experiment."""
    exp_id: str                               # Unique experiment ID
    name: str                                 # Human-readable name
    hypothesis: str                           # Hypothesis being tested
    strategy: PricingStrategy                 # Pricing strategy
    target_tier: MonetizationTier             # Target tier for experiment

    # A/B test configuration
    control_variant: str = "control"          # Control variant name
    treatment_variant: str = "treatment"      # Treatment variant name
    traffic_split_pct: float = 50.0           # % of users in treatment

    # Success metrics
    target_conversion_rate: float = 0.15      # Target conversion increase
    target_nnp_score: float = 0.70            # Target NNP (KEEP threshold)
    min_sample_size: int = 30                 # Minimum samples (AiDSM)

    # Experiment configuration
    enabled: bool = False                     # Is experiment active?
    start_date: Optional[str] = None          # Experiment start date
    end_date: Optional[str] = None            # Experiment end date


# Active monetization experiments (CG's proposed experiments)
ACTIVE_EXPERIMENTS = [
    MonetizationExperiment(
        exp_id="cg-monetization-plan-nudge-v1",
        name="Tiered Pricing Conversion Nudge",
        hypothesis="Showing tier comparison at 80% usage increases Pro tier conversion by 15%",
        strategy=PricingStrategy.FREEMIUM,
        target_tier=MonetizationTier.PRO,
        control_variant="no_nudge",
        treatment_variant="tier_comparison_nudge",
        traffic_split_pct=50.0,
        target_conversion_rate=0.15,
        target_nnp_score=0.70,
        min_sample_size=30,
        enabled=True,
        start_date="2025-11-16",
        end_date="2025-12-16",
    ),

    MonetizationExperiment(
        exp_id="cg-premium-event-pricing-buckets-v1",
        name="Premium Operation Pricing Buckets",
        hypothesis="Complexity-based pricing (SIMPLE/MEDIUM/COMPLEX/PREMIUM) improves revenue per user by 20%",
        strategy=PricingStrategy.USAGE_BASED,
        target_tier=MonetizationTier.PRO,
        control_variant="flat_pricing",
        treatment_variant="complexity_buckets",
        traffic_split_pct=50.0,
        target_conversion_rate=0.20,
        target_nnp_score=0.70,
        min_sample_size=30,
        enabled=True,
        start_date="2025-11-16",
        end_date="2025-12-16",
    ),

    MonetizationExperiment(
        exp_id="cg-team-tier-collaboration-features-v1",
        name="Team Tier Collaboration Features",
        hypothesis="Adding shared knowledge base and analytics increases Team tier adoption by 25%",
        strategy=PricingStrategy.SUBSCRIPTION,
        target_tier=MonetizationTier.TEAM,
        control_variant="basic_team_features",
        treatment_variant="advanced_collaboration",
        traffic_split_pct=50.0,
        target_conversion_rate=0.25,
        target_nnp_score=0.70,
        min_sample_size=30,
        enabled=False,  # Not active yet
        start_date="2025-12-01",
        end_date="2026-01-01",
    ),
]


def get_tier_limits(tier: MonetizationTier) -> TierLimits:
    """Get usage limits for a tier."""
    return TIER_CONFIGS[tier]


def calculate_overage_cost(
    tier: MonetizationTier,
    usage_tokens: int,
) -> Decimal:
    """
    Calculate overage cost for usage beyond tier limits.

    Args:
        tier: Current monetization tier
        usage_tokens: Total tokens used this month

    Returns:
        Overage cost in USD
    """
    tier_config = get_tier_limits(tier)

    # Check if usage exceeds limit
    if usage_tokens <= tier_config.monthly_ai_tokens:
        return Decimal("0.00")

    # Calculate overage
    overage_tokens = usage_tokens - tier_config.monthly_ai_tokens

    # Free tier has no overages (hard limit)
    if tier_config.overage_rate_per_1k_tokens is None:
        return Decimal("0.00")

    # Calculate overage cost
    overage_cost = (Decimal(overage_tokens) / Decimal(1000)) * tier_config.overage_rate_per_1k_tokens

    return overage_cost


def get_total_monthly_cost(
    tier: MonetizationTier,
    usage_tokens: int,
) -> Decimal:
    """
    Calculate total monthly cost including base + overages.

    Args:
        tier: Current monetization tier
        usage_tokens: Total tokens used this month

    Returns:
        Total cost in USD
    """
    tier_config = get_tier_limits(tier)
    base_cost = tier_config.base_monthly_usd
    overage_cost = calculate_overage_cost(tier, usage_tokens)

    return base_cost + overage_cost


def suggest_tier_upgrade(
    current_tier: MonetizationTier,
    usage_tokens: int,
) -> Optional[MonetizationTier]:
    """
    Suggest tier upgrade based on usage patterns.

    Args:
        current_tier: Current tier
        usage_tokens: Monthly token usage

    Returns:
        Suggested tier or None if no upgrade needed
    """
    current_config = get_tier_limits(current_tier)

    # If usage is below 70% of limit, no upgrade needed
    utilization = usage_tokens / current_config.monthly_ai_tokens
    if utilization < 0.70:
        return None

    # Suggest next tier
    tier_order = [
        MonetizationTier.FREE,
        MonetizationTier.PRO,
        MonetizationTier.TEAM,
        MonetizationTier.ENTERPRISE,
    ]

    current_index = tier_order.index(current_tier)
    if current_index < len(tier_order) - 1:
        return tier_order[current_index + 1]

    return None  # Already at highest tier


def get_active_experiments() -> List[MonetizationExperiment]:
    """Get all active monetization experiments."""
    return [exp for exp in ACTIVE_EXPERIMENTS if exp.enabled]


def get_experiment_by_id(exp_id: str) -> Optional[MonetizationExperiment]:
    """Get experiment by ID."""
    for exp in ACTIVE_EXPERIMENTS:
        if exp.exp_id == exp_id:
            return exp
    return None


# Example usage
if __name__ == "__main__":
    print("=== AiCan Monetization Configuration ===\n")

    # Display tier configurations
    for tier in MonetizationTier:
        config = get_tier_limits(tier)
        print(f"{tier.value} Tier:")
        print(f"  Base: ${config.base_monthly_usd}/month")
        print(f"  AI Tokens: {config.monthly_ai_tokens:,}")
        print(f"  API Calls: {config.monthly_api_calls:,}")
        print(f"  Team Size: {config.max_team_members}")
        print(f"  Features: {len(config.features)}")
        print(f"  Support: {config.support_level}")
        print(f"  SLA: {config.sla_uptime_pct}%")
        print()

    # Example: Calculate costs
    print("=== Cost Examples ===\n")

    # PRO tier with no overage
    pro_cost_no_overage = get_total_monthly_cost(MonetizationTier.PRO, 500_000)
    print(f"PRO tier (500K tokens): ${pro_cost_no_overage}")

    # PRO tier with overage
    pro_cost_overage = get_total_monthly_cost(MonetizationTier.PRO, 1_500_000)
    print(f"PRO tier (1.5M tokens): ${pro_cost_overage}")

    # Tier upgrade suggestion
    suggested = suggest_tier_upgrade(MonetizationTier.PRO, 900_000)
    print(f"Suggested upgrade from PRO at 900K tokens: {suggested.value if suggested else 'None'}")
    print()

    # Display active experiments
    print("=== Active Experiments ===\n")
    for exp in get_active_experiments():
        print(f"Experiment: {exp.name}")
        print(f"  ID: {exp.exp_id}")
        print(f"  Hypothesis: {exp.hypothesis}")
        print(f"  Target: {exp.target_conversion_rate*100}% improvement")
        print(f"  Period: {exp.start_date} to {exp.end_date}")
        print()
