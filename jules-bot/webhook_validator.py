"""
GitHub Webhook Signature Validator
Implements HMAC-SHA256 validation for secure webhook processing
"""

import hmac
import hashlib
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class WebhookValidator:
    """Validates GitHub webhook signatures using HMAC-SHA256"""

    def __init__(self, secret: str):
        """
        Initialize validator with webhook secret

        Args:
            secret: Webhook secret configured in GitHub
        """
        self.secret = secret.encode('utf-8')

    def validate_signature(
        self,
        payload: bytes,
        signature_header: Optional[str]
    ) -> bool:
        """
        Validate GitHub webhook signature

        Args:
            payload: Raw request body as bytes
            signature_header: Value of X-Hub-Signature-256 header

        Returns:
            True if signature is valid, False otherwise

        Security:
            - Uses HMAC-SHA256 for cryptographic validation
            - Constant-time comparison to prevent timing attacks
            - Rejects missing or malformed signatures
        """
        if not signature_header:
            logger.warning("Missing X-Hub-Signature-256 header")
            return False

        # GitHub format: "sha256=<signature>"
        if not signature_header.startswith('sha256='):
            logger.warning("Invalid signature format (expected sha256=...)")
            return False

        received_signature = signature_header[7:]  # Remove "sha256=" prefix

        # Compute expected signature
        expected_signature = hmac.new(
            self.secret,
            payload,
            hashlib.sha256
        ).hexdigest()

        # Constant-time comparison to prevent timing attacks
        is_valid = hmac.compare_digest(expected_signature, received_signature)

        if not is_valid:
            logger.warning("Webhook signature validation failed")
            logger.debug(f"Expected: {expected_signature[:10]}...")
            logger.debug(f"Received: {received_signature[:10]}...")

        return is_valid

    def validate_request(
        self,
        body: bytes,
        headers: dict
    ) -> tuple[bool, str]:
        """
        Validate webhook request with detailed error messages

        Args:
            body: Request body as bytes
            headers: Request headers dict

        Returns:
            Tuple of (is_valid: bool, message: str)
        """
        # Check for signature header
        signature = headers.get('X-Hub-Signature-256') or headers.get('x-hub-signature-256')
        if not signature:
            return False, "Missing X-Hub-Signature-256 header"

        # Validate signature
        if not self.validate_signature(body, signature):
            return False, "Invalid webhook signature"

        # Validate event type
        event_type = headers.get('X-GitHub-Event') or headers.get('x-github-event')
        if not event_type:
            return False, "Missing X-GitHub-Event header"

        logger.info(f"✅ Webhook validated: event={event_type}")
        return True, "Valid"


def create_test_signature(payload: bytes, secret: str) -> str:
    """
    Create test signature for unit testing

    Args:
        payload: Webhook payload as bytes
        secret: Webhook secret

    Returns:
        Signature in GitHub format: "sha256=<hex>"
    """
    signature = hmac.new(
        secret.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()
    return f"sha256={signature}"
