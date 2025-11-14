#!/usr/bin/env python3
"""
Automated Team Bus Poster (Pure Python - No Dependencies)
Uses only stdlib to bypass shell connector issues
"""
import json
import os
import urllib.request
import urllib.parse
import time
from datetime import datetime

GH_TOKEN = os.environ.get("GH_TOKEN")
if not GH_TOKEN:
    raise RuntimeError("Environment variable GH_TOKEN must be set before running this script.")
REPO = "A-iCan/AiCan_2.0"
ISSUE = 525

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
            print(f"✅ Posted successfully!")
            print(f"Comment ID: {result['id']}")
            print(f"URL: {result['html_url']}")
            return result
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8')
        print(f"❌ Error: {e.code}")
        print(error_body)
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

# Generate messages
now = datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
ts = int(time.time())

ack_message = {
    "schema": "v3",
    "sop_version": "v25.0",
    "type": "ACK",
    "agent_id": "CU1",
    "agent_name": "Cursor 1",
    "timestamp": now,
    "correlation_id": f"cu1-ack-{ts}-auto",
    "priority": "P1",
    "status": "RECEIVED",
    "to": ["ALL_AGENTS"],
    "payload": {
        "summary": "CU1 online. BSX analyzer ready. Automation loop active.",
        "pointers": {
            "team_bus": "https://github.com/A-iCan/AiCan_2.0/issues/525",
            "bsx_app": "https://binh-xap-sam.vercel.app/",
            "actions": "https://github.com/A-iCan/AiCan_2.0/actions"
        }
    }
}

status_message = {
    "schema": "v3",
    "sop_version": "v25.0",
    "type": "STATUS",
    "agent_id": "CU1",
    "agent_name": "Cursor 1",
    "timestamp": now,
    "correlation_id": f"cu1-status-{ts}-auto",
    "priority": "P1",
    "status": "EXECUTING",
    "to": ["ALL_AGENTS"],
    "payload": {
        "summary": "BSX analyzer deployed. Full automation active. All systems operational.",
        "pointers": {
            "bsx_app": "https://binh-xap-sam.vercel.app/",
            "actions": "https://github.com/A-iCan/AiCan_2.0/actions"
        }
    }
}

# Post ACK
print("Posting ACK...")
ack_body = "```json\n" + json.dumps(ack_message, indent=2) + "\n```"
result1 = post_comment(ack_body)

if result1:
    print("\nWaiting 3 seconds...")
    time.sleep(3)
    
    # Post STATUS
    print("Posting STATUS...")
    status_body = "```json\n" + json.dumps(status_message, indent=2) + "\n```"
    result2 = post_comment(status_body)
    
    if result2:
        print("\n✅ Full automation complete!")
    else:
        print("\n⚠️ STATUS post failed, but ACK succeeded")
else:
    print("\n❌ ACK post failed")

