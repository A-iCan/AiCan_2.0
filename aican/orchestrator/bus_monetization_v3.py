"""
Bus Monetization Extensions for Schema v3

Implements AI cost tracking, experiment tracking, and usage-based metering
following best practices from:
- AWS Bedrock: Invocation-level cost allocation tags
- Microsoft 365 Copilot: Message-based pricing and complexity tiers
- Salesforce Einstein: Usage metering with tiered pricing
- Google Vertex AI: Request-based billing (only successful operations)

Monetization Model:
1. Tier 0 (Free): Basic operations, limited usage
2. Tier 1 (Pro): Advanced features, higher limits
3. Tier 2 (Team): Multi-user, collaboration features
4. Tier 3 (Enterprise): Custom limits, dedicated support

Usage Metering:
- AI Operations: Token-based (input + output tokens)
- Complexity Tiers: Simple (1x), Medium (2x), Complex (4x)
- Experiment Tracking: A/B testing with statistical validation
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Optional, Any
from decimal import Decimal

from aican.orchestrator.bus_schema_v3 import BusMessageV3, MessageType, Priority, Actor


class OperationComplexity(str, Enum):
    """Operation complexity tiers for pricing."""
    SIMPLE = "SIMPLE"       # 1x cost: Basic CRUD, status checks
    MEDIUM = "MEDIUM"       # 2x cost: AI analysis, code review
    COMPLEX = "COMPLEX"     # 4x cost: Multi-agent coordination, deployment
    PREMIUM = "PREMIUM"     # 8x cost: Real-time collaboration, enterprise features


class MonetizationTier(str, Enum):
    """Customer pricing tiers."""
    FREE = "FREE"               # Tier 0: Basic features, limited usage
    PRO = "PRO"                 # Tier 1: Advanced features, higher limits
    TEAM = "TEAM"               # Tier 2: Multi-user, collaboration
    ENTERPRISE = "ENTERPRISE"   # Tier 3: Custom limits, dedicated support


class MonetizationEventKind(str, Enum):
    """Monetization-specific event kinds for Bus v3."""
    AI_OPERATION_COST = "AI_OPERATION_COST"           # AI model invocation with cost
    EXPERIMENT_STARTED = "EXPERIMENT_STARTED"         # New A/B test started
    EXPERIMENT_RESULT = "EXPERIMENT_RESULT"           # Experiment result collected
    USAGE_THRESHOLD_WARNING = "USAGE_THRESHOLD_WARNING"  # Approaching tier limit
    USAGE_THRESHOLD_EXCEEDED = "USAGE_THRESHOLD_EXCEEDED"  # Exceeded tier limit
    TIER_UPGRADE_SUGGESTED = "TIER_UPGRADE_SUGGESTED"  # Suggest tier upgrade
    COST_ANOMALY_DETECTED = "COST_ANOMALY_DETECTED"   # Unusual cost pattern


@dataclass
class AIOperationCost:
    """
    Cost tracking for AI operations.

    Follows AWS Bedrock pattern: invocation-level tagging with metadata.
    Follows Google Vertex AI: Only bill successful (HTTP 200) operations.
    """
    model_name: str                          # e.g., "claude-sonnet-4.5", "gpt-4o"
    operation_type: str                      # e.g., "code_generation", "code_review"
    complexity: OperationComplexity          # Simple/Medium/Complex/Premium
    input_tokens: int                        # Input tokens consumed
    output_tokens: int                       # Output tokens generated
    total_tokens: int                        # Total tokens (input + output)
    base_cost_usd: Decimal                   # Base cost in USD (before complexity multiplier)
    complexity_multiplier: float             # Complexity multiplier (1x, 2x, 4x, 8x)
    final_cost_usd: Decimal                  # Final cost (base * multiplier)
    success: bool = True                     # Only bill successful operations
    duration_ms: Optional[int] = None        # Operation duration in milliseconds
    region: str = "us-central1"              # Cloud region for cost allocation

    # Cost allocation tags (AWS pattern)
    cost_center: Optional[str] = None        # Department/team identifier
    project_id: Optional[str] = None         # Project identifier
    environment: str = "production"          # production/staging/development

    # Experiment tracking
    exp_id: Optional[str] = None             # Experiment identifier (AiDSM)
    hypothesis: Optional[str] = None         # Experiment hypothesis

    def to_metadata(self) -> Dict[str, Any]:
        """Convert to metadata dict for Bus v3 message."""
        return {
            "model_name": self.model_name,
            "operation_type": self.operation_type,
            "complexity": self.complexity.value,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "base_cost_usd": str(self.base_cost_usd),
            "complexity_multiplier": self.complexity_multiplier,
            "final_cost_usd": str(self.final_cost_usd),
            "success": self.success,
            "duration_ms": self.duration_ms,
            "region": self.region,
            "cost_center": self.cost_center,
            "project_id": self.project_id,
            "environment": self.environment,
            "exp_id": self.exp_id,
            "hypothesis": self.hypothesis,
        }

    @classmethod
    def calculate_cost(
        cls,
        model_name: str,
        operation_type: str,
        complexity: OperationComplexity,
        input_tokens: int,
        output_tokens: int,
        **kwargs
    ) -> 'AIOperationCost':
        """
        Calculate AI operation cost with complexity multiplier.

        Pricing (example rates, USD per 1M tokens):
        - claude-sonnet-4.5: $3.00 input / $15.00 output
        - gpt-4o: $5.00 input / $15.00 output

        Complexity multipliers:
        - SIMPLE: 1x (basic operations)
        - MEDIUM: 2x (AI analysis)
        - COMPLEX: 4x (multi-agent)
        - PREMIUM: 8x (enterprise features)
        """
        # Model pricing (USD per 1M tokens)
        PRICING = {
            "claude-sonnet-4.5": {"input": Decimal("3.00"), "output": Decimal("15.00")},
            "gpt-4o": {"input": Decimal("5.00"), "output": Decimal("15.00")},
            "claude-haiku-3.5": {"input": Decimal("0.80"), "output": Decimal("4.00")},
        }

        # Complexity multipliers
        MULTIPLIERS = {
            OperationComplexity.SIMPLE: 1.0,
            OperationComplexity.MEDIUM: 2.0,
            OperationComplexity.COMPLEX: 4.0,
            OperationComplexity.PREMIUM: 8.0,
        }

        # Get model pricing
        model_pricing = PRICING.get(model_name, {"input": Decimal("5.00"), "output": Decimal("15.00")})

        # Calculate base cost (per 1M tokens)
        input_cost = (Decimal(input_tokens) / Decimal(1_000_000)) * model_pricing["input"]
        output_cost = (Decimal(output_tokens) / Decimal(1_000_000)) * model_pricing["output"]
        base_cost = input_cost + output_cost

        # Apply complexity multiplier
        multiplier = MULTIPLIERS[complexity]
        final_cost = base_cost * Decimal(str(multiplier))

        return cls(
            model_name=model_name,
            operation_type=operation_type,
            complexity=complexity,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            base_cost_usd=base_cost,
            complexity_multiplier=multiplier,
            final_cost_usd=final_cost,
            **kwargs
        )


@dataclass
class ExperimentMetadata:
    """
    Experiment tracking metadata for AiDSM (AI Development Scientific Method).

    Follows AiDSM framework:
    - Hypothesis: What we expect to happen
    - Measurement: What we observe (n ≥ 30 samples)
    - Outcome: KEEP/INTEGRATE/OMIT decision (NNP score)
    """
    exp_id: str                              # Unique experiment identifier
    hypothesis: str                          # Hypothesis being tested
    variant: str                             # Experiment variant (control/treatment)
    sample_size: int = 0                     # Number of samples collected
    target_sample_size: int = 30             # Target sample size (AiDSM minimum)

    # Outcome tracking
    success_count: int = 0                   # Number of successful outcomes
    failure_count: int = 0                   # Number of failed outcomes
    nnp_score: Optional[float] = None        # Net Normalized Performance (0-1)

    # Decision (KIO framework)
    decision: Optional[str] = None           # KEEP (≥0.70) / INTEGRATE (0.40-0.69) / OMIT (<0.40)
    confidence_p_value: Optional[float] = None  # Statistical confidence (p < 0.05)

    # Metadata
    started_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    completed_at: Optional[str] = None

    def to_metadata(self) -> Dict[str, Any]:
        """Convert to metadata dict for Bus v3 message."""
        return {
            "exp_id": self.exp_id,
            "hypothesis": self.hypothesis,
            "variant": self.variant,
            "sample_size": self.sample_size,
            "target_sample_size": self.target_sample_size,
            "success_count": self.success_count,
            "failure_count": self.failure_count,
            "nnp_score": self.nnp_score,
            "decision": self.decision,
            "confidence_p_value": self.confidence_p_value,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
        }

    def record_outcome(self, success: bool) -> None:
        """Record experiment outcome and update NNP score."""
        self.sample_size += 1
        if success:
            self.success_count += 1
        else:
            self.failure_count += 1

        # Calculate NNP score (Net Normalized Performance)
        if self.sample_size > 0:
            self.nnp_score = self.success_count / self.sample_size

            # Apply KIO decision framework
            if self.nnp_score >= 0.70:
                self.decision = "KEEP"
            elif self.nnp_score >= 0.40:
                self.decision = "INTEGRATE"
            else:
                self.decision = "OMIT"


@dataclass
class UsageThresholdAlert:
    """Usage threshold alert for tier limits."""
    tier: MonetizationTier                   # Current tier
    resource_type: str                       # e.g., "ai_tokens", "api_calls"
    current_usage: int                       # Current usage count
    limit: int                               # Tier limit
    utilization_pct: float                   # Utilization percentage (0-100)
    threshold_type: str                      # "warning" (80%) or "exceeded" (100%)
    suggested_tier: Optional[MonetizationTier] = None  # Suggested upgrade tier

    def to_metadata(self) -> Dict[str, Any]:
        """Convert to metadata dict for Bus v3 message."""
        return {
            "tier": self.tier.value,
            "resource_type": self.resource_type,
            "current_usage": self.current_usage,
            "limit": self.limit,
            "utilization_pct": self.utilization_pct,
            "threshold_type": self.threshold_type,
            "suggested_tier": self.suggested_tier.value if self.suggested_tier else None,
        }


def create_ai_cost_event(
    actor: Actor,
    correlation_id: str,
    ai_cost: AIOperationCost,
    priority: Priority = Priority.P2,
    pointers: Optional[Dict[str, str]] = None,
    target: Optional[list[str]] = None,
) -> BusMessageV3:
    """
    Create a monetization event for AI operation cost tracking.

    Args:
        actor: Agent performing the operation
        correlation_id: Task identifier
        ai_cost: AI operation cost details
        priority: Message priority
        pointers: URLs to related resources
        target: List of recipients

    Returns:
        BusMessageV3 with monetization metadata
    """
    return BusMessageV3(
        type=MessageType.TELEMETRY,
        priority=priority,
        actor=actor,
        correlation_id=correlation_id,
        target=target or ["ALL"],
        event=f"monetization:{MonetizationEventKind.AI_OPERATION_COST.value.lower()}",
        pointers=pointers or {},
        metadata={
            "kind": MonetizationEventKind.AI_OPERATION_COST.value,
            "ai_cost": ai_cost.to_metadata(),
            "sop_version": "v25.1",
        }
    )


def create_experiment_event(
    actor: Actor,
    correlation_id: str,
    experiment: ExperimentMetadata,
    event_kind: MonetizationEventKind,
    priority: Priority = Priority.P1,
    pointers: Optional[Dict[str, str]] = None,
    target: Optional[list[str]] = None,
) -> BusMessageV3:
    """
    Create a monetization event for experiment tracking.

    Args:
        actor: Agent running the experiment
        correlation_id: Task identifier
        experiment: Experiment metadata
        event_kind: EXPERIMENT_STARTED or EXPERIMENT_RESULT
        priority: Message priority
        pointers: URLs to related resources
        target: List of recipients

    Returns:
        BusMessageV3 with experiment metadata
    """
    return BusMessageV3(
        type=MessageType.TELEMETRY,
        priority=priority,
        actor=actor,
        correlation_id=correlation_id,
        target=target or ["ALL"],
        event=f"monetization:{event_kind.value.lower()}",
        pointers=pointers or {},
        metadata={
            "kind": event_kind.value,
            "experiment": experiment.to_metadata(),
            "sop_version": "v25.1",
        }
    )


def create_usage_alert_event(
    actor: Actor,
    correlation_id: str,
    alert: UsageThresholdAlert,
    priority: Priority = Priority.P1,
    pointers: Optional[Dict[str, str]] = None,
    target: Optional[list[str]] = None,
) -> BusMessageV3:
    """
    Create a monetization event for usage threshold alerts.

    Args:
        actor: Agent detecting the threshold breach
        correlation_id: Task identifier
        alert: Usage threshold alert details
        priority: Message priority
        pointers: URLs to related resources
        target: List of recipients

    Returns:
        BusMessageV3 with alert metadata
    """
    event_kind = (
        MonetizationEventKind.USAGE_THRESHOLD_EXCEEDED
        if alert.threshold_type == "exceeded"
        else MonetizationEventKind.USAGE_THRESHOLD_WARNING
    )

    return BusMessageV3(
        type=MessageType.TELEMETRY,
        priority=priority,
        actor=actor,
        correlation_id=correlation_id,
        target=target or ["ALL"],
        event=f"monetization:{event_kind.value.lower()}",
        pointers=pointers or {},
        metadata={
            "kind": event_kind.value,
            "usage_alert": alert.to_metadata(),
            "sop_version": "v25.1",
        }
    )


# Example usage
if __name__ == "__main__":
    import json

    # Example 1: Track AI operation cost
    ai_cost = AIOperationCost.calculate_cost(
        model_name="claude-sonnet-4.5",
        operation_type="code_generation",
        complexity=OperationComplexity.MEDIUM,
        input_tokens=5000,
        output_tokens=3000,
        success=True,
        duration_ms=1250,
        cost_center="engineering",
        project_id="aican-2.0",
        exp_id="cg-monetization-plan-v1",
        hypothesis="Medium complexity generates better code quality"
    )

    cost_event = create_ai_cost_event(
        actor=Actor.CC,
        correlation_id="code-gen-task-001",
        ai_cost=ai_cost,
        priority=Priority.P2,
        pointers={"task": "https://github.com/A-iCan/AiCan_2.0/issues/525"}
    )

    print("AI Cost Event:")
    print(json.dumps(cost_event.to_dict(), indent=2))
    print()

    # Example 2: Track experiment result
    experiment = ExperimentMetadata(
        exp_id="cg-monetization-plan-nudge-v1",
        hypothesis="Tiered pricing increases conversion by 15%",
        variant="treatment",
        target_sample_size=30
    )

    # Simulate 25 successful outcomes
    for _ in range(25):
        experiment.record_outcome(success=True)

    # Simulate 5 failed outcomes
    for _ in range(5):
        experiment.record_outcome(success=False)

    experiment.completed_at = datetime.now(timezone.utc).isoformat()

    exp_event = create_experiment_event(
        actor=Actor.CG,
        correlation_id="monetization-experiment-001",
        experiment=experiment,
        event_kind=MonetizationEventKind.EXPERIMENT_RESULT,
        priority=Priority.P1,
        pointers={"experiment": "https://github.com/A-iCan/AiCan_2.0/issues/525"}
    )

    print("Experiment Result Event:")
    print(json.dumps(exp_event.to_dict(), indent=2))
    print()

    # Example 3: Usage threshold warning
    alert = UsageThresholdAlert(
        tier=MonetizationTier.PRO,
        resource_type="ai_tokens",
        current_usage=800_000,
        limit=1_000_000,
        utilization_pct=80.0,
        threshold_type="warning",
        suggested_tier=MonetizationTier.TEAM
    )

    alert_event = create_usage_alert_event(
        actor=Actor.SYSTEM,
        correlation_id="usage-monitor-001",
        alert=alert,
        priority=Priority.P1,
        pointers={"dashboard": "https://aican.io/dashboard/usage"}
    )

    print("Usage Alert Event:")
    print(json.dumps(alert_event.to_dict(), indent=2))
