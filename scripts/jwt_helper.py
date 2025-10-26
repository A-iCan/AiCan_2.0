#!/usr/bin/env python3
"""JWT token helper for server-to-server authentication.

This module provides functions to create and verify JWT tokens for the
server-to-server lane of the Trust Bridge architecture.

Security Notes:
- Uses RS256 (RSA with SHA-256) for asymmetric signing
- Requires ORCHESTRATOR_PRIVATE_KEY environment variable
- Tokens are short-lived (default 3600 seconds)
- Never log or expose private keys

Dependencies:
    pip install PyJWT

Usage:
    import jwt_helper
    
    # Create a JWT token
    token = jwt_helper.create_jwt({'agent_id': 'claude', 'role': 'coder'})
    
    # Verify a JWT token
    payload = jwt_helper.verify_jwt(token)
    if payload:
        print(f"Valid token for agent: {payload['agent_id']}")
"""

import os
import time
from typing import Dict, Optional, Any

try:
    import jwt
except ImportError:
    raise ImportError(
        'PyJWT is required for JWT helpers. Install with: pip install PyJWT'
    )


def _get_private_key() -> str:
    """Get private key from environment variable.
    
    Returns:
        str: The private key for JWT signing.
        
    Raises:
        ValueError: If ORCHESTRATOR_PRIVATE_KEY is not set.
    """
    private_key = os.environ.get('ORCHESTRATOR_PRIVATE_KEY')
    if not private_key:
        raise ValueError(
            'ORCHESTRATOR_PRIVATE_KEY environment variable not set. '
            'Configure this secret before using JWT helpers.'
        )
    return private_key


def create_jwt(
    payload: Dict[str, Any],
    exp_seconds: int = 3600,
    algorithm: str = 'RS256'
) -> str:
    """Create a JWT token with the given payload.
    
    Args:
        payload: Dictionary of claims to include in the token.
        exp_seconds: Token expiration time in seconds (default: 3600 = 1 hour).
        algorithm: JWT signing algorithm (default: RS256).
        
    Returns:
        str: Encoded JWT token.
        
    Raises:
        ValueError: If ORCHESTRATOR_PRIVATE_KEY is not configured.
        jwt.exceptions.PyJWTError: If token creation fails.
        
    Example:
        >>> token = create_jwt({'agent_id': 'github_copilot', 'role': 'orchestrator'})
        >>> print(token[:50])
        'eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJhZ2VudF9pZC...'
    """
    private_key = _get_private_key()
    
    # Add standard claims
    now = int(time.time())
    full_payload = {
        'iat': now,  # Issued at
        'exp': now + exp_seconds,  # Expiration
        'nbf': now,  # Not before
        **payload  # User-provided claims
    }
    
    # Create and sign the token
    token = jwt.encode(full_payload, private_key, algorithm=algorithm)
    
    return token


def verify_jwt(
    token: str,
    algorithm: str = 'RS256',
    verify_exp: bool = True
) -> Optional[Dict[str, Any]]:
    """Verify and decode a JWT token.
    
    Args:
        token: The JWT token to verify.
        algorithm: Expected signing algorithm (default: RS256).
        verify_exp: Whether to verify token expiration (default: True).
        
    Returns:
        dict: Decoded payload if valid, None if invalid.
        
    Example:
        >>> token = create_jwt({'agent_id': 'cursor'})
        >>> payload = verify_jwt(token)
        >>> payload['agent_id']
        'cursor'
    """
    try:
        private_key = _get_private_key()
        
        # For RS256, we need the public key to verify
        # In this simplified version, we assume the same key for demo
        # In production, use separate public key for verification
        payload = jwt.decode(
            token,
            private_key,
            algorithms=[algorithm],
            options={'verify_exp': verify_exp}
        )
        
        return payload
        
    except jwt.ExpiredSignatureError:
        # Token has expired
        return None
    except jwt.InvalidTokenError:
        # Token is invalid (signature mismatch, malformed, etc.)
        return None
    except (ValueError, TypeError):
        # Configuration or type errors
        return None


def decode_jwt_unverified(token: str) -> Optional[Dict[str, Any]]:
    """Decode a JWT token without verification (for debugging only).
    
    WARNING: This function does NOT verify the token signature.
    Use only for debugging or inspecting token contents.
    NEVER use for authentication/authorization decisions.
    
    Args:
        token: The JWT token to decode.
        
    Returns:
        dict: Decoded payload, or None if token is malformed.
        
    Example:
        >>> token = 'eyJhbGci...'
        >>> payload = decode_jwt_unverified(token)
        >>> print(payload)
        {'agent_id': 'claude', 'role': 'coder', ...}
    """
    try:
        # Decode without verification
        payload = jwt.decode(token, options={'verify_signature': False})
        return payload
    except jwt.InvalidTokenError:
        return None


if __name__ == '__main__':
    # Example usage and self-test
    import json
    
    # Check if private key is configured
    current_key = os.environ.get('ORCHESTRATOR_PRIVATE_KEY')
    if not current_key:
        print('Warning: ORCHESTRATOR_PRIVATE_KEY not set.')
        print('For testing, generating a temporary key (HS256 for simplicity)...')
        
        # Use HS256 for testing (symmetric key)
        os.environ['ORCHESTRATOR_PRIVATE_KEY'] = 'test-secret-key-do-not-use-in-production'
        ALGORITHM = 'HS256'
    elif current_key.startswith('-----BEGIN'):
        # Looks like a PEM key, use RS256
        print('Using RS256 algorithm with provided PEM key.')
        ALGORITHM = 'RS256'
    else:
        # Simple string key, use HS256
        print('Using HS256 algorithm with provided symmetric key.')
        ALGORITHM = 'HS256'
    
    # Example payload
    test_payload = {
        'agent_id': 'github_copilot',
        'role': 'orchestrator',
        'permissions': ['read', 'write', 'execute']
    }
    
    # Create a JWT token
    print(f'Creating JWT with payload: {json.dumps(test_payload, indent=2)}')
    token = create_jwt(test_payload, exp_seconds=60, algorithm=ALGORITHM)
    print(f'\nGenerated token (first 80 chars): {token[:80]}...')
    
    # Decode without verification (for inspection)
    decoded_unverified = decode_jwt_unverified(token)
    print(f'\nDecoded payload (unverified): {json.dumps(decoded_unverified, indent=2)}')
    
    # Verify the token
    verified_payload = verify_jwt(token, algorithm=ALGORITHM)
    if verified_payload:
        print(f'\n✓ Token verified successfully!')
        print(f'Agent ID: {verified_payload.get("agent_id")}')
        print(f'Role: {verified_payload.get("role")}')
        print(f'Expires at: {verified_payload.get("exp")} (timestamp)')
    else:
        print('\n✗ Token verification failed!')
    
    # Test invalid token
    print('\n--- Testing invalid token ---')
    invalid = verify_jwt('invalid.token.here', algorithm=ALGORITHM)
    print(f'Invalid token result: {invalid} (should be None)')
    
    # Test expired token (0 second expiration)
    print('\n--- Testing expired token ---')
    expired_token = create_jwt({'test': 'expired'}, exp_seconds=0, algorithm=ALGORITHM)
    time.sleep(1)  # Wait for expiration
    expired = verify_jwt(expired_token, algorithm=ALGORITHM)
    print(f'Expired token result: {expired} (should be None)')
