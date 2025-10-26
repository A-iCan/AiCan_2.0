#!/usr/bin/env python3
"""
HMAC Helper with Timestamp Protection

Provides HMAC signing and verification with nonce/timestamp protection
to prevent replay attacks. Signatures include a timestamp prefix and
verification rejects requests with time skew > 300 seconds.

Environment Variables:
    WEBHOOK_SECRET: Secret key for HMAC signing/verification

Usage:
    from hmac_helper import sign, verify

    # Sign payload
    signature = sign(payload_bytes)
    # Returns: "ts.hexsig" format (e.g., "1698765432.a1b2c3d4...")

    # Verify payload
    is_valid = verify(payload_bytes, signature)
    # Returns: True if valid and within time skew, False otherwise
"""

import hashlib
import hmac
import os
import time
from typing import Optional


def _get_secret() -> bytes:
    """Get webhook secret from environment."""
    secret = os.getenv("WEBHOOK_SECRET")
    if not secret:
        raise ValueError("WEBHOOK_SECRET environment variable not set")
    return secret.encode("utf-8")


def sign(payload_bytes: bytes) -> str:
    """
    Sign payload with HMAC-SHA256 including timestamp prefix.

    Args:
        payload_bytes: Raw payload bytes to sign

    Returns:
        Signature in format "timestamp.hexdigest" (e.g., "1698765432.a1b2c3d4...")

    Raises:
        ValueError: If WEBHOOK_SECRET is not set
    """
    secret = _get_secret()
    timestamp = int(time.time())

    # Create message with timestamp prefix
    message = f"{timestamp}.".encode("utf-8") + payload_bytes

    # Generate HMAC signature
    signature_bytes = hmac.new(secret, message, hashlib.sha256).digest()
    hex_signature = signature_bytes.hex()

    return f"{timestamp}.{hex_signature}"


def verify(payload_bytes: bytes, signature: str, max_skew_seconds: int = 300) -> bool:
    """
    Verify HMAC signature with timestamp skew validation.

    Args:
        payload_bytes: Raw payload bytes to verify
        signature: Signature in format "timestamp.hexdigest"
        max_skew_seconds: Maximum allowed time skew in seconds (default: 300)

    Returns:
        True if signature is valid and within time skew, False otherwise
    """
    try:
        secret = _get_secret()

        # Parse signature format: "timestamp.hexdigest"
        parts = signature.split(".", 1)
        if len(parts) != 2:
            return False

        timestamp_str, received_signature = parts

        # Validate timestamp format
        try:
            timestamp = int(timestamp_str)
        except ValueError:
            return False

        # Check time skew (prevent replay attacks)
        current_time = int(time.time())
        time_diff = abs(current_time - timestamp)

        if time_diff > max_skew_seconds:
            return False

        # Reconstruct message with timestamp prefix
        message = f"{timestamp}.".encode("utf-8") + payload_bytes

        # Compute expected signature
        expected_signature_bytes = hmac.new(secret, message, hashlib.sha256).digest()
        expected_signature = expected_signature_bytes.hex()

        # Constant-time comparison to prevent timing attacks
        return hmac.compare_digest(expected_signature, received_signature)

    except (ValueError, AttributeError):
        return False


if __name__ == "__main__":
    # Example usage
    import sys

    if len(sys.argv) < 2:
        print("Usage: hmac_helper.py <command> [args...]")
        print("Commands:")
        print("  sign <payload>     - Sign a payload string")
        print("  verify <payload> <signature> - Verify a signature")
        sys.exit(1)

    command = sys.argv[1]

    if command == "sign":
        if len(sys.argv) < 3:
            print("Error: Missing payload argument")
            sys.exit(1)
        payload = sys.argv[2].encode("utf-8")
        signature = sign(payload)
        print(f"Signature: {signature}")

    elif command == "verify":
        if len(sys.argv) < 4:
            print("Error: Missing payload or signature argument")
            sys.exit(1)
        payload = sys.argv[2].encode("utf-8")
        signature = sys.argv[3]
        is_valid = verify(payload, signature)
        print(f"Valid: {is_valid}")
        sys.exit(0 if is_valid else 1)

    else:
        print(f"Error: Unknown command '{command}'")
        sys.exit(1)
