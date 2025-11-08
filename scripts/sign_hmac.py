#!/usr/bin/env python3
"""
HMAC Signature Generator for repository_dispatch
Generates HMAC-SHA256 signature for Coordination Pattern Protocol messages
"""

import hmac
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

def generate_hmac_signature(payload: dict, secret: str) -> str:
    """
    Generate HMAC-SHA256 signature for payload.
    
    Args:
        payload: Dictionary containing message fields (without signature)
        secret: HMAC secret key (RELAY_HMAC_SECRET)
    
    Returns:
        Hex-encoded signature string in format "sha256=<hex>"
    """
    # Remove signature if present for canonical payload
    canonical_payload = {k: v for k, v in payload.items() if k != "signature"}
    
    # Sort keys for canonical JSON
    canonical_json = json.dumps(canonical_payload, sort_keys=True, separators=(',', ':'))
    
    # Compute HMAC-SHA256
    signature_bytes = hmac.new(
        secret.encode('utf-8'),
        canonical_json.encode('utf-8'),
        hashlib.sha256
    ).digest()
    
    # Encode as hex
    signature_hex = signature_bytes.hex()
    
    return f"sha256={signature_hex}"

def sign_payload(payload: dict, secret: str) -> dict:
    """
    Add HMAC signature to payload.
    
    Args:
        payload: Dictionary containing message fields
        secret: HMAC secret key
    
    Returns:
        Payload with signature field added
    """
    signed_payload = payload.copy()
    signed_payload["signature"] = generate_hmac_signature(payload, secret)
    return signed_payload

def main():
    """CLI interface for signing payloads"""
    if len(sys.argv) < 2:
        print("Usage: python3 sign_hmac.py <payload_json> [secret]")
        print("\nExample:")
        print('  python3 sign_hmac.py \'{"action":"test","correlation_id":"test-001"}\'')
        sys.exit(1)
    
    # Parse payload JSON
    try:
        payload = json.loads(sys.argv[1])
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON payload: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Get secret from environment or argument
    secret = os.environ.get("RELAY_HMAC_SECRET")
    if len(sys.argv) >= 3:
        secret = sys.argv[2]
    
    if not secret:
        print("Error: RELAY_HMAC_SECRET not found in environment or arguments", file=sys.stderr)
        sys.exit(1)
    
    # Generate signature
    signature = generate_hmac_signature(payload, secret)
    
    # Add signature to payload
    signed_payload = sign_payload(payload, secret)
    
    # Output signed payload as JSON
    print(json.dumps(signed_payload, indent=2))

if __name__ == "__main__":
    main()

