"""
Financial Guardrail System for ADSM Orchestrator
Enforces Subscription Token (ST) model as primary, Pay-Per-Token (PPT) as fallback

Authority: GG (Lead Strategist)
Priority: P0 (Financial Mandate)
Correlation ID: gg-20251115-st-enforcement
Scientific Basis: Industry research validates prepaid models reduce costs by 72%
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, Optional, Tuple


class BillingModel(Enum):
    """Billing model types for API usage"""
    SUBSCRIPTION_TOKEN = "subscription_token"  # Primary model (ST)
    PAY_PER_TOKEN = "pay_per_token"           # Fallback model (PPT)
    UNKNOWN = "unknown"


class EscalationSeverity(Enum):
    """Escalation severity levels"""
    P0_CRITICAL = "P0_CRITICAL"  # Auto-escalate immediately
    P1_MAJOR = "P1_MAJOR"        # Escalate within 1 hour
    P2_MINOR = "P2_MINOR"        # Log and monitor


@dataclass
class SubscriptionTokenStatus:
    """Represents current subscription token balance and status"""
    balance: int  # Remaining tokens in subscription
    monthly_allocation: int  # Total tokens allocated per month
    reset_date: str  # When balance resets (ISO 8601)
    status: str  # "active", "low", "depleted", "expired"
    tier: str  # "basic", "professional", "enterprise"

    def utilization_pct(self) -> float:
        """Calculate current utilization percentage"""
        if self.monthly_allocation == 0:
            return 0.0
        used = self.monthly_allocation - self.balance
        return round((used / self.monthly_allocation) * 100, 2)

    def is_low_balance(self, threshold_pct: float = 20.0) -> bool:
        """Check if balance is below threshold percentage"""
        return self.utilization_pct() >= (100 - threshold_pct)


@dataclass
class TaskFinancialSpec:
    """Financial specification for a task execution"""
    task_id: str
    estimated_tokens: int  # Estimated tokens required
    hypothesis_id: str  # e.g., "H61", "H62"
    phase: str  # ADSM phase (H, E, X, V, S, P, R)
    allow_ppt_fallback: bool = False  # Whether PPT fallback is allowed
    max_cost_usd: float = 0.15  # Maximum cost per task (hard limit)
    priority: str = "P1"  # Task priority

    # Cost tracking
    actual_tokens_used: int = 0
    actual_cost_usd: float = 0.0
    billing_model_used: BillingModel = BillingModel.UNKNOWN


@dataclass
class FinancialDecision:
    """Result of financial eligibility check"""
    approved: bool
    billing_model: BillingModel
    reason: str
    estimated_cost_usd: float
    warnings: list = field(default_factory=list)
    escalation_required: bool = False
    escalation_severity: Optional[EscalationSeverity] = None


class FinancialGuardrailSystem:
    """
    Enforces financial guardrails for ADSM Orchestrator

    Key Principles:
    1. Subscription Token (ST) is PRIMARY billing model
    2. Pay-Per-Token (PPT) is FALLBACK only (requires approval)
    3. Hard cost limits enforced (default: $0.15/task)
    4. Auto-escalate to GG when guardrails violated

    Industry Research Basis:
    - Anthropic: Prepaid credits as primary model
    - Azure PTU: 72% cost reduction vs PAYG
    - AWS: Savings Plans offer 72% discount
    - Salesforce: Credit-based consumption standard
    """

    def __init__(
        self,
        max_cost_per_task_usd: float = 0.15,
        margin_floor_pct: float = 40.0,
        low_balance_threshold_pct: float = 20.0,
        cost_per_token_ppt: float = 0.000015,  # Typical Claude API rate
    ):
        """
        Initialize financial guardrail system

        Args:
            max_cost_per_task_usd: Maximum allowed cost per task (hard limit)
            margin_floor_pct: Minimum gross margin percentage (hard limit)
            low_balance_threshold_pct: Threshold for low balance warning
            cost_per_token_ppt: Cost per token for PPT model (fallback)
        """
        self.max_cost_per_task_usd = max_cost_per_task_usd
        self.margin_floor_pct = margin_floor_pct
        self.low_balance_threshold_pct = low_balance_threshold_pct
        self.cost_per_token_ppt = cost_per_token_ppt

        self.logger = logging.getLogger(__name__)

        # Escalation tracking
        self.escalation_log: list = []

        self.logger.info(
            f"Financial Guardrail System initialized: "
            f"max_cost=${max_cost_per_task_usd}, "
            f"margin_floor={margin_floor_pct}%, "
            f"low_balance_threshold={low_balance_threshold_pct}%"
        )

    def get_subscription_token_status(self) -> SubscriptionTokenStatus:
        """
        Fetch current subscription token status

        In production: This would query billing API or database
        For v1: Returns mock data based on realistic subscription tier

        Returns:
            Current ST status with balance, allocation, tier info
        """
        # v1: Mock implementation
        # Production would call: billing_api.get_subscription_status()

        # Realistic enterprise tier allocation
        return SubscriptionTokenStatus(
            balance=8_500_000,  # Remaining tokens
            monthly_allocation=10_000_000,  # 10M tokens/month (enterprise tier)
            reset_date="2025-12-01T00:00:00Z",
            status="active",
            tier="enterprise"
        )

    def is_task_eligible_for_dispatch(
        self,
        task_spec: TaskFinancialSpec
    ) -> FinancialDecision:
        """
        Check if task is eligible for dispatch under financial guardrails

        Decision Flow:
        1. Check ST balance first (primary model)
        2. If ST insufficient, check PPT fallback permission
        3. Validate cost against hard limits
        4. Generate approval/rejection decision

        Args:
            task_spec: Task financial specification

        Returns:
            FinancialDecision with approval status and reasoning
        """
        self.logger.info(
            f"Evaluating financial eligibility: {task_spec.task_id} "
            f"({task_spec.hypothesis_id} Phase {task_spec.phase})"
        )

        # Step 1: Get current ST status
        st_status = self.get_subscription_token_status()

        # Step 2: Check if ST can cover the task
        if st_status.balance >= task_spec.estimated_tokens:
            # ST model can be used (primary path)
            estimated_cost = 0.0  # ST is prepaid, marginal cost = 0

            # Check for low balance warning
            warnings = []
            if st_status.is_low_balance(self.low_balance_threshold_pct):
                warnings.append(
                    f"ST balance low: {st_status.balance:,} tokens remaining "
                    f"({st_status.utilization_pct()}% utilized)"
                )

            self.logger.info(
                f"✅ Task approved via ST model: {task_spec.task_id} "
                f"(estimated {task_spec.estimated_tokens:,} tokens, "
                f"balance: {st_status.balance:,})"
            )

            return FinancialDecision(
                approved=True,
                billing_model=BillingModel.SUBSCRIPTION_TOKEN,
                reason=f"ST balance sufficient ({st_status.balance:,} tokens available)",
                estimated_cost_usd=estimated_cost,
                warnings=warnings,
                escalation_required=False
            )

        # Step 3: ST insufficient - check PPT fallback permission
        if not task_spec.allow_ppt_fallback:
            # PPT fallback not allowed - REJECT
            self.logger.warning(
                f"❌ Task rejected: {task_spec.task_id} - "
                f"Insufficient ST balance ({st_status.balance:,} tokens) and "
                f"PPT fallback not authorized"
            )

            escalation = EscalationSeverity.P0_CRITICAL
            self._log_escalation(task_spec, st_status, escalation)

            return FinancialDecision(
                approved=False,
                billing_model=BillingModel.SUBSCRIPTION_TOKEN,
                reason=(
                    f"P0 VIOLATION: Insufficient ST balance "
                    f"({st_status.balance:,} tokens available, "
                    f"{task_spec.estimated_tokens:,} required). "
                    f"PPT fallback not authorized."
                ),
                estimated_cost_usd=0.0,
                warnings=[],
                escalation_required=True,
                escalation_severity=escalation
            )

        # Step 4: PPT fallback allowed - calculate cost
        estimated_ppt_cost = task_spec.estimated_tokens * self.cost_per_token_ppt

        if estimated_ppt_cost > task_spec.max_cost_usd:
            # Cost exceeds hard limit - REJECT
            self.logger.warning(
                f"❌ Task rejected: {task_spec.task_id} - "
                f"Estimated PPT cost ${estimated_ppt_cost:.4f} exceeds "
                f"hard limit ${task_spec.max_cost_usd}"
            )

            escalation = EscalationSeverity.P0_CRITICAL
            self._log_escalation(task_spec, st_status, escalation)

            return FinancialDecision(
                approved=False,
                billing_model=BillingModel.PAY_PER_TOKEN,
                reason=(
                    f"P0 VIOLATION: Estimated PPT cost ${estimated_ppt_cost:.4f} "
                    f"exceeds hard limit ${task_spec.max_cost_usd}"
                ),
                estimated_cost_usd=estimated_ppt_cost,
                warnings=[],
                escalation_required=True,
                escalation_severity=escalation
            )

        # Step 5: PPT fallback approved (with warnings)
        self.logger.warning(
            f"⚠️ Task approved via PPT fallback: {task_spec.task_id} "
            f"(estimated cost: ${estimated_ppt_cost:.4f}, "
            f"ST balance depleted)"
        )

        warnings = [
            f"Using PPT fallback - cost center activated (${estimated_ppt_cost:.4f})",
            f"ST balance insufficient ({st_status.balance:,} tokens)",
            "Recommend replenishing ST balance to avoid PPT costs"
        ]

        # PPT usage triggers P1 escalation (monitoring required)
        escalation = EscalationSeverity.P1_MAJOR
        self._log_escalation(task_spec, st_status, escalation)

        return FinancialDecision(
            approved=True,
            billing_model=BillingModel.PAY_PER_TOKEN,
            reason=f"PPT fallback authorized (estimated cost: ${estimated_ppt_cost:.4f})",
            estimated_cost_usd=estimated_ppt_cost,
            warnings=warnings,
            escalation_required=True,
            escalation_severity=escalation
        )

    def _log_escalation(
        self,
        task_spec: TaskFinancialSpec,
        st_status: SubscriptionTokenStatus,
        severity: EscalationSeverity
    ):
        """Log escalation event for audit trail"""
        escalation_event = {
            "timestamp": datetime.now().isoformat(),
            "task_id": task_spec.task_id,
            "hypothesis_id": task_spec.hypothesis_id,
            "phase": task_spec.phase,
            "severity": severity.value,
            "st_balance": st_status.balance,
            "st_utilization_pct": st_status.utilization_pct(),
            "estimated_tokens": task_spec.estimated_tokens,
            "ppt_fallback_allowed": task_spec.allow_ppt_fallback
        }

        self.escalation_log.append(escalation_event)

        self.logger.error(
            f"🚨 ESCALATION {severity.value}: {task_spec.task_id} - "
            f"Financial guardrail violation detected"
        )

    def get_financial_health_status(self) -> Dict:
        """Get comprehensive financial health metrics"""
        st_status = self.get_subscription_token_status()

        return {
            "timestamp": datetime.now().isoformat(),
            "billing_model_primary": BillingModel.SUBSCRIPTION_TOKEN.value,
            "billing_model_fallback": BillingModel.PAY_PER_TOKEN.value,
            "subscription_token": {
                "balance": st_status.balance,
                "monthly_allocation": st_status.monthly_allocation,
                "utilization_pct": st_status.utilization_pct(),
                "status": st_status.status,
                "tier": st_status.tier,
                "reset_date": st_status.reset_date,
                "is_low_balance": st_status.is_low_balance(self.low_balance_threshold_pct)
            },
            "guardrails": {
                "max_cost_per_task_usd": self.max_cost_per_task_usd,
                "margin_floor_pct": self.margin_floor_pct,
                "low_balance_threshold_pct": self.low_balance_threshold_pct,
                "cost_per_token_ppt_fallback": self.cost_per_token_ppt
            },
            "escalations": {
                "total_count": len(self.escalation_log),
                "recent_escalations": self.escalation_log[-5:]  # Last 5 events
            }
        }


@dataclass
class APIUsageLog:
    """Log entry for API usage tracking"""
    timestamp: str
    model: str  # "gemini-2.0-flash", "gemini-2.5-pro", "grok-code-fast-1"
    task_id: str
    hypothesis_id: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: float


class APIBudgetMonitor:
    """
    Monitors API costs against budget guardrails
    Integrates with FinancialGuardrailSystem for unified cost tracking

    Authority: GG (Lead Strategist)
    Decision: DEC-20251115-001 (Ultra vs API Strategy)
    """

    def __init__(
        self,
        monthly_budget_gemini: float = 80.0,
        monthly_budget_xai: float = 40.0,
        alert_threshold_pct: float = 80.0
    ):
        """
        Initialize API budget monitor

        Args:
            monthly_budget_gemini: Monthly budget for Gemini API (USD)
            monthly_budget_xai: Monthly budget for xAI API (USD)
            alert_threshold_pct: Alert when spend > this % of budget
        """
        self.monthly_budget_gemini = monthly_budget_gemini
        self.monthly_budget_xai = monthly_budget_xai
        self.monthly_budget_total = monthly_budget_gemini + monthly_budget_xai
        self.alert_threshold_pct = alert_threshold_pct

        self.logger = logging.getLogger(__name__)

        # In-memory tracking (production would use database)
        self.usage_log: list[APIUsageLog] = []
        self.current_month_spend_gemini = 0.0
        self.current_month_spend_xai = 0.0

    def log_api_call(
        self,
        model: str,
        task_id: str,
        hypothesis_id: str,
        input_tokens: int,
        output_tokens: int,
        cost_usd: float,
        latency_ms: float
    ):
        """Log an API call for cost tracking"""
        log_entry = APIUsageLog(
            timestamp=datetime.now().isoformat(),
            model=model,
            task_id=task_id,
            hypothesis_id=hypothesis_id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost_usd,
            latency_ms=latency_ms
        )

        self.usage_log.append(log_entry)

        # Update running totals
        if "gemini" in model.lower():
            self.current_month_spend_gemini += cost_usd
        elif "grok" in model.lower() or "xai" in model.lower():
            self.current_month_spend_xai += cost_usd

        # Check for budget alerts
        self._check_budget_alerts()

    def _check_budget_alerts(self):
        """Check if spending is approaching budget limits"""
        gemini_pct = (self.current_month_spend_gemini / self.monthly_budget_gemini) * 100
        xai_pct = (self.current_month_spend_xai / self.monthly_budget_xai) * 100
        total_pct = (
            (self.current_month_spend_gemini + self.current_month_spend_xai) /
            self.monthly_budget_total
        ) * 100

        if gemini_pct >= self.alert_threshold_pct:
            self.logger.warning(
                f"⚠️ Gemini API spend at {gemini_pct:.1f}% of budget "
                f"(${self.current_month_spend_gemini:.2f} / ${self.monthly_budget_gemini:.2f})"
            )

        if xai_pct >= self.alert_threshold_pct:
            self.logger.warning(
                f"⚠️ xAI API spend at {xai_pct:.1f}% of budget "
                f"(${self.current_month_spend_xai:.2f} / ${self.monthly_budget_xai:.2f})"
            )

        if total_pct >= self.alert_threshold_pct:
            self.logger.warning(
                f"⚠️ Total API spend at {total_pct:.1f}% of budget "
                f"(${self.current_month_spend_gemini + self.current_month_spend_xai:.2f} / "
                f"${self.monthly_budget_total:.2f})"
            )

    def get_budget_status(self) -> Dict:
        """Get current budget utilization status"""
        total_spend = self.current_month_spend_gemini + self.current_month_spend_xai

        return {
            "timestamp": datetime.now().isoformat(),
            "gemini_api": {
                "spend_usd": round(self.current_month_spend_gemini, 2),
                "budget_usd": self.monthly_budget_gemini,
                "utilization_pct": round(
                    (self.current_month_spend_gemini / self.monthly_budget_gemini) * 100, 2
                ),
                "remaining_usd": round(
                    self.monthly_budget_gemini - self.current_month_spend_gemini, 2
                )
            },
            "xai_api": {
                "spend_usd": round(self.current_month_spend_xai, 2),
                "budget_usd": self.monthly_budget_xai,
                "utilization_pct": round(
                    (self.current_month_spend_xai / self.monthly_budget_xai) * 100, 2
                ),
                "remaining_usd": round(
                    self.monthly_budget_xai - self.current_month_spend_xai, 2
                )
            },
            "total": {
                "spend_usd": round(total_spend, 2),
                "budget_usd": self.monthly_budget_total,
                "utilization_pct": round(
                    (total_spend / self.monthly_budget_total) * 100, 2
                ),
                "remaining_usd": round(
                    self.monthly_budget_total - total_spend, 2
                )
            },
            "alert_status": (
                "CRITICAL" if (total_spend / self.monthly_budget_total) * 100 >= 100
                else "WARNING" if (total_spend / self.monthly_budget_total) * 100 >= self.alert_threshold_pct
                else "HEALTHY"
            )
        }


class UnifiedCostMonitor:
    """
    Unified cost monitoring combining Subscription Token + API costs
    Integrates existing FinancialGuardrailSystem with new API budget tracking

    Authority: GG (Lead Strategist)
    Purpose: Holistic view of all LLM costs (ST + API) for budget enforcement
    """

    def __init__(
        self,
        financial_guardrails: FinancialGuardrailSystem,
        api_budget_monitor: APIBudgetMonitor
    ):
        """
        Initialize unified cost monitor

        Args:
            financial_guardrails: Existing ST-based financial guardrails
            api_budget_monitor: New API budget monitoring
        """
        self.financial_guardrails = financial_guardrails
        self.api_budget_monitor = api_budget_monitor
        self.logger = logging.getLogger(__name__)

    def get_comprehensive_cost_report(self) -> Dict:
        """
        Generate comprehensive cost report across all billing models

        Returns:
            Unified cost report with ST + API costs
        """
        st_health = self.financial_guardrails.get_financial_health_status()
        api_status = self.api_budget_monitor.get_budget_status()

        return {
            "timestamp": datetime.now().isoformat(),
            "subscription_token_model": st_health["subscription_token"],
            "api_model": api_status,
            "combined_assessment": {
                "st_status": st_health["subscription_token"]["status"],
                "api_status": api_status["alert_status"],
                "overall_health": self._assess_overall_health(st_health, api_status),
                "recommendations": self._generate_recommendations(st_health, api_status)
            }
        }

    def _assess_overall_health(self, st_health: Dict, api_status: Dict) -> str:
        """Assess overall financial health across both billing models"""
        st_ok = not st_health["subscription_token"]["is_low_balance"]
        api_ok = api_status["alert_status"] == "HEALTHY"

        if st_ok and api_ok:
            return "HEALTHY"
        elif not st_ok and not api_ok:
            return "CRITICAL"
        else:
            return "WARNING"

    def _generate_recommendations(self, st_health: Dict, api_status: Dict) -> list:
        """Generate actionable recommendations based on cost patterns"""
        recommendations = []

        # ST recommendations
        if st_health["subscription_token"]["is_low_balance"]:
            recommendations.append(
                f"Replenish Subscription Token balance "
                f"({st_health['subscription_token']['balance']:,} tokens remaining)"
            )

        # API recommendations
        gemini_util = api_status["gemini_api"]["utilization_pct"]
        xai_util = api_status["xai_api"]["utilization_pct"]

        if gemini_util > 80:
            recommendations.append(
                f"Gemini API budget at {gemini_util:.1f}% - "
                f"consider increasing budget or optimizing to Gemini 2.0 Flash"
            )

        if xai_util > 80:
            recommendations.append(
                f"xAI API budget at {xai_util:.1f}% - "
                f"review code task frequency or increase budget"
            )

        # Strategic recommendations
        total_api_spend = (
            api_status["gemini_api"]["spend_usd"] +
            api_status["xai_api"]["spend_usd"]
        )

        if total_api_spend < 20:
            recommendations.append(
                f"Low API spend (${total_api_spend:.2f}/mo) - "
                f"confirm Google AI Ultra not providing better value"
            )

        if total_api_spend > 150:
            recommendations.append(
                f"High API spend (${total_api_spend:.2f}/mo) - "
                f"evaluate if Google AI Ultra at $249.99/mo may be cost-effective"
            )

        return recommendations


# Factory function for creating financial guardrail system
def create_financial_guardrails(
    max_cost_per_task_usd: float = 0.15,
    margin_floor_pct: float = 40.0
) -> FinancialGuardrailSystem:
    """
    Create and configure financial guardrail system

    Args:
        max_cost_per_task_usd: Maximum cost per task (default: $0.15 per H61/H62)
        margin_floor_pct: Minimum gross margin (default: 40%)

    Returns:
        Configured FinancialGuardrailSystem instance
    """
    return FinancialGuardrailSystem(
        max_cost_per_task_usd=max_cost_per_task_usd,
        margin_floor_pct=margin_floor_pct
    )


def create_unified_cost_monitor(
    max_cost_per_task_usd: float = 0.15,
    margin_floor_pct: float = 40.0,
    monthly_budget_gemini: float = 80.0,
    monthly_budget_xai: float = 40.0
) -> UnifiedCostMonitor:
    """
    Create unified cost monitor combining ST + API tracking

    Args:
        max_cost_per_task_usd: Maximum cost per task (ST model)
        margin_floor_pct: Minimum gross margin
        monthly_budget_gemini: Monthly Gemini API budget (USD)
        monthly_budget_xai: Monthly xAI API budget (USD)

    Returns:
        Configured UnifiedCostMonitor instance
    """
    financial_guardrails = create_financial_guardrails(
        max_cost_per_task_usd=max_cost_per_task_usd,
        margin_floor_pct=margin_floor_pct
    )

    api_budget_monitor = APIBudgetMonitor(
        monthly_budget_gemini=monthly_budget_gemini,
        monthly_budget_xai=monthly_budget_xai
    )

    return UnifiedCostMonitor(
        financial_guardrails=financial_guardrails,
        api_budget_monitor=api_budget_monitor
    )
