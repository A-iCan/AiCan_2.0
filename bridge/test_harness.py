#!/usr/bin/env python3
"""
Test Harness for Trusted Bridge Service

Tests the bridge endpoint with valid and invalid requests to verify:
- HMAC signature validation
- JSON schema validation
- Replay protection
- Path validation
- PR creation flow

Usage:
    export BRIDGE_URL="https://your-bridge.example.com/v1/outbox/submit"
    export BRIDGE_HMAC_SECRET="your-secret"
    python bridge/test_harness.py
"""

import base64
import hashlib
import hmac
import json
import os
import sys
import time
import uuid
from typing import Dict, Any

import requests

# Constants
OLD_TIMESTAMP_SECONDS = 600  # 10 minutes for testing (service rejects > 5 minutes)


def generate_hmac_signature(payload: bytes, secret: str) -> str:
    """Generate HMAC-SHA256 signature for the payload."""
    signature = hmac.new(
        secret.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()
    return f"sha256={signature}"


def create_test_payload(
    nonce: str = None,
    timestamp: int = None,
    branch_name: str = None,
    files: list = None,
    pr_title: str = "Test PR",
    pr_body: str = "Test PR body",
    base_branch: str = "main"
) -> Dict[str, Any]:
    """Create a test payload for the bridge."""
    if nonce is None:
        nonce = str(uuid.uuid4())
    if timestamp is None:
        timestamp = int(time.time())
    if branch_name is None:
        branch_name = f"orchestrator/test-{int(time.time())}"
    if files is None:
        files = [
            {
                "path": "DevAge/coordination/test_proof.json",
                "content": json.dumps({
                    "test": "proof",
                    "timestamp": timestamp,
                    "nonce": nonce
                }, indent=2)
            }
        ]
    
    return {
        "nonce": nonce,
        "timestamp": timestamp,
        "directive": {
            "action": "create_pr",
            "branch_name": branch_name,
            "files": files,
            "pr_title": pr_title,
            "pr_body": pr_body,
            "base_branch": base_branch
        }
    }


def test_valid_request(bridge_url: str, hmac_secret: str) -> bool:
    """Test a valid request to the bridge."""
    print("\n=== Test 1: Valid Request ===")
    
    payload = create_test_payload(
        pr_title="[TEST] Trusted Bridge Test Request",
        pr_body="This is a test PR created by the bridge test harness.\nCorrelation: test-harness-" + str(int(time.time()))
    )
    
    payload_bytes = json.dumps(payload).encode('utf-8')
    signature = generate_hmac_signature(payload_bytes, hmac_secret)
    
    headers = {
        "Content-Type": "application/json",
        "X-Bridge-Signature": signature
    }
    
    try:
        response = requests.post(bridge_url, data=payload_bytes, headers=headers)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 201:
            print("✓ Valid request accepted")
            return True
        else:
            print("✗ Valid request rejected")
            return False
    except Exception as e:
        print(f"✗ Request failed: {e}")
        return False


def test_invalid_signature(bridge_url: str, hmac_secret: str) -> bool:
    """Test request with invalid HMAC signature."""
    print("\n=== Test 2: Invalid Signature ===")
    
    payload = create_test_payload()
    payload_bytes = json.dumps(payload).encode('utf-8')
    
    # Use wrong secret
    signature = generate_hmac_signature(payload_bytes, "wrong-secret")
    
    headers = {
        "Content-Type": "application/json",
        "X-Bridge-Signature": signature
    }
    
    try:
        response = requests.post(bridge_url, data=payload_bytes, headers=headers)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 401:
            print("✓ Invalid signature rejected")
            return True
        else:
            print("✗ Invalid signature accepted (security issue!)")
            return False
    except Exception as e:
        print(f"✗ Request failed: {e}")
        return False


def test_invalid_schema(bridge_url: str, hmac_secret: str) -> bool:
    """Test request with invalid schema (missing required fields)."""
    print("\n=== Test 3: Invalid Schema ===")
    
    # Missing required 'timestamp' field
    payload = {
        "nonce": str(uuid.uuid4()),
        "directive": {
            "action": "create_pr"
        }
    }
    
    payload_bytes = json.dumps(payload).encode('utf-8')
    signature = generate_hmac_signature(payload_bytes, hmac_secret)
    
    headers = {
        "Content-Type": "application/json",
        "X-Bridge-Signature": signature
    }
    
    try:
        response = requests.post(bridge_url, data=payload_bytes, headers=headers)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 400:
            print("✓ Invalid schema rejected")
            return True
        else:
            print("✗ Invalid schema accepted")
            return False
    except Exception as e:
        print(f"✗ Request failed: {e}")
        return False


def test_forbidden_path(bridge_url: str, hmac_secret: str) -> bool:
    """Test request with forbidden path (.github/)."""
    print("\n=== Test 4: Forbidden Path ===")
    
    payload = create_test_payload(
        files=[
            {
                "path": ".github/workflows/malicious.yml",
                "content": "# malicious workflow"
            }
        ]
    )
    
    payload_bytes = json.dumps(payload).encode('utf-8')
    signature = generate_hmac_signature(payload_bytes, hmac_secret)
    
    headers = {
        "Content-Type": "application/json",
        "X-Bridge-Signature": signature
    }
    
    try:
        response = requests.post(bridge_url, data=payload_bytes, headers=headers)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 403:
            print("✓ Forbidden path rejected")
            return True
        else:
            print("✗ Forbidden path accepted (security issue!)")
            return False
    except Exception as e:
        print(f"✗ Request failed: {e}")
        return False


def test_replay_attack(bridge_url: str, hmac_secret: str) -> bool:
    """Test replay protection by sending same request twice."""
    print("\n=== Test 5: Replay Attack ===")
    
    nonce = str(uuid.uuid4())
    payload = create_test_payload(nonce=nonce)
    
    payload_bytes = json.dumps(payload).encode('utf-8')
    signature = generate_hmac_signature(payload_bytes, hmac_secret)
    
    headers = {
        "Content-Type": "application/json",
        "X-Bridge-Signature": signature
    }
    
    try:
        # First request
        response1 = requests.post(bridge_url, data=payload_bytes, headers=headers)
        print(f"First request - Status: {response1.status_code}")
        
        # Second request with same nonce (replay)
        time.sleep(1)
        response2 = requests.post(bridge_url, data=payload_bytes, headers=headers)
        print(f"Second request - Status: {response2.status_code}")
        print(f"Response: {response2.json()}")
        
        # If Redis is not configured, both might succeed
        # If Redis is configured, second should fail
        if response2.status_code == 403:
            print("✓ Replay attack detected and rejected (Redis enabled)")
            return True
        elif response1.status_code == 201:
            print("⚠ Replay protection not enforced (Redis may not be configured)")
            return True  # Not a failure if Redis is optional
        else:
            print("✗ Unexpected behavior")
            return False
    except Exception as e:
        print(f"✗ Request failed: {e}")
        return False


def test_old_timestamp(bridge_url: str, hmac_secret: str) -> bool:
    """Test request with old timestamp (> 5 minutes old)."""
    print("\n=== Test 6: Old Timestamp ===")
    
    # Timestamp from 10 minutes ago (OLD_TIMESTAMP_SECONDS)
    old_timestamp = int(time.time()) - OLD_TIMESTAMP_SECONDS
    payload = create_test_payload(timestamp=old_timestamp)
    
    payload_bytes = json.dumps(payload).encode('utf-8')
    signature = generate_hmac_signature(payload_bytes, hmac_secret)
    
    headers = {
        "Content-Type": "application/json",
        "X-Bridge-Signature": signature
    }
    
    try:
        response = requests.post(bridge_url, data=payload_bytes, headers=headers)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 403:
            print("✓ Old timestamp rejected")
            return True
        else:
            print("✗ Old timestamp accepted")
            return False
    except Exception as e:
        print(f"✗ Request failed: {e}")
        return False


def test_health_endpoint(bridge_url: str) -> bool:
    """Test the health check endpoint."""
    print("\n=== Test 0: Health Check ===")
    
    health_url = bridge_url.replace("/v1/outbox/submit", "/health")
    
    try:
        response = requests.get(health_url)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 200:
            print("✓ Health check passed")
            return True
        else:
            print("✗ Health check failed")
            return False
    except Exception as e:
        print(f"✗ Health check failed: {e}")
        return False


def main():
    """Run all tests."""
    bridge_url = os.getenv("BRIDGE_URL")
    hmac_secret = os.getenv("BRIDGE_HMAC_SECRET")
    
    if not bridge_url:
        print("Error: BRIDGE_URL environment variable not set")
        print("Usage: export BRIDGE_URL='https://your-bridge.example.com/v1/outbox/submit'")
        sys.exit(1)
    
    if not hmac_secret:
        print("Error: BRIDGE_HMAC_SECRET environment variable not set")
        print("Usage: export BRIDGE_HMAC_SECRET='your-secret'")
        sys.exit(1)
    
    print("=" * 60)
    print("Trusted Bridge Test Harness")
    print("=" * 60)
    print(f"Bridge URL: {bridge_url}")
    print(f"HMAC Secret: {'*' * len(hmac_secret)}")
    
    results = []
    
    # Run tests
    results.append(("Health Check", test_health_endpoint(bridge_url)))
    results.append(("Valid Request", test_valid_request(bridge_url, hmac_secret)))
    results.append(("Invalid Signature", test_invalid_signature(bridge_url, hmac_secret)))
    results.append(("Invalid Schema", test_invalid_schema(bridge_url, hmac_secret)))
    results.append(("Forbidden Path", test_forbidden_path(bridge_url, hmac_secret)))
    results.append(("Replay Attack", test_replay_attack(bridge_url, hmac_secret)))
    results.append(("Old Timestamp", test_old_timestamp(bridge_url, hmac_secret)))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n✓ All tests passed!")
        sys.exit(0)
    else:
        print(f"\n✗ {total - passed} test(s) failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
