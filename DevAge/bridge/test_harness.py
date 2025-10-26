#!/usr/bin/env python3
"""
Trusted Bridge Test Harness

Tests the Trusted Bridge service by sending a test directive and verifying
the resulting PR is created.

Usage:
    export BRIDGE_URL="https://your-bridge.example.com/v1/outbox/submit"
    export BRIDGE_HMAC_SECRET="your-secret-here"
    python test_harness.py
"""

import os
import sys
import json
import hmac
import hashlib
import time
import uuid
from datetime import datetime, timezone

import requests


def generate_test_message():
    """Generate a test directive message"""
    return {
        "message_id": str(uuid.uuid4()),
        "correlation_id": f"test-bridge-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec='seconds') + 'Z',
        "source_agent": "GG",
        "from": "GG",
        "to": "ALL",
        "event_type": "TASK_START",
        "stream": "coordination",
        "priority": "P2",
        "sop": "v14.0",
        "payload": {
            "status": "IN_PROGRESS",
            "description": "Test directive from Trusted Bridge test harness - validating autonomous PR creation"
        },
        "event_id": f"test-bridge-{str(uuid.uuid4())[:8]}"
    }


def compute_hmac_signature(payload: bytes, secret: str) -> str:
    """Compute HMAC-SHA256 signature"""
    sig = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    return f"sha256={sig}"


def test_bridge_submit(bridge_url: str, hmac_secret: str):
    """Test submitting a directive to the bridge"""
    print("=" * 60)
    print("Trusted Bridge Test Harness")
    print("=" * 60)
    print()
    
    # Generate test message
    message = generate_test_message()
    payload = json.dumps(message).encode()
    
    print(f"Test Message:")
    print(f"  message_id: {message['message_id']}")
    print(f"  correlation_id: {message['correlation_id']}")
    print(f"  source_agent: {message['source_agent']}")
    print()
    
    # Compute signature
    signature = compute_hmac_signature(payload, hmac_secret)
    print(f"HMAC Signature: {signature[:20]}...")
    print()
    
    # Send request
    print(f"Sending to: {bridge_url}")
    headers = {
        "Content-Type": "application/json",
        "X-Bridge-Signature": signature
    }
    
    try:
        r = requests.post(bridge_url, data=payload, headers=headers, timeout=30)
        
        print(f"Response Status: {r.status_code}")
        print()
        
        if r.status_code in [200, 201]:
            result = r.json()
            print("✅ SUCCESS!")
            print()
            print(f"  Branch: {result.get('branch')}")
            print(f"  PR #: {result.get('pr_number')}")
            print(f"  PR URL: {result.get('pr_url')}")
            print(f"  File: {result.get('file_path')}")
            print()
            print("=" * 60)
            print("TEST PASSED")
            print("=" * 60)
            return 0
        else:
            print("❌ FAILED!")
            print(f"  Error: {r.text}")
            print()
            print("=" * 60)
            print("TEST FAILED")
            print("=" * 60)
            return 1
    
    except requests.exceptions.RequestException as e:
        print(f"❌ Connection Error: {e}")
        return 1


if __name__ == "__main__":
    bridge_url = os.environ.get("BRIDGE_URL")
    hmac_secret = os.environ.get("BRIDGE_HMAC_SECRET")
    
    if not bridge_url or not hmac_secret:
        print("❌ Missing required environment variables:", file=sys.stderr)
        print("  export BRIDGE_URL='https://your-bridge.example.com/v1/outbox/submit'", file=sys.stderr)
        print("  export BRIDGE_HMAC_SECRET='your-secret-here'", file=sys.stderr)
        sys.exit(1)
    
    sys.exit(test_bridge_submit(bridge_url, hmac_secret))

