#!/usr/bin/env python3
"""
JWT Mint Helper for Development

Mints RS256 JWT tokens for server-side agents during development and testing.

Usage:
    python scripts/mint_agent_jwt_dev.py --agent-id CG --private-key-file key.pem
    python scripts/mint_agent_jwt_dev.py --agent-id GG --private-key-file key.pem --expires 3600

Correlation: zero-relay-comms-20251026
SOP: v14.0
"""

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    import jwt
except ImportError:
    print("Error: PyJWT not installed. Run: pip install PyJWT[crypto]", file=sys.stderr)
    sys.exit(1)


def load_private_key(key_path: Path) -> str:
    """Load private key from file."""
    try:
        with open(key_path, 'r') as f:
            return f.read()
    except FileNotFoundError:
        print(f"Error: Private key file not found: {key_path}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: Failed to load private key: {e}", file=sys.stderr)
        sys.exit(1)


def mint_jwt(agent_id: str, private_key: str, expires_in: int = 3600) -> str:
    """
    Mint a JWT token for the specified agent.
    
    Args:
        agent_id: Agent identifier (e.g., CG, GG, CC, CD)
        private_key: RSA private key in PEM format
        expires_in: Token expiration time in seconds (default: 3600 = 1 hour)
    
    Returns:
        JWT token string
    """
    now = int(time.time())
    
    payload = {
        'agent_id': agent_id,
        'iss': 'aican-orchestrator',
        'iat': now,
        'exp': now + expires_in,
        'nbf': now,
        'jti': f"{agent_id.lower()}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
    }
    
    try:
        token = jwt.encode(payload, private_key, algorithm='RS256')
        return token
    except Exception as e:
        print(f"Error: Failed to encode JWT: {e}", file=sys.stderr)
        sys.exit(1)


def decode_and_display(token: str, public_key: str = None):
    """Decode and display JWT payload (for verification)."""
    try:
        # Decode without verification first to show payload
        unverified = jwt.decode(token, options={'verify_signature': False})
        print("\nToken Payload (unverified):", file=sys.stderr)
        print(json.dumps(unverified, indent=2), file=sys.stderr)
        
        # If public key provided, verify signature
        if public_key:
            verified = jwt.decode(token, public_key, algorithms=['RS256'])
            print("\n✅ Signature verified successfully", file=sys.stderr)
    except Exception as e:
        print(f"\nWarning: Failed to decode token: {e}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(
        description='Mint RS256 JWT tokens for AiCan server-side agents',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Mint token for ChatGPT agent
  python scripts/mint_agent_jwt_dev.py --agent-id CG --private-key-file keys/orchestrator.pem

  # Mint token with 2-hour expiration
  python scripts/mint_agent_jwt_dev.py --agent-id GG --private-key-file keys/orchestrator.pem --expires 7200

  # Verify with public key
  python scripts/mint_agent_jwt_dev.py --agent-id CC --private-key-file keys/private.pem --public-key-file keys/public.pem
        """
    )
    
    parser.add_argument(
        '--agent-id',
        required=True,
        choices=['CG', 'GG', 'CC', 'CD', 'TU', 'CU'],
        help='Agent identifier'
    )
    
    parser.add_argument(
        '--private-key-file',
        type=Path,
        required=True,
        help='Path to RSA private key file (PEM format)'
    )
    
    parser.add_argument(
        '--public-key-file',
        type=Path,
        help='Path to RSA public key file for verification (optional)'
    )
    
    parser.add_argument(
        '--expires',
        type=int,
        default=3600,
        help='Token expiration time in seconds (default: 3600 = 1 hour)'
    )
    
    parser.add_argument(
        '--output',
        type=Path,
        help='Write token to file instead of stdout'
    )
    
    parser.add_argument(
        '--show-payload',
        action='store_true',
        help='Display decoded token payload'
    )
    
    args = parser.parse_args()
    
    # Load private key
    private_key = load_private_key(args.private_key_file)
    
    # Mint token
    print(f"Minting JWT for agent: {args.agent_id}", file=sys.stderr)
    print(f"Expires in: {args.expires} seconds ({args.expires // 3600}h {(args.expires % 3600) // 60}m)", file=sys.stderr)
    
    token = mint_jwt(args.agent_id, private_key, args.expires)
    
    # Show payload if requested
    if args.show_payload or args.public_key_file:
        public_key = None
        if args.public_key_file:
            public_key = load_private_key(args.public_key_file)
        decode_and_display(token, public_key)
    
    # Output token
    if args.output:
        try:
            with open(args.output, 'w') as f:
                f.write(token)
            print(f"\n✅ Token written to: {args.output}", file=sys.stderr)
        except Exception as e:
            print(f"Error: Failed to write token to file: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print("\nJWT Token:", file=sys.stderr)
        print(token)


if __name__ == '__main__':
    main()
