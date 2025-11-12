#!/usr/bin/env python3
"""
generate_hmac_signature.py

Generates HMAC-SHA256 signature for coordination-dispatch payloads.

Usage:
  export RELAY_HMAC_SECRET="your-secret-here"
  python3 generate_hmac_signature.py '{"action":"test","origin":"CU3",...}'

Or:
  python3 generate_hmac_signature.py --file payload.json

The script:
1. Removes any existing 'signature' field from the payload
2. Sorts keys canonically (jq -c -S equivalent)
3. Computes HMAC-SHA256 using RELAY_HMAC_SECRET
4. Outputs base64-encoded signature

Example output payload (ready to send):
  {"action":"test","origin":"CU3","signature":"abc123..."}
"""
import os
import sys
import json
import hmac
import hashlib
import base64
import argparse

def canonical_json(obj):
    """
    Produce canonical JSON (sorted keys, compact, no whitespace).
    Equivalent to: jq -c -S
    """
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)

def compute_hmac_signature(payload_dict, secret):
    """
    Compute HMAC-SHA256 signature for the payload.
    
    Args:
        payload_dict: Dictionary containing payload (without signature field)
        secret: HMAC secret key
    
    Returns:
        Base64-encoded HMAC signature
    """
    # Remove signature if present
    payload_clean = {k: v for k, v in payload_dict.items() if k != 'signature'}
    
    # Create canonical JSON
    canonical = canonical_json(payload_clean)
    
    # Compute HMAC
    sig_bytes = hmac.new(
        secret.encode('utf-8'),
        canonical.encode('utf-8'),
        hashlib.sha256
    ).digest()
    
    # Base64 encode
    return base64.b64encode(sig_bytes).decode('utf-8')

def main():
    parser = argparse.ArgumentParser(description='Generate HMAC signature for coordination-dispatch payload')
    parser.add_argument('payload', nargs='?', help='JSON payload string')
    parser.add_argument('--file', '-f', help='Read payload from JSON file')
    parser.add_argument('--secret', '-s', help='HMAC secret (or use RELAY_HMAC_SECRET env var)')
    parser.add_argument('--add-signature', '-a', action='store_true', help='Add signature to payload and output complete JSON')
    
    args = parser.parse_args()
    
    # Get secret
    secret = args.secret or os.environ.get('RELAY_HMAC_SECRET')
    if not secret:
        print("ERROR: RELAY_HMAC_SECRET not set and --secret not provided", file=sys.stderr)
        sys.exit(1)
    
    # Get payload
    if args.file:
        with open(args.file, 'r') as f:
            payload_dict = json.load(f)
    elif args.payload:
        payload_dict = json.loads(args.payload)
    else:
        print("ERROR: Provide payload as argument or via --file", file=sys.stderr)
        sys.exit(1)
    
    # Compute signature
    signature = compute_hmac_signature(payload_dict, secret)
    
    if args.add_signature:
        # Add signature to payload and output complete JSON
        payload_dict['signature'] = signature
        print(json.dumps(payload_dict, indent=2))
    else:
        # Output just the signature
        print(signature)
    
    return 0

if __name__ == '__main__':
    sys.exit(main())

