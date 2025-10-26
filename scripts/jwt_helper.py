#!/usr/bin/env python3
"""
JWT Helper with Enhanced Verification

Provides JWT creation and verification using PyJWT library with
support for RSA keys and standard claims validation (exp, iss, aud).

Environment Variables:
    ORCHESTRATOR_PRIVATE_KEY: RSA private key (PEM format) for signing
    ORCHESTRATOR_PUBLIC_KEY: RSA public key (PEM format) for verification
    JWT_ISSUER: Expected issuer claim (optional)
    JWT_AUDIENCE: Expected audience claim (optional)

Usage:
    from jwt_helper import create_jwt, verify_jwt

    # Create JWT
    token = create_jwt({'user_id': '123'}, exp_seconds=3600)

    # Verify JWT
    payload = verify_jwt(token)
    if payload:
        print(f"Valid token for user: {payload['user_id']}")
"""

import os
import time
from typing import Any, Dict, Optional

try:
    import jwt
except ImportError:
    raise ImportError("PyJWT is required. Install with: pip install PyJWT")


def _get_private_key() -> str:
    """Get private key from environment."""
    key = os.getenv("ORCHESTRATOR_PRIVATE_KEY")
    if not key:
        raise ValueError("ORCHESTRATOR_PRIVATE_KEY environment variable not set")
    return key


def _get_public_key() -> str:
    """Get public key from environment."""
    key = os.getenv("ORCHESTRATOR_PUBLIC_KEY")
    if not key:
        raise ValueError("ORCHESTRATOR_PUBLIC_KEY environment variable not set")
    return key


def create_jwt(payload: Dict[str, Any], exp_seconds: int = 3600) -> str:
    """
    Create a JWT token with standard claims.

    Args:
        payload: Dictionary of custom claims to include
        exp_seconds: Token expiration time in seconds (default: 3600)

    Returns:
        Encoded JWT token string

    Raises:
        ValueError: If ORCHESTRATOR_PRIVATE_KEY is not set
        jwt.exceptions.PyJWTError: If token creation fails
    """
    private_key = _get_private_key()

    # Build JWT claims
    current_time = int(time.time())
    claims = {
        "iat": current_time,  # Issued at
        "exp": current_time + exp_seconds,  # Expiration
    }

    # Add optional issuer claim
    issuer = os.getenv("JWT_ISSUER")
    if issuer:
        claims["iss"] = issuer

    # Add optional audience claim
    audience = os.getenv("JWT_AUDIENCE")
    if audience:
        claims["aud"] = audience

    # Merge with custom payload
    claims.update(payload)

    # Sign with RS256
    token = jwt.encode(claims, private_key, algorithm="RS256")

    return token


def verify_jwt(token: str, verify_exp: bool = True) -> Optional[Dict[str, Any]]:
    """
    Verify and decode a JWT token.

    Args:
        token: JWT token string to verify
        verify_exp: Whether to verify expiration (default: True)

    Returns:
        Decoded payload dictionary if valid, None if invalid
    """
    try:
        public_key = _get_public_key()

        # Build verification options
        options = {
            "verify_signature": True,
            "verify_exp": verify_exp,
            "require_exp": True,
            "require_iat": True,
        }

        # Build verification kwargs
        kwargs = {
            "algorithms": ["RS256"],
            "options": options,
        }

        # Add optional issuer verification
        issuer = os.getenv("JWT_ISSUER")
        if issuer:
            kwargs["issuer"] = issuer

        # Add optional audience verification
        audience = os.getenv("JWT_AUDIENCE")
        if audience:
            kwargs["audience"] = audience

        # Decode and verify
        payload = jwt.decode(token, public_key, **kwargs)

        return payload

    except jwt.ExpiredSignatureError:
        # Token has expired
        return None
    except jwt.InvalidTokenError:
        # Invalid token (signature, format, claims, etc.)
        return None
    except ValueError:
        # Missing required environment variables
        return None
    except Exception:
        # Catch-all for unexpected errors
        return None


if __name__ == "__main__":
    # Example usage
    import json
    import sys

    if len(sys.argv) < 2:
        print("Usage: jwt_helper.py <command> [args...]")
        print("Commands:")
        print("  create <payload_json> [exp_seconds] - Create a JWT token")
        print("  verify <token>                       - Verify a JWT token")
        sys.exit(1)

    command = sys.argv[1]

    if command == "create":
        if len(sys.argv) < 3:
            print("Error: Missing payload argument")
            sys.exit(1)

        try:
            payload = json.loads(sys.argv[2])
        except json.JSONDecodeError:
            print("Error: Invalid JSON payload")
            sys.exit(1)

        exp_seconds = 3600
        if len(sys.argv) >= 4:
            try:
                exp_seconds = int(sys.argv[3])
            except ValueError:
                print("Error: Invalid exp_seconds value")
                sys.exit(1)

        try:
            token = create_jwt(payload, exp_seconds)
            print(f"Token: {token}")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    elif command == "verify":
        if len(sys.argv) < 3:
            print("Error: Missing token argument")
            sys.exit(1)

        token = sys.argv[2]
        payload = verify_jwt(token)

        if payload:
            print(f"Valid token:")
            print(json.dumps(payload, indent=2))
            sys.exit(0)
        else:
            print("Invalid token")
            sys.exit(1)

    else:
        print(f"Error: Unknown command '{command}'")
        sys.exit(1)
