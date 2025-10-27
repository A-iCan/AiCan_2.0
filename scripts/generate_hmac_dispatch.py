#!/usr/bin/env python3
"""
HMAC-Signed Repository Dispatch Generator (CG's Hardened Implementation)

Usage:
    python3 scripts/generate_hmac_dispatch.py \\
        --action coordination-loop \\
        --requester CU3 \\
        --origin agent \\
        --correlation-id test-123 \\
        --dispatch

Features:
- Canonical JSON body (sorted keys, no whitespace)
- Timestamp drift protection
- Nonce for replay prevention
- HMAC-SHA256 with format: sha256={hex}
"""

import os
import sys
import json
import hmac
import hashlib
import argparse
import subprocess
from datetime import datetime
from uuid import uuid4

def generate_nonce():
    """Generate a unique nonce for replay prevention."""
    return str(uuid4())

def canonical_json(payload_dict):
    """Create canonical JSON (sorted keys, no whitespace)."""
    return json.dumps(payload_dict, sort_keys=True, separators=(',', ':'))

def generate_hmac_signature(payload_dict, secret, timestamp):
    """
    Generate HMAC-SHA256 signature per CG's specification.
    
    Format: hmac.new(secret, f"{ts}.{body}".encode(), hashlib.sha256).hexdigest()
    """
    if not secret:
        raise ValueError("HMAC secret cannot be empty.")
    
    # Create canonical body (without signature field)
    payload_for_signing = {k: v for k, v in payload_dict.items() if k != 'signature'}
    canonical_body = canonical_json(payload_for_signing)
    
    # Message format per CG: "{timestamp}.{canonical_body}"
    message = f"{timestamp}.{canonical_body}"
    
    # Compute HMAC-SHA256
    mac = hmac.new(
        secret.encode('utf-8'),
        message.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    # Return with sha256= prefix (GitHub convention)
    return f"sha256={mac}"

def main():
    parser = argparse.ArgumentParser(
        description="Generate HMAC-signed repository_dispatch events"
    )
    parser.add_argument('--action', required=True, 
                        help='Action type (coordination-loop, first_customer, etc.)')
    parser.add_argument('--requester', required=True,
                        help='Requesting agent (CU, CC, CD, etc.)')
    parser.add_argument('--origin', required=True,
                        help='Origin type (agent, user_relay, etc.)')
    parser.add_argument('--correlation-id', required=True,
                        help='Correlation ID for tracking')
    parser.add_argument('--metadata', type=json.loads, default={},
                        help='Additional metadata as JSON string')
    parser.add_argument('--secret', 
                        help='HMAC secret (can also use RELAY_HMAC_SECRET env var)')
    parser.add_argument('--dispatch', action='store_true',
                        help='Actually dispatch to GitHub (requires gh CLI)')
    parser.add_argument('--repo', default='teano-uTTu-9788/AiCan_2.0',
                        help='Target repository')
    parser.add_argument('--output', help='Write signed payload to file')
    
    args = parser.parse_args()
    
    # Get secret
    secret = args.secret or os.environ.get("RELAY_HMAC_SECRET")
    if not secret:
        print("ERROR: RELAY_HMAC_SECRET not set and --secret not provided", 
              file=sys.stderr)
        print("\nTo generate secret:", file=sys.stderr)
        print("  python3 -c 'import secrets; print(secrets.token_urlsafe(32))'", 
              file=sys.stderr)
        sys.exit(1)
    
    # Generate timestamp and nonce
    timestamp = datetime.utcnow().isoformat() + "Z"
    nonce = generate_nonce()
    
    # Build payload
    payload = {
        "origin": args.origin,
        "requester": args.requester,
        "action": args.action,
        "correlation_id": args.correlation_id,
        "ts": timestamp,
        "nonce": nonce,
        "metadata": args.metadata
    }
    
    # Generate signature
    signature = generate_hmac_signature(payload, secret, timestamp)
    payload["signature"] = signature
    
    # Output
    payload_json = json.dumps(payload, indent=2)
    
    print("=" * 80)
    print("  HMAC-Signed Repository Dispatch Payload")
    print("=" * 80)
    print()
    print(payload_json)
    print()
    print("Verification:")
    print(f"  Timestamp: {timestamp}")
    print(f"  Nonce: {nonce}")
    print(f"  Signature: {signature[:40]}...")
    print()
    
    # Write to file if requested
    if args.output:
        with open(args.output, 'w') as f:
            f.write(payload_json)
        print(f"✅ Written to: {args.output}")
        print()
    
    # Dispatch if requested
    if args.dispatch:
        print("Dispatching to GitHub...")
        
        # Determine event type
        event_type_map = {
            "coordination-loop": "coordination-loop",
            "first_customer": "first_customer",
            "merge_sequence": "merge_sequence",
            "validation": "validation"
        }
        event_type = event_type_map.get(args.action, "coordination-loop")
        
        # Build dispatch command
        dispatch_payload = {
            "event_type": event_type,
            "client_payload": payload
        }
        
        try:
            result = subprocess.run(
                ["gh", "api", f"repos/{args.repo}/dispatches",
                 "--method", "POST",
                 "--input", "-"],
                input=json.dumps(dispatch_payload),
                text=True,
                capture_output=True,
                check=True
            )
            print("✅ Dispatch successful")
            print(f"   Event type: {event_type}")
            print(f"   Repository: {args.repo}")
        except subprocess.CalledProcessError as e:
            print(f"❌ Dispatch failed: {e.returncode}", file=sys.stderr)
            print(f"   stdout: {e.stdout}", file=sys.stderr)
            print(f"   stderr: {e.stderr}", file=sys.stderr)
            sys.exit(1)
    else:
        print("(Use --dispatch to send to GitHub)")
        print()
        print("To dispatch manually:")
        print(f"  gh api repos/{args.repo}/dispatches \\\\")
        print("    --method POST \\\\")
        print("    --input payload.json")
        print()

if __name__ == "__main__":
    main()

