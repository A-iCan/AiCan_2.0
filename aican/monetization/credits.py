"""
Credit-Based Pricing System (Microsoft Copilot Studio Pattern)

Implements a transparent, consumption-based pricing model using credits instead
of raw token counts. Makes pricing easier to understand for customers and
provides flexibility for different operation types.

Key Features:
- Credit-based pricing (not raw tokens)
- Multiple pricing tiers with volume discounts
- Pay-as-you-go option
- Freemium tier support
- Usage tracking and quotas

Based on industry best practices from:
- Microsoft Copilot Studio: Credit system with PAYG option
- AWS Bedrock: Consumption-based pricing
- Google Vertex AI: Tiered pricing with volume discounts

Author: AiCan Team
Date: 2025-11-15
License: MIT
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class PricingTier(Enum):
    """Pricing tiers"""
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"
    PAYG = "payg"  # Pay-as-you-go


@dataclass
class TierConfig:
    """Configuration for a pricing tier"""
    name: str
    price_monthly: int  # USD
    credits_included: int
    cost_per_credit: float  # USD
    features: list


class CreditSystem:
    """
    Credit-based pricing like Microsoft Copilot Studio

    Examples:
        # Initialize credit system
        credit_system = CreditSystem()

        # Calculate credits for operation
        credits = credit_system.calculate_credits("code_review", tokens=5000)

        # Check user quota
        can_execute = credit_system.check_quota("user_123", credits_needed=50)

        # Deduct credits
        credit_system.deduct_credits("user_123", credits=50)

        # Get user tier
        tier = credit_system.get_user_tier("user_123")
    """

    # Operation credit costs (base costs)
    OPERATION_CREDITS = {
        "simple_agent_call": 1,        # Basic agent execution
        "code_review": 5,              # Code review analysis
        "deployment": 10,              # Deployment operation
        "multi_agent_workflow": 20,    # Complex multi-agent task
        "story_generation": 3,         # AiCan Studio story
        "image_generation": 5,         # Image creation
        "video_rendering": 15,         # Video creation
        "api_call": 1,                 # Simple API call
        "rag_query": 3,                # RAG retrieval
        "analysis": 5                  # Data analysis
    }

    # Pricing tiers (based on Microsoft Copilot Studio model)
    PRICING_TIERS = {
        PricingTier.FREE: TierConfig(
            name="Free",
            price_monthly=0,
            credits_included=100,
            cost_per_credit=0.0,
            features=["5 stories/month", "Watermarked", "Standard voices"]
        ),
        PricingTier.STARTER: TierConfig(
            name="Starter",
            price_monthly=99,
            credits_included=10000,
            cost_per_credit=0.0099,  # $0.0099/credit
            features=["50 stories/month", "No watermark", "Premium voices", "Email support"]
        ),
        PricingTier.PROFESSIONAL: TierConfig(
            name="Professional",
            price_monthly=499,
            credits_included=62500,
            cost_per_credit=0.008,  # $0.008/credit (20% discount)
            features=["Unlimited stories", "Custom branding", "API access", "Priority support"]
        ),
        PricingTier.ENTERPRISE: TierConfig(
            name="Enterprise",
            price_monthly=1500,
            credits_included=250000,
            cost_per_credit=0.006,  # $0.006/credit (40% discount)
            features=["Unlimited everything", "Custom integrations", "SLA 99.9%", "Dedicated support"]
        ),
        PricingTier.PAYG: TierConfig(
            name="Pay As You Go",
            price_monthly=0,
            credits_included=0,
            cost_per_credit=0.01,  # $0.01/credit
            features=["No commitment", "Pay only for usage", "All features"]
        )
    }

    def __init__(self):
        """Initialize credit system"""
        self.users: Dict[str, Dict[str, Any]] = {}
        self.usage_history: list = []

    def calculate_credits(self, operation: str, tokens: int = 0, **kwargs) -> int:
        """
        Calculate credits for operation

        Args:
            operation: Operation type (e.g., "code_review")
            tokens: Number of tokens used
            **kwargs: Additional parameters

        Returns:
            Number of credits required

        Example:
            >>> credits = system.calculate_credits("code_review", tokens=5000)
            >>> print(f"Credits needed: {credits}")
        """
        # Base credits for operation
        base_credits = self.OPERATION_CREDITS.get(operation, 1)

        # Additional credits based on token count (1 credit per 1K tokens)
        token_credits = tokens // 1000

        # Total credits
        total_credits = base_credits + token_credits

        return max(1, total_credits)  # Minimum 1 credit

    def check_quota(self, user_id: str, credits_needed: int) -> bool:
        """
        Check if user has enough credits

        Args:
            user_id: User identifier
            credits_needed: Credits required for operation

        Returns:
            True if user has sufficient credits

        Example:
            >>> can_proceed = system.check_quota("user_123", 50)
            >>> if not can_proceed:
            ...     print("Insufficient credits")
        """
        user = self._get_or_create_user(user_id)
        current_credits = user["credits"]

        return current_credits >= credits_needed

    def deduct_credits(
        self,
        user_id: str,
        credits: int,
        operation: str = "unknown",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Deduct credits from user account

        Args:
            user_id: User identifier
            credits: Credits to deduct
            operation: Operation type (for tracking)
            metadata: Additional metadata

        Returns:
            Dictionary with transaction details

        Example:
            >>> result = system.deduct_credits("user_123", 50, "code_review")
            >>> print(f"Remaining: {result['remaining_credits']}")
        """
        user = self._get_or_create_user(user_id)

        if user["credits"] < credits:
            return {
                "success": False,
                "error": "Insufficient credits",
                "required": credits,
                "available": user["credits"]
            }

        # Deduct credits
        user["credits"] -= credits
        user["credits_used"] += credits

        # Record transaction
        transaction = {
            "user_id": user_id,
            "credits": credits,
            "operation": operation,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        self.usage_history.append(transaction)

        return {
            "success": True,
            "credits_deducted": credits,
            "remaining_credits": user["credits"],
            "tier": user["tier"]
        }

    def add_credits(self, user_id: str, credits: int, reason: str = "purchase"):
        """
        Add credits to user account

        Args:
            user_id: User identifier
            credits: Credits to add
            reason: Reason for credit addition

        Example:
            >>> system.add_credits("user_123", 10000, "subscription_renewal")
        """
        user = self._get_or_create_user(user_id)
        user["credits"] += credits

        # Record transaction
        self.usage_history.append({
            "user_id": user_id,
            "credits": credits,
            "operation": f"credit_add_{reason}",
            "timestamp": datetime.now().isoformat()
        })

    def get_user_tier(self, user_id: str) -> PricingTier:
        """Get user's current pricing tier"""
        user = self._get_or_create_user(user_id)
        return user["tier"]

    def upgrade_tier(self, user_id: str, new_tier: PricingTier):
        """
        Upgrade user to new tier

        Args:
            user_id: User identifier
            new_tier: New pricing tier

        Example:
            >>> system.upgrade_tier("user_123", PricingTier.PROFESSIONAL)
        """
        user = self._get_or_create_user(user_id)
        tier_config = self.PRICING_TIERS[new_tier]

        # Update tier
        user["tier"] = new_tier

        # Add tier credits
        self.add_credits(user_id, tier_config.credits_included, "tier_upgrade")

    def get_user_status(self, user_id: str) -> Dict[str, Any]:
        """
        Get comprehensive user status

        Args:
            user_id: User identifier

        Returns:
            Dictionary with user status details

        Example:
            >>> status = system.get_user_status("user_123")
            >>> print(f"Credits: {status['credits']}")
            >>> print(f"Tier: {status['tier'].value}")
        """
        user = self._get_or_create_user(user_id)
        tier_config = self.PRICING_TIERS[user["tier"]]

        return {
            "user_id": user_id,
            "tier": user["tier"],
            "tier_name": tier_config.name,
            "credits": user["credits"],
            "credits_used": user["credits_used"],
            "monthly_cost": tier_config.price_monthly,
            "features": tier_config.features
        }

    def _get_or_create_user(self, user_id: str) -> Dict[str, Any]:
        """Get or create user record"""
        if user_id not in self.users:
            # New user starts on FREE tier
            free_tier = self.PRICING_TIERS[PricingTier.FREE]
            self.users[user_id] = {
                "user_id": user_id,
                "tier": PricingTier.FREE,
                "credits": free_tier.credits_included,
                "credits_used": 0,
                "created_at": datetime.now().isoformat()
            }

        return self.users[user_id]

    def get_pricing_table(self) -> Dict[str, Any]:
        """
        Get pricing table for display

        Returns:
            Dictionary with pricing information for all tiers

        Example:
            >>> pricing = system.get_pricing_table()
            >>> for tier, info in pricing.items():
            ...     print(f"{tier}: ${info['price']}/mo, {info['credits']} credits")
        """
        pricing_table = {}

        for tier, config in self.PRICING_TIERS.items():
            pricing_table[tier.value] = {
                "name": config.name,
                "price": config.price_monthly,
                "credits": config.credits_included,
                "cost_per_credit": config.cost_per_credit,
                "features": config.features
            }

        return pricing_table


if __name__ == "__main__":
    # Demo: Credit-based pricing system
    print("=" * 60)
    print("Credit-Based Pricing System Demo (Microsoft Pattern)")
    print("=" * 60)

    # Initialize system
    credit_system = CreditSystem()

    # Demo 1: New user (FREE tier)
    print("\n1. New User (FREE Tier):")
    status = credit_system.get_user_status("user_123")
    print(f"   Tier: {status['tier_name']}")
    print(f"   Credits: {status['credits']}")
    print(f"   Features: {', '.join(status['features'][:2])}")

    # Demo 2: Calculate credits for operation
    print("\n2. Calculate Credits:")
    credits_needed = credit_system.calculate_credits("code_review", tokens=5000)
    print(f"   Code review (5K tokens): {credits_needed} credits")

    # Demo 3: Check quota
    print("\n3. Check Quota:")
    can_proceed = credit_system.check_quota("user_123", credits_needed)
    print(f"   Can execute: {can_proceed}")

    # Demo 4: Deduct credits
    print("\n4. Deduct Credits:")
    result = credit_system.deduct_credits("user_123", credits_needed, "code_review")
    print(f"   Success: {result['success']}")
    print(f"   Remaining: {result['remaining_credits']} credits")

    # Demo 5: Upgrade tier
    print("\n5. Upgrade to PROFESSIONAL:")
    credit_system.upgrade_tier("user_123", PricingTier.PROFESSIONAL)
    status = credit_system.get_user_status("user_123")
    print(f"   New tier: {status['tier_name']}")
    print(f"   Credits: {status['credits']}")
    print(f"   Monthly cost: ${status['monthly_cost']}")

    # Demo 6: Pricing table
    print("\n6. Pricing Table:")
    pricing = credit_system.get_pricing_table()
    for tier_name, info in pricing.items():
        if tier_name != "payg":  # Skip PAYG for brevity
            print(f"   {info['name']}: ${info['price']}/mo → {info['credits']:,} credits")

    print("\n" + "=" * 60)
    print("✅ Credit system demo complete!")
    print("=" * 60)
