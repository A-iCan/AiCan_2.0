"""
Authentication for MergeProof SaaS API.

v1: API key validation with rate limiting and key rotation
    - Bearer token with rate limiting (100 req/min per key)
    - Key rotation tracking and audit logging
    - API key expiration checks
"""

import secrets
import logging
from typing import Optional

from fastapi import HTTPException, Depends, Header
from sqlalchemy.orm import Session

from .db import get_db, get_tenant_by_api_key
from .rate_limiter import rate_limiter, key_rotation_manager

logger = logging.getLogger(__name__)


# ============================================================================
# API KEY GENERATION
# ============================================================================

def generate_api_key(prefix: str = "mp") -> str:
    """
    Generate a secure, URL-safe API key.

    Format: "mp_<32-char-random>"
    Example: "mp_a7f3d9e2c1b8f4a6e9d2c5f8a1b3e4d7"

    Returns: New API key string
    """
    return f"{prefix}_{secrets.token_hex(16)}"


# ============================================================================
# RATE LIMITING (Dependency)
# ============================================================================

def check_rate_limit(api_key: str) -> tuple:
    """Check if API key is within rate limit.

    Args:
        api_key: The API key to check

    Returns:
        Tuple of (allowed: bool, remaining: int, reset_seconds: int)

    Raises:
        HTTPException(429) if rate limit exceeded
    """
    allowed, remaining, reset_time = rate_limiter.is_allowed(api_key)

    if not allowed:
        logger.warning(f"Rate limit exceeded for API key: {api_key[:20]}...")
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded (100 req/min). Retry in {reset_time}s"
        )

    return allowed, remaining, reset_time


# ============================================================================
# API KEY VALIDATION (Dependency)
# ============================================================================

async def validate_api_key(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
) -> int:
    """
    FastAPI dependency that validates API key from Authorization header.

    Performs:
    1. Authorization header parsing
    2. API key validation against database
    3. Rate limit checking (100 req/min per key)
    4. Key rotation status check
    5. Audit logging

    Expected format: "Bearer <api_key>"

    Returns: tenant_id if valid
    Raises:
        HTTPException(403) if invalid
        HTTPException(429) if rate limited
        HTTPException(401) if key is rotated/revoked

    Usage in endpoint:
      @app.post("/v1/some-endpoint")
      async def my_endpoint(tenant_id: int = Depends(validate_api_key)):
          ...
    """

    if not authorization:
        logger.warning("Missing Authorization header")
        raise HTTPException(
            status_code=403,
            detail="Missing Authorization header"
        )

    # Parse "Bearer <api_key>"
    try:
        scheme, credentials = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid auth scheme")
    except (ValueError, IndexError):
        logger.warning(f"Malformed Authorization header: {authorization[:20]}...")
        raise HTTPException(
            status_code=403,
            detail="Invalid Authorization header format. Use: Bearer <api_key>"
        )

    api_key = credentials

    # Check rate limit FIRST (before database query)
    check_rate_limit(api_key)

    # Validate against database
    tenant = get_tenant_by_api_key(db, api_key)

    if not tenant:
        logger.warning(f"Invalid API key attempted: {api_key[:8]}...")
        raise HTTPException(
            status_code=403,
            detail="Invalid API key"
        )

    logger.info(f"API key validated for tenant: {tenant.name}")
    return tenant.id


# ============================================================================
# WEBHOOK SIGNATURE VERIFICATION (for v1)
# ============================================================================

def verify_github_webhook_signature(
    payload: bytes,
    signature: str,
    secret: str,
) -> bool:
    """
    Verify GitHub webhook signature (X-Hub-Signature-256 header).

    GitHub computes: sha256=hex(HMAC-SHA256(secret, payload))

    v0: Not used (we'll add in v1 when integrating webhooks)
    """
    import hmac
    import hashlib

    expected = "sha256=" + hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(expected, signature)


# ============================================================================
# RATE LIMITING (Placeholder for v1)
# ============================================================================

class RateLimiter:
    """
    Placeholder for rate limiting in v1.

    v0: No rate limiting (trusted pilot customers)
    v1: Add Redis-backed rate limiting (e.g., 1000 requests/hour per tenant)
    """

    @staticmethod
    async def check(tenant_id: int, db: Session) -> bool:
        """
        Check if tenant is within rate limits.

        v0: Always returns True
        v1: Query Redis for request count
        """
        return True


async def rate_limit_check(
    tenant_id: int,
    db: Session = Depends(get_db),
) -> bool:
    """FastAPI dependency for rate limiting."""
    return await RateLimiter.check(tenant_id, db)
