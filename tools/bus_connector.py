#!/usr/bin/env python3
"""
GitHub Team Bus Connector
Reads and posts to Team Bus #525 using GitHub API
SOP v25.0 Compliant

REQUIRES: GH_TOKEN or GITHUB_TOKEN environment variable
"""
import json
import requests
import sys
import os
from datetime import datetime

# Read token from environment (no hardcoded tokens)
GH_TOKEN = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
if not GH_TOKEN:
    print("ERROR: GH_TOKEN or GITHUB_TOKEN environment variable required", file=sys.stderr)
    sys.exit(1)

REPO = os.environ.get('BUS_REPO', 'A-iCan/AiCan_2.0')
ISSUE = int(os.environ.get('BUS_ISSUE', '525'))

def read_bus():
    """Read Team Bus #525 comments"""
    headers = {
        "Authorization": f"token {GH_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }
    
    url = f"https://api.github.com/repos/{REPO}/issues/{ISSUE}/comments?per_page=10&sort=updated&direction=desc"
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        comments = response.json()
        print(f"=== Team Bus #{ISSUE} - Last {len(comments)} comments ===\n")
        for comment in comments[:5]:
            print(f"Author: {comment['user']['login']}")
            print(f"Time: {comment['created_at']}")
            print(f"Body: {comment['body'][:100]}...")
            print("-" * 60)
    else:
        print(f"Error reading bus: {response.status_code}")
        print(response.text)

def post_comment(body):
    """Post comment to Team Bus #525"""
    headers = {
        "Authorization": f"token {GH_TOKEN}",
        "Accept": "application/vnd.github.v3+json",
        "Content-Type": "application/json"
    }
    
    url = f"https://api.github.com/repos/{REPO}/issues/{ISSUE}/comments"
    data = {"body": body}
    
    response = requests.post(url, headers=headers, json=data)
    
    if response.status_code == 201:
        print(f"✅ Posted to Team Bus #{ISSUE}")
        return response.json()
    else:
        print(f"❌ Error posting: {response.status_code}")
        print(response.text)
        return None

if __name__ == "__main__":
    if len(sys.argv) > 1:
        post_comment(sys.argv[1])
    else:
        read_bus()
