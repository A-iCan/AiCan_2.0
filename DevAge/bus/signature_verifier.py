"""
HMAC Signature Verifier - Supply Chain Security
Verify payload signatures to prevent malicious auto-PR attacks.

Algorithm: HMAC-SHA256
Reference: SOP v22 GitHub App + HMAC setup, CG_RELAY_SUMMARY
"""

import hmac
import hashlib
import os
from typing import Optional


class SignatureVerifier:
    """
    HMAC-SHA256 signature verification for auto-PR payloads.

    Security Requirements (per analysis):
    - REQUIRED for directive="auto-pr"
    - Prevents supply chain attacks via malicious payload_pointer
    - Uses BRIDGE_HMAC_SECRET from environment
    """

    def __init__(self, secret: Optional[str] = None):
        """
        Initialize signature verifier.

        Args:
            secret: HMAC secret (defaults to BRIDGE_HMAC_SECRET env var)

        Raises:
            ValueError: If secret not provided and env var not set
        """
        self.secret = secret or os.environ.get("BRIDGE_HMAC_SECRET")
        if not self.secret:
            raise ValueError(
                "HMAC secret required: "
                "set BRIDGE_HMAC_SECRET env var or pass to constructor"
            )

    def compute_signature(self, payload_pointer: str) -> str:
        """
        Compute HMAC-SHA256 signature for payload pointer.

        Args:
            payload_pointer: URL to payload content

        Returns:
            Hex-encoded HMAC-SHA256 signature (64 chars)
        """
        message = payload_pointer.encode("utf-8")
        key = self.secret.encode("utf-8")
        signature = hmac.new(key, message, hashlib.sha256).hexdigest()
        return signature

    def verify_signature(
        self, payload_pointer: str, provided_signature: str
    ) -> bool:
        """
        Verify HMAC-SHA256 signature.

        Args:
            payload_pointer: URL to payload content
            provided_signature: Signature to verify

        Returns:
            True if signature valid, False otherwise
        """
        expected_signature = self.compute_signature(payload_pointer)
        # Use constant-time comparison to prevent timing attacks
        return hmac.compare_digest(expected_signature, provided_signature)

    def verify_or_raise(
        self, payload_pointer: str, provided_signature: str
    ) -> None:
        """
        Verify signature, raise exception if invalid.

        Args:
            payload_pointer: URL to payload content
            provided_signature: Signature to verify

        Raises:
            SecurityError: If signature invalid
        """
        if not self.verify_signature(payload_pointer, provided_signature):
            raise SecurityError(
                f"Invalid HMAC signature for payload: {payload_pointer[:50]}..."
            )


class SecurityError(Exception):
    """Raised when security validation fails."""

    pass


def validate_payload_signature_in_message(message: dict) -> bool:
    """
    Validate HMAC signature in bus message (if required).

    Auto-PR directives MUST have valid signature per security analysis.

    Args:
        message: Bus message dict

    Returns:
        True if signature valid (or not required), False otherwise

    Raises:
        SecurityError: If signature required but missing/invalid
    """
    body = message.get("body", {})
    directive = body.get("directive")
    payload_pointer = body.get("payload_pointer")
    payload_signature = body.get("payload_signature")

    # Auto-PR directives REQUIRE signature
    if directive == "auto-pr":
        if not payload_pointer:
            raise SecurityError("auto-pr directive missing payload_pointer")
        if not payload_signature:
            raise SecurityError("auto-pr directive missing payload_signature")

        verifier = SignatureVerifier()
        verifier.verify_or_raise(payload_pointer, payload_signature)
        return True

    # Other directives: signature optional but validated if present
    if payload_pointer and payload_signature:
        verifier = SignatureVerifier()
        return verifier.verify_signature(payload_pointer, payload_signature)

    return True  # No signature required


# Example usage
if __name__ == "__main__":
    # Set dummy secret for testing
    os.environ["BRIDGE_HMAC_SECRET"] = "test-secret-do-not-use-in-production"

    verifier = SignatureVerifier()

    # Test signature computation
    payload_url = "https://raw.githubusercontent.com/A-iCan/AiCan_2.0/main/patch.diff"
    signature = verifier.compute_signature(payload_url)
    print(f"Computed signature: {signature}")
    print(f"Signature length: {len(signature)} chars (expected: 64)")

    # Test verification
    assert verifier.verify_signature(payload_url, signature), "Signature mismatch!"
    print("✅ Signature verification passed")

    # Test invalid signature
    invalid_sig = "0" * 64
    assert not verifier.verify_signature(payload_url, invalid_sig), "Should fail!"
    print("✅ Invalid signature correctly rejected")

    # Test message validation
    print("\n" + "=" * 50)
    print("Testing message validation...")

    # Valid auto-pr message
    valid_msg = {
        "from": "CG",
        "to": "CC",
        "body": {
            "directive": "auto-pr",
            "payload_pointer": payload_url,
            "payload_signature": signature,
        },
    }
    try:
        validate_payload_signature_in_message(valid_msg)
        print("✅ Valid auto-pr message accepted")
    except SecurityError as e:
        print(f"❌ Unexpected error: {e}")

    # Invalid auto-pr message (missing signature)
    invalid_msg = {
        "from": "CG",
        "to": "CC",
        "body": {
            "directive": "auto-pr",
            "payload_pointer": payload_url,
            # Missing payload_signature
        },
    }
    try:
        validate_payload_signature_in_message(invalid_msg)
        print("❌ Should have raised SecurityError")
    except SecurityError as e:
        print(f"✅ Invalid message correctly rejected: {e}")

    # Non-auto-pr message (signature optional)
    research_msg = {
        "from": "CC",
        "to": "CG",
        "body": {
            "directive": "research",
            "summary": "Research latest monetization strategies",
        },
    }
    try:
        validate_payload_signature_in_message(research_msg)
        print("✅ Non-auto-pr message accepted without signature")
    except SecurityError as e:
        print(f"❌ Unexpected error: {e}")
