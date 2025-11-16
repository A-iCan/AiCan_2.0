"""
AiCan MVP Monetization Architecture
Based on industry patterns:
- AWS Bedrock: Consumption-based with free tier
- Salesforce Agentforce: $125/user/month base + consumption
- Google Gemini: Free tier + pay-as-you-go
- Anthropic Claude: Separate subscription vs API pricing

Design Principles (F²S²):
- Fast: Instant tier upgrades/downgrades
- Safe: Hard limits prevent overages
- Simple: 3 tiers (Free/Pro/Enterprise)
- Scalable: Consumption-based, not seat-based
"""

import json
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, Optional, List
from dataclasses import dataclass, asdict
from enum import Enum
import logging

from .measurement import get_collector

logger = logging.getLogger(__name__)


class SubscriptionTier(Enum):
    """Subscription tier levels"""
    FREE = "free"
    PRO = "pro"
    ENTERPRISE = "enterprise"


@dataclass
class TierLimits:
    """Usage limits per subscription tier"""
    tier: SubscriptionTier
    monthly_tokens: int  # Maximum tokens per month
    daily_tokens: int    # Maximum tokens per day
    requests_per_minute: int  # Rate limit
    max_concurrent_tasks: int  # Concurrent task limit
    priority_support: bool
    sla_uptime: float  # SLA uptime guarantee (0.99 = 99%)
    cost_per_additional_1m_tokens: float  # Overage pricing


@dataclass
class UsageQuota:
    """Current usage quota tracking"""
    user_id: str
    tier: SubscriptionTier
    period_start: str
    period_end: str
    tokens_used: int
    tokens_limit: int
    requests_today: int
    daily_request_limit: int
    overage_tokens: int
    overage_cost_usd: float


class MonetizationManager:
    """
    MVP Monetization Manager
    Implements consumption-based pricing with free tier
    """

    def __init__(self, storage_path: str = "/home/user/AiCan_2.0/data/monetization"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.collector = get_collector()

        # Define tier configurations (based on industry research)
        self.tier_limits = {
            SubscriptionTier.FREE: TierLimits(
                tier=SubscriptionTier.FREE,
                monthly_tokens=1_000_000,  # 1M tokens/month (like Google free tier)
                daily_tokens=50_000,       # 50K tokens/day
                requests_per_minute=15,    # 15 RPM (like Google AI Studio)
                max_concurrent_tasks=2,
                priority_support=False,
                sla_uptime=0.95,  # 95% uptime
                cost_per_additional_1m_tokens=0.0  # No overage allowed
            ),
            SubscriptionTier.PRO: TierLimits(
                tier=SubscriptionTier.PRO,
                monthly_tokens=50_000_000,  # 50M tokens/month
                daily_tokens=2_000_000,     # 2M tokens/day
                requests_per_minute=100,    # 100 RPM
                max_concurrent_tasks=10,
                priority_support=True,
                sla_uptime=0.99,  # 99% uptime
                cost_per_additional_1m_tokens=10.0  # $10 per 1M overage
            ),
            SubscriptionTier.ENTERPRISE: TierLimits(
                tier=SubscriptionTier.ENTERPRISE,
                monthly_tokens=500_000_000,  # 500M tokens/month
                daily_tokens=20_000_000,     # 20M tokens/day
                requests_per_minute=1000,    # 1000 RPM
                max_concurrent_tasks=100,
                priority_support=True,
                sla_uptime=0.999,  # 99.9% uptime
                cost_per_additional_1m_tokens=5.0  # $5 per 1M overage (volume discount)
            )
        }

        # Pricing per tier (monthly base fee)
        self.tier_pricing = {
            SubscriptionTier.FREE: 0.0,       # Free
            SubscriptionTier.PRO: 99.0,       # $99/month (competitive with Claude Pro $20 + buffer)
            SubscriptionTier.ENTERPRISE: 499.0  # $499/month (under Salesforce $125/user for 5 users)
        }

    def get_user_tier(self, user_id: str) -> SubscriptionTier:
        """
        Get user's current subscription tier

        Args:
            user_id: User identifier

        Returns:
            SubscriptionTier enum
        """
        user_file = self.storage_path / f"user_{user_id}.json"

        if not user_file.exists():
            # Default to free tier for new users
            return SubscriptionTier.FREE

        with open(user_file) as f:
            user_data = json.load(f)
            return SubscriptionTier(user_data.get("tier", "free"))

    def get_usage_quota(self, user_id: str) -> UsageQuota:
        """
        Get user's current usage quota

        Args:
            user_id: User identifier

        Returns:
            UsageQuota with current usage and limits
        """
        tier = self.get_user_tier(user_id)
        limits = self.tier_limits[tier]

        # Get current billing period
        now = datetime.now(timezone.utc)
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        next_month = period_start + timedelta(days=32)
        period_end = next_month.replace(day=1) - timedelta(seconds=1)

        # Calculate usage from measurement data
        tokens_used = self._get_monthly_usage(user_id, period_start.strftime("%Y-%m-%d"))
        requests_today = self._get_daily_requests(user_id, now.strftime("%Y-%m-%d"))

        # Calculate overage
        overage_tokens = max(0, tokens_used - limits.monthly_tokens)
        overage_cost = (overage_tokens / 1_000_000) * limits.cost_per_additional_1m_tokens

        return UsageQuota(
            user_id=user_id,
            tier=tier,
            period_start=period_start.isoformat(),
            period_end=period_end.isoformat(),
            tokens_used=tokens_used,
            tokens_limit=limits.monthly_tokens,
            requests_today=requests_today,
            daily_request_limit=limits.daily_tokens,
            overage_tokens=overage_tokens,
            overage_cost_usd=overage_cost
        )

    def check_quota(self, user_id: str, estimated_tokens: int) -> tuple[bool, str]:
        """
        Check if user has quota for request

        Args:
            user_id: User identifier
            estimated_tokens: Estimated token count for request

        Returns:
            Tuple of (allowed: bool, reason: str)
        """
        quota = self.get_usage_quota(user_id)
        limits = self.tier_limits[quota.tier]

        # Check monthly limit
        if quota.tier == SubscriptionTier.FREE:
            # Free tier: hard limit, no overage
            if quota.tokens_used + estimated_tokens > limits.monthly_tokens:
                return False, (
                    f"Monthly quota exceeded ({quota.tokens_used}/{limits.monthly_tokens} tokens used). "
                    f"Upgrade to Pro for 50M tokens/month."
                )
        else:
            # Paid tiers: allow overage but warn
            if quota.tokens_used + estimated_tokens > limits.monthly_tokens:
                overage_tokens = (quota.tokens_used + estimated_tokens) - limits.monthly_tokens
                overage_cost = (overage_tokens / 1_000_000) * limits.cost_per_additional_1m_tokens
                logger.warning(
                    f"User {user_id} will incur overage: "
                    f"{overage_tokens:,} tokens = ${overage_cost:.2f}"
                )

        # Check daily limit
        if quota.requests_today + estimated_tokens > limits.daily_tokens:
            return False, (
                f"Daily quota exceeded ({quota.requests_today}/{limits.daily_tokens} tokens used today). "
                f"Resets at midnight UTC."
            )

        return True, "OK"

    def record_usage(
        self,
        user_id: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        task_type: str = "general"
    ):
        """
        Record usage for a user

        Args:
            user_id: User identifier
            model: Model used
            input_tokens: Input token count
            output_tokens: Output token count
            task_type: Task type
        """
        total_tokens = input_tokens + output_tokens

        # Record in user usage file
        usage_file = self.storage_path / f"usage_user_{user_id}.jsonl"

        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_id": user_id,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "task_type": task_type
        }

        with open(usage_file, "a") as f:
            f.write(json.dumps(record) + "\n")

    def upgrade_tier(self, user_id: str, new_tier: SubscriptionTier) -> bool:
        """
        Upgrade user to new tier

        Args:
            user_id: User identifier
            new_tier: New subscription tier

        Returns:
            True if upgrade successful
        """
        current_tier = self.get_user_tier(user_id)

        # Validate upgrade path
        tier_order = [SubscriptionTier.FREE, SubscriptionTier.PRO, SubscriptionTier.ENTERPRISE]
        if tier_order.index(new_tier) < tier_order.index(current_tier):
            logger.error(f"Cannot downgrade from {current_tier.value} to {new_tier.value}")
            return False

        # Update user data
        user_file = self.storage_path / f"user_{user_id}.json"
        user_data = {
            "user_id": user_id,
            "tier": new_tier.value,
            "upgraded_at": datetime.now(timezone.utc).isoformat(),
            "previous_tier": current_tier.value
        }

        with open(user_file, "w") as f:
            json.dump(user_data, f, indent=2)

        logger.info(f"User {user_id} upgraded from {current_tier.value} to {new_tier.value}")
        return True

    def generate_invoice(self, user_id: str, month: Optional[str] = None) -> Dict:
        """
        Generate invoice for user

        Args:
            user_id: User identifier
            month: Month in YYYY-MM format (defaults to current month)

        Returns:
            Invoice data dictionary
        """
        if month is None:
            month = datetime.now().strftime("%Y-%m")

        tier = self.get_user_tier(user_id)
        quota = self.get_usage_quota(user_id)

        base_fee = self.tier_pricing[tier]
        overage_fee = quota.overage_cost_usd
        total = base_fee + overage_fee

        invoice = {
            "invoice_id": f"INV-{user_id}-{month}",
            "user_id": user_id,
            "period": month,
            "tier": tier.value,
            "base_fee_usd": base_fee,
            "tokens_included": self.tier_limits[tier].monthly_tokens,
            "tokens_used": quota.tokens_used,
            "overage_tokens": quota.overage_tokens,
            "overage_fee_usd": overage_fee,
            "total_usd": total,
            "generated_at": datetime.now(timezone.utc).isoformat()
        }

        # Save invoice
        invoice_file = self.storage_path / f"invoice_{user_id}_{month}.json"
        with open(invoice_file, "w") as f:
            json.dump(invoice, f, indent=2)

        return invoice

    def _get_monthly_usage(self, user_id: str, start_date: str) -> int:
        """Get total tokens used in current billing period"""
        usage_file = self.storage_path / f"usage_user_{user_id}.jsonl"

        if not usage_file.exists():
            return 0

        total_tokens = 0
        start_dt = datetime.fromisoformat(start_date)

        with open(usage_file) as f:
            for line in f:
                record = json.loads(line)
                record_dt = datetime.fromisoformat(record["timestamp"].replace("Z", "+00:00"))

                if record_dt >= start_dt:
                    total_tokens += record["total_tokens"]

        return total_tokens

    def _get_daily_requests(self, user_id: str, date: str) -> int:
        """Get total tokens used today"""
        usage_file = self.storage_path / f"usage_user_{user_id}.jsonl"

        if not usage_file.exists():
            return 0

        total_tokens = 0

        with open(usage_file) as f:
            for line in f:
                record = json.loads(line)
                record_date = record["timestamp"][:10]

                if record_date == date:
                    total_tokens += record["total_tokens"]

        return total_tokens


# Global singleton instance
_monetization_manager = None


def get_monetization_manager() -> MonetizationManager:
    """Get the global monetization manager instance"""
    global _monetization_manager
    if _monetization_manager is None:
        _monetization_manager = MonetizationManager()
    return _monetization_manager
