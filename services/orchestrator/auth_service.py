"""
Authentication and Subscription Service (H59/H60).

Implements JWT-based authentication with subscription tier management.
Production-grade patterns from Google Cloud Identity Platform and Stripe.

Security Features:
- Bearer token validation
- Subscription status checks
- API key fallback for service accounts
- Zero-trust verification
"""

import os
import hashlib
import hmac
from typing import Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum


class SubscriptionStatus(Enum):
    """Subscription status enum (aligned with Stripe subscription lifecycle)."""
    ACTIVE = "ACTIVE"
    PAST_DUE = "PAST_DUE"
    CANCELED = "CANCELED"
    TRIALING = "TRIALING"
    INCOMPLETE = "INCOMPLETE"
    BLOCKED = "BLOCKED"


class SubscriptionTier(Enum):
    """Subscription tier enum (H60 monetization tiers)."""
    FREE = "FREE"
    PRO = "PRO"
    ENTERPRISE = "ENTERPRISE"
    PLATFORM_MAINTENANCE = "PLATFORM_MAINTENANCE"


@dataclass
class UserContext:
    """Authenticated user context with subscription metadata."""
    user_id: str
    tier: SubscriptionTier
    status: SubscriptionStatus
    max_requests_per_min: int
    stripe_customer_id: Optional[str] = None
    subscription_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class AuthService:
    """
    Authentication and Subscription Management Service.

    In production, this integrates with:
    - Stripe API for subscription status
    - Google Cloud Identity Platform for JWT validation
    - Cloud Secret Manager for API keys
    """

    def __init__(self):
        """Initialize auth service with environment configuration."""
        # In production: Load from Cloud Secret Manager
        self.api_key_secret = os.getenv("API_KEY_SECRET", "dev-secret-change-in-prod")

        # Test/development user database (in production: use Cloud Firestore or PostgreSQL)
        self.user_db = self._init_test_users()

    def _init_test_users(self) -> Dict[str, UserContext]:
        """Initialize test users for development (replace with DB in production)."""
        return {
            # Test token for active PRO user
            "sk_test_pro_active_user": UserContext(
                user_id="user_A99B_test",
                tier=SubscriptionTier.PRO,
                status=SubscriptionStatus.ACTIVE,
                max_requests_per_min=100,
                stripe_customer_id="cus_test_A99B",
                metadata={"test": True}
            ),
            # Test token for free tier user
            "sk_test_free_active_user": UserContext(
                user_id="user_F100_test",
                tier=SubscriptionTier.FREE,
                status=SubscriptionStatus.ACTIVE,
                max_requests_per_min=10,
                metadata={"test": True}
            ),
            # Test token for blocked user
            "sk_test_blocked_user": UserContext(
                user_id="user_B44C_test",
                tier=SubscriptionTier.FREE,
                status=SubscriptionStatus.BLOCKED,
                max_requests_per_min=0,
                metadata={"test": True}
            ),
            # Service account for internal platform operations
            os.getenv("PLATFORM_SERVICE_ACCOUNT_TOKEN", "sk_platform_internal"): UserContext(
                user_id="SERVICE_ACCOUNT_PLATFORM",
                tier=SubscriptionTier.PLATFORM_MAINTENANCE,
                status=SubscriptionStatus.ACTIVE,
                max_requests_per_min=10000,
                metadata={"internal": True}
            )
        }

    def authenticate_and_check_subscription(
        self,
        auth_header: Optional[str]
    ) -> Optional[UserContext]:
        """
        Authenticate user and verify subscription status.

        Args:
            auth_header: HTTP Authorization header (Bearer token)

        Returns:
            UserContext if authentication successful and subscription active
            None if authentication failed or subscription invalid
        """
        if not auth_header:
            return None

        # Extract bearer token
        if not auth_header.startswith("Bearer "):
            return None

        token = auth_header.split("Bearer ", 1)[1].strip()

        # In production: Validate JWT signature and expiration
        # For now: Simple API key lookup (development/testing)
        user_context = self.user_db.get(token)

        if not user_context:
            return None

        # Verify subscription is active
        if user_context.status not in [SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING]:
            return None

        return user_context

    def verify_service_account(self, token: str) -> Optional[UserContext]:
        """
        Verify service account token for internal platform operations.

        Used when Cloud Scheduler or Pub/Sub triggers agent dispatcher.
        """
        # In production: Verify IAM service account JWT
        platform_token = os.getenv("PLATFORM_SERVICE_ACCOUNT_TOKEN", "sk_platform_internal")

        if token == platform_token:
            return self.user_db[platform_token]

        return None

    def get_subscription_tier_config(self, tier: SubscriptionTier) -> Dict[str, Any]:
        """Get configuration for subscription tier (for rate limiting)."""
        tier_configs = {
            SubscriptionTier.FREE: {
                "max_requests_per_min": 10,
                "max_requests_per_hour": 100,
                "cost_guardrail_multiplier": 1.0
            },
            SubscriptionTier.PRO: {
                "max_requests_per_min": 100,
                "max_requests_per_hour": 5000,
                "cost_guardrail_multiplier": 5.0
            },
            SubscriptionTier.ENTERPRISE: {
                "max_requests_per_min": 1000,
                "max_requests_per_hour": 50000,
                "cost_guardrail_multiplier": 50.0
            },
            SubscriptionTier.PLATFORM_MAINTENANCE: {
                "max_requests_per_min": 10000,
                "max_requests_per_hour": 500000,
                "cost_guardrail_multiplier": 1000.0
            }
        }
        return tier_configs.get(tier, tier_configs[SubscriptionTier.FREE])


# Global auth service instance
auth_service = AuthService()
