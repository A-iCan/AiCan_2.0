#!/usr/bin/env python3
"""
Automated Team Bus Poster (Pure Python - No Dependencies)
Uses only stdlib to bypass shell connector issues

REQUIRES: GH_TOKEN or GITHUB_TOKEN environment variable
"""
import json
import urllib.request
import urllib.parse
import os
import sys
import time
from datetime import datetime

# Read token from environment (no hardcoded tokens)
GH_TOKEN = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
if not GH_TOKEN:
    print("ERROR: GH_TOKEN or GITHUB_TOKEN environment variable required", file=sys.stderr)
    sys.exit(1)

REPO = os.environ.get('BUS_REPO', 'A-iCan/AiCan_2.0')
ISSUE = int(os.environ.get('BUS_ISSUE', '525'))

def post_comment(body):
    """Post comment to GitHub Issue using urllib"""
    url = f"https://api.github.com/repos/{REPO}/issues/{ISSUE}/comments"
    
    data = json.dumps({"body": body}).encode('utf-8')
    
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"token {GH_TOKEN}",
            "Accept": "application/vnd.github.v3+json",
            "Content-Type": "application/json",
            "User-Agent": "CU1-Auto-Poster"
        }
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode('utf-8'))
            print(f"✅ Posted to Team Bus #{ISSUE}")
            return result
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        print(f"❌ Error posting: {e.code}")
        print(error_body)
        return None

if __name__ == "__main__":
    if len(sys.argv) > 1:
        post_comment(sys.argv[1])
    else:
        print("Usage: python3 post_bus_auto_pure.py '<message>'")
        sys.exit(1)
