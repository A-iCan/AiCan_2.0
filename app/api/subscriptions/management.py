"""
Subscription Management System

Handles subscription lifecycle:
- Creating subscriptions with pricing tiers
- Upgrading/downgrading between tiers
- Cancelling subscriptions
- Tracking usage per tier
- Enforcing quota limits based on subscription tier
"""

import os
import logging
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from enum import Enum
from dataclasses import dataclass, asdict

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SubscriptionTier(Enum):
    """Available subscription tiers."""

    FREE = "free"
    BASIC = "basic"
    PRO = "pro"
    ENTERPRISE = "enterprise"


@dataclass
class TierQuota:
    """Quota limits for each subscription tier."""

    name: str
    monthly_api_calls: int
    concurrent_tasks: int
    support_level: str  # basic, priority, dedicated
    features: List[str]
    price_monthly: float


class PricingTiers:
    """Define pricing and quotas for each subscription tier."""

    TIERS: Dict[str, TierQuota] = {
        SubscriptionTier.FREE.value: TierQuota(
            name="Free",
            monthly_api_calls=100,
            concurrent_tasks=1,
            support_level="community",
            features=[
                "Basic webhook processing",
                "Community support",
            ],
            price_monthly=0.0,
        ),
        SubscriptionTier.BASIC.value: TierQuota(
            name="Basic",
            monthly_api_calls=1000,
            concurrent_tasks=5,
            support_level="basic",
            features=[
                "Webhook processing",
                "Basic support",
                "Email notifications",
                "API access",
            ],
            price_monthly=29.0,
        ),
        SubscriptionTier.PRO.value: TierQuota(
            name="Professional",
            monthly_api_calls=10000,
            concurrent_tasks=20,
            support_level="priority",
            features=[
                "Webhook processing",
                "Priority support",
                "Email notifications",
                "API access",
                "Custom integrations",
                "Advanced analytics",
            ],
            price_monthly=99.0,
        ),
        SubscriptionTier.ENTERPRISE.value: TierQuota(
            name="Enterprise",
            monthly_api_calls=100000,
            concurrent_tasks=100,
            support_level="dedicated",
            features=[
                "Unlimited webhook processing",
                "Dedicated support",
                "Email notifications",
                "API access",
                "Custom integrations",
                "Advanced analytics",
                "SLA guarantee",
                "Custom features",
            ],
            price_monthly=999.0,
        ),
    }

    @classmethod
    def get_tier(cls, tier_name: str) -> Optional[TierQuota]:
        """Get pricing/quota info for a tier."""
        return cls.TIERS.get(tier_name)

    @classmethod
    def list_tiers(cls) -> List[Dict]:
        """List all available tiers with details."""
        return [
            {
                **asdict(quota),
                "tier": tier_name,
            }
            for tier_name, quota in cls.TIERS.items()
        ]


class Subscription:
    """Represents a customer subscription."""

    def __init__(
        self,
        customer_id: str,
        email: str,
        tier: str = SubscriptionTier.FREE.value,
    ):
        """
        Initialize subscription.

        Args:
            customer_id: Unique customer identifier
            email: Customer email address
            tier: Subscription tier (default: free)
        """
        self.customer_id = customer_id
        self.email = email
        self.tier = tier
        self.status = "active"
        self.created_at = datetime.utcnow()
        self.current_period_start = datetime.utcnow()
        self.current_period_end = datetime.utcnow() + timedelta(days=30)
        self.usage = {
            "api_calls": 0,
            "concurrent_tasks": 0,
        }
        self.last_updated = datetime.utcnow()
        # Thread-safe lock for atomic quota operations
        self._quota_lock = threading.RLock()

    def get_quota(self) -> TierQuota:
        """Get quota limits for current tier."""
        quota = PricingTiers.get_tier(self.tier)
        if not quota:
            logger.warning(f"Unknown tier: {self.tier}, defaulting to free")
            quota = PricingTiers.get_tier(SubscriptionTier.FREE.value)
        return quota

    def check_quota(self, resource_type: str, amount: int = 1) -> bool:
        """
        Check if usage is within quota limits.

        Args:
            resource_type: Type of resource (api_calls, concurrent_tasks)
            amount: Amount to check

        Returns:
            True if within quota, False if would exceed
        """
        quota = self.get_quota()

        if resource_type == "api_calls":
            available = (
                quota.monthly_api_calls
                - self.usage.get("api_calls", 0)
            )
            return available >= amount

        elif resource_type == "concurrent_tasks":
            available = (
                quota.concurrent_tasks
                - self.usage.get("concurrent_tasks", 0)
            )
            return available >= amount

        return False

    def use_quota(self, resource_type: str, amount: int = 1) -> bool:
        """
        Deduct quota usage atomically (thread-safe).

        This operation is atomic to prevent race conditions in concurrent
        environments. The check and increment happen together under lock.

        Args:
            resource_type: Type of resource
            amount: Amount to deduct

        Returns:
            True if successful, False if would exceed quota
        """
        with self._quota_lock:
            # Check quota while holding lock to prevent concurrent access
            if not self.check_quota(resource_type, amount):
                logger.warning(
                    f"Quota exceeded for {self.customer_id}: {resource_type}"
                )
                return False

            # Increment usage while still holding lock
            self.usage[resource_type] = self.usage.get(resource_type, 0) + amount
            self.last_updated = datetime.utcnow()
            logger.info(
                f"Used {amount} {resource_type} for {self.customer_id} "
                f"(tier: {self.tier})"
            )
            return True

    def reset_monthly_usage(self):
        """Reset usage counters for new billing period."""
        self.usage = {
            "api_calls": 0,
            "concurrent_tasks": 0,
        }
        self.current_period_start = datetime.utcnow()
        self.current_period_end = datetime.utcnow() + timedelta(days=30)
        logger.info(f"Reset monthly usage for {self.customer_id}")

    def upgrade_tier(self, new_tier: str) -> bool:
        """
        Upgrade subscription to higher tier.

        Args:
            new_tier: Target tier name

        Returns:
            True if upgrade successful, False if invalid tier
        """
        if new_tier not in PricingTiers.TIERS:
            logger.error(f"Invalid tier: {new_tier}")
            return False

        old_tier = self.tier
        self.tier = new_tier
        self.last_updated = datetime.utcnow()

        logger.info(f"Upgraded {self.customer_id} from {old_tier} to {new_tier}")
        return True

    def downgrade_tier(self, new_tier: str) -> bool:
        """
        Downgrade subscription to lower tier.

        Args:
            new_tier: Target tier name

        Returns:
            True if downgrade successful, False if invalid tier
        """
        if new_tier not in PricingTiers.TIERS:
            logger.error(f"Invalid tier: {new_tier}")
            return False

        old_tier = self.tier

        # Reset usage on downgrade to prevent overage confusion
        self.reset_monthly_usage()
        self.tier = new_tier
        self.last_updated = datetime.utcnow()

        logger.info(
            f"Downgraded {self.customer_id} from {old_tier} to {new_tier}"
        )
        return True

    def cancel(self) -> bool:
        """
        Cancel subscription.

        Returns:
            True if cancellation successful
        """
        self.status = "cancelled"
        self.last_updated = datetime.utcnow()
        logger.info(f"Cancelled subscription for {self.customer_id}")
        return True

    def pause(self) -> bool:
        """
        Pause subscription (keeps data, no charges).

        Returns:
            True if pause successful
        """
        self.status = "paused"
        self.last_updated = datetime.utcnow()
        logger.info(f"Paused subscription for {self.customer_id}")
        return True

    def resume(self) -> bool:
        """
        Resume paused subscription.

        Returns:
            True if resume successful
        """
        if self.status != "paused":
            logger.error(f"Cannot resume non-paused subscription: {self.customer_id}")
            return False

        self.status = "active"
        self.last_updated = datetime.utcnow()
        logger.info(f"Resumed subscription for {self.customer_id}")
        return True

    def to_dict(self) -> Dict:
        """Convert subscription to dictionary."""
        quota = self.get_quota()
        return {
            "customer_id": self.customer_id,
            "email": self.email,
            "tier": self.tier,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "current_period_start": self.current_period_start.isoformat(),
            "current_period_end": self.current_period_end.isoformat(),
            "usage": self.usage,
            "quota": asdict(quota),
            "last_updated": self.last_updated.isoformat(),
        }


class SubscriptionManager:
    """Manage customer subscriptions."""

    def __init__(self):
        """Initialize subscription manager."""
        self.subscriptions: Dict[str, Subscription] = {}
        logger.info("SubscriptionManager initialized")

    def create_subscription(
        self,
        customer_id: str,
        email: str,
        tier: str = SubscriptionTier.BASIC.value,
    ) -> Subscription:
        """
        Create new subscription for customer.

        Args:
            customer_id: Unique customer ID
            email: Customer email
            tier: Starting subscription tier

        Returns:
            Created subscription object
        """
        if customer_id in self.subscriptions:
            logger.warning(f"Subscription already exists: {customer_id}")
            return self.subscriptions[customer_id]

        subscription = Subscription(customer_id, email, tier)
        self.subscriptions[customer_id] = subscription

        logger.info(f"Created subscription for {customer_id} (tier: {tier})")
        return subscription

    def get_subscription(self, customer_id: str) -> Optional[Subscription]:
        """Get subscription by customer ID."""
        return self.subscriptions.get(customer_id)

    def check_quota(
        self,
        customer_id: str,
        resource_type: str,
        amount: int = 1,
    ) -> bool:
        """
        Check if customer has quota available.

        Args:
            customer_id: Customer ID
            resource_type: Type of resource
            amount: Amount needed

        Returns:
            True if quota available, False otherwise
        """
        subscription = self.get_subscription(customer_id)
        if not subscription:
            logger.error(f"Subscription not found: {customer_id}")
            return False

        if subscription.status != "active":
            logger.warning(
                f"Cannot use quota for inactive subscription: {customer_id}"
            )
            return False

        return subscription.check_quota(resource_type, amount)

    def use_quota(
        self,
        customer_id: str,
        resource_type: str,
        amount: int = 1,
    ) -> bool:
        """Use quota for customer."""
        subscription = self.get_subscription(customer_id)
        if not subscription:
            logger.error(f"Subscription not found: {customer_id}")
            return False

        return subscription.use_quota(resource_type, amount)

    def list_subscriptions(self) -> List[Dict]:
        """List all subscriptions."""
        return [sub.to_dict() for sub in self.subscriptions.values()]

    def get_stats(self) -> Dict:
        """Get subscription statistics."""
        tiers = {}
        for subscription in self.subscriptions.values():
            tier = subscription.tier
            tiers[tier] = tiers.get(tier, 0) + 1

        return {
            "total_subscriptions": len(self.subscriptions),
            "subscriptions_by_tier": tiers,
            "active_subscriptions": sum(
                1
                for sub in self.subscriptions.values()
                if sub.status == "active"
            ),
        }


# Global manager instance
manager = SubscriptionManager()
