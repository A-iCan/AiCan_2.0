#!/usr/bin/env python3
"""
GitHub Team Bus Connector
Reads and posts to Team Bus #525 using GitHub API
SOP v25.0 Compliant
"""
import json
import requests
import sys
from datetime import datetime

GH_TOKEN = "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"
REPO = "A-iCan/AiCan_2.0"
ISSUE = 525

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
        print(f"=== Team Bus #525 - Last {len(comments)} comments ===\n")
        for comment in comments[:5]:
            print(f"Author: {comment['user']['login']}")
            print(f"Created: {comment['created_at']}")
            body_preview = comment['body'][:200].replace('\n', ' ')
            print(f"Preview: {body_preview}...")
            print("-" * 60)
        return comments
    else:
        print(f"Error: {response.status_code}")
        print(response.text)
        return None

def post_to_bus(json_file):
    """Post JSON message to Team Bus #525"""
    with open(json_file, 'r') as f:
        json_data = json.load(f)
    
    # Wrap in code fence for bus format
    body_content = json.dumps(json_data, indent=2)
    fenced_body = f"```json\n{body_content}\n```"
    
    headers = {
        "Authorization": f"token {GH_TOKEN}",
        "Accept": "application/vnd.github.v3+json",
        "Content-Type": "application/json"
    }
    
    data = {"body": fenced_body}
    url = f"https://api.github.com/repos/{REPO}/issues/{ISSUE}/comments"
    response = requests.post(url, headers=headers, json=data)
    
    if response.status_code == 201:
        result = response.json()
        print(f"✅ Posted successfully!")
        print(f"Comment ID: {result['id']}")
        print(f"URL: {result['html_url']}")
        return result
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.text)
        return None

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Post mode
        json_file = sys.argv[1]
        post_to_bus(json_file)
    else:
        # Read mode
        read_bus()

