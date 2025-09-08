#!/usr/bin/env python3
"""
Health check script for autonomous agents
"""

import os
import sys

import requests


def check_health():
    """Check agent health via HTTP endpoint"""
    port = os.environ.get("AGENT_PORT", "8000")

    try:
        response = requests.get(f"http://localhost:{port}/health", timeout=5)
        if response.status_code == 200:
            print("Health check passed")
            sys.exit(0)
        else:
            print(f"Health check failed: {response.status_code}")
            sys.exit(1)
    except Exception as e:
        print(f"Health check error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    check_health()
