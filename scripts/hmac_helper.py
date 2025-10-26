#!/usr/bin/env python3
"""HMAC signature helper for browser-originated requests.

This module provides functions to sign and verify HMAC-SHA256 signatures
for the browser ingestion lane of the Trust Bridge architecture.

Security Notes:
- Uses HMAC-SHA256 for message authentication
- Constant-time comparison to prevent timing attacks
- Requires BRIDGE_HMAC_SECRET environment variable
- Never log or expose the secret key

Usage:
    import hmac_helper
    
    # Sign a payload
    signature = hmac_helper.sign(payload_bytes)
    
    # Verify a signature
    is_valid = hmac_helper.verify(payload_bytes, signature)
"""

import hashlib
import hmac
import os
from typing import Union


def _get_secret() -> bytes:
    """Get HMAC secret from environment variable.
    
    Returns:
        bytes: The HMAC secret key.
        
    Raises:
        ValueError: If BRIDGE_HMAC_SECRET is not set.
    """
    secret = os.environ.get('BRIDGE_HMAC_SECRET')
    if not secret:
        raise ValueError(
            'BRIDGE_HMAC_SECRET environment variable not set. '
            'Configure this secret before using HMAC helpers.'
        )
    return secret.encode('utf-8')


def sign(payload: Union[str, bytes]) -> str:
    """Generate HMAC-SHA256 signature for a payload.
    
    Args:
        payload: The data to sign (string or bytes).
        
    Returns:
        str: Hexadecimal representation of the HMAC signature.
        
    Raises:
        ValueError: If BRIDGE_HMAC_SECRET is not configured.
        
    Example:
        >>> signature = sign('{"action": "ping", "timestamp": 1234567890}')
        >>> print(signature)
        'a1b2c3d4e5f6...'
    """
    secret = _get_secret()
    
    # Convert string to bytes if needed
    if isinstance(payload, str):
        payload = payload.encode('utf-8')
    
    # Generate HMAC-SHA256 signature
    signature = hmac.new(secret, payload, hashlib.sha256)
    
    # Return hex-encoded signature
    return signature.hexdigest()


def verify(payload: Union[str, bytes], signature: str) -> bool:
    """Verify HMAC-SHA256 signature for a payload.
    
    Uses constant-time comparison to prevent timing attacks.
    
    Args:
        payload: The original data that was signed.
        signature: The hexadecimal HMAC signature to verify.
        
    Returns:
        bool: True if signature is valid, False otherwise.
        
    Example:
        >>> payload = '{"action": "ping"}'
        >>> sig = sign(payload)
        >>> verify(payload, sig)
        True
        >>> verify(payload, 'invalid_signature')
        False
    """
    try:
        secret = _get_secret()
        
        # Convert string to bytes if needed
        if isinstance(payload, str):
            payload = payload.encode('utf-8')
        
        # Compute expected signature
        expected = hmac.new(secret, payload, hashlib.sha256)
        expected_hex = expected.hexdigest()
        
        # Constant-time comparison to prevent timing attacks
        return hmac.compare_digest(expected_hex, signature)
        
    except (ValueError, TypeError):
        # Return False for any configuration or type errors
        # Log these errors in production for debugging
        return False


if __name__ == '__main__':
    # Example usage and self-test
    import json
    
    # Check if secret is configured
    if not os.environ.get('BRIDGE_HMAC_SECRET'):
        print('Warning: BRIDGE_HMAC_SECRET not set. Using test secret.')
        os.environ['BRIDGE_HMAC_SECRET'] = 'test-secret-do-not-use-in-production'
    
    # Example payload
    test_payload = json.dumps({
        'action': 'agent_message',
        'timestamp': 1698765432,
        'source': 'browser_extension'
    })
    
    # Sign the payload
    signature = sign(test_payload)
    print(f'Payload: {test_payload}')
    print(f'Signature: {signature}')
    
    # Verify the signature
    is_valid = verify(test_payload, signature)
    print(f'Signature valid: {is_valid}')
    
    # Test invalid signature
    is_invalid = verify(test_payload, 'invalid_signature_12345')
    print(f'Invalid signature detected: {not is_invalid}')
    
    # Test modified payload
    modified_payload = test_payload.replace('browser', 'malicious')
    is_tampered = verify(modified_payload, signature)
    print(f'Tampered payload detected: {not is_tampered}')
