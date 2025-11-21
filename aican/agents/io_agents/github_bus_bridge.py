#!/usr/bin/env python3
"""
GitHub Bus Bridge - P0 Implementation
Purpose: Read/Write to GitHub Issue #216 (Team Bus hub) using gh CLI
SOP: v25 (hard-coded to prevent drift)
Issue: #216 (hard-coded to prevent drift)
"""
import json
import subprocess
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime, timezone

# Hard-coded constants (P0: prevent SOP/Issue drift)
BUS_ISSUE_NUMBER = 216
REPO = "A-iCan/AiCan_2.0"
SOP_VERSION = "v25"


def read_bus_from_github() -> List[Dict]:
    """
    Read bus messages from GitHub Issue #216 comments.
    Extracts JSON from fenced code blocks (```bus ... ```).
    
    Returns:
        List of bus message dicts
    """
    try:
        # Get issue comments
        result = subprocess.run(
            ['gh', 'issue', 'view', str(BUS_ISSUE_NUMBER), '-R', REPO, '--json', 'comments'],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            print(f"⚠️  Failed to read GitHub issue: {result.stderr}", file=sys.stderr)
            return []
        
        issue_data = json.loads(result.stdout)
        comments = issue_data.get('comments', [])
        
        messages = []
        bus_block_pattern = re.compile(r'```bus\s*\n(.*?)\n```', re.DOTALL)
        
        for comment in comments:
            body = comment.get('body', '')
            # Extract JSON from ```bus ... ``` blocks
            matches = bus_block_pattern.findall(body)
            for match in matches:
                try:
                    msg = json.loads(match.strip())
                    messages.append(msg)
                except json.JSONDecodeError:
                    continue  # Skip malformed JSON
        
        return messages
        
    except subprocess.TimeoutExpired:
        print("⚠️  GitHub API timeout", file=sys.stderr)
        return []
    except Exception as e:
        print(f"❌ Error reading GitHub bus: {e}", file=sys.stderr)
        return []


def post_bus_to_github(message: Dict) -> bool:
    """
    Post bus message to GitHub Issue #216 as a comment.
    Wraps message in ```bus ... ``` fenced code block.
    
    Args:
        message: Bus message dict (must include schema, kind, etc.)
    
    Returns:
        True if successful, False otherwise
    """
    # Ensure SOP version and issue reference are correct
    if 'sop_version' not in message:
        message['sop_version'] = SOP_VERSION
    
    # Wrap in bus code block
    bus_message = f"```bus\n{json.dumps(message, indent=2)}\n```"
    
    try:
        result = subprocess.run(
            ['gh', 'issue', 'comment', str(BUS_ISSUE_NUMBER), '-R', REPO, '--body', bus_message],
            capture_output=True,
            text=True,
            timeout=15
        )
        
        if result.returncode == 0:
            print(f"✅ Posted to Team Bus #{BUS_ISSUE_NUMBER}")
            return True
        else:
            print(f"⚠️  GitHub post failed: {result.stderr[:200]}", file=sys.stderr)
            return False
            
    except subprocess.TimeoutExpired:
        print("⚠️  GitHub API timeout", file=sys.stderr)
        return False
    except Exception as e:
        print(f"❌ Error posting to GitHub bus: {e}", file=sys.stderr)
        return False


def sync_local_to_github(local_bus_path: Path, max_messages: int = 100) -> int:
    """
    Sync local bus file to GitHub Issue #216.
    Reads last N messages from local bus and posts any missing ones.
    
    Args:
        local_bus_path: Path to local message_bus.jsonl
        max_messages: Max messages to check
    
    Returns:
        Number of messages synced
    """
    if not local_bus_path.exists():
        return 0
    
    # Read recent local messages
    local_messages = []
    try:
        with local_bus_path.open('r') as f:
            lines = f.readlines()
            recent_lines = lines[-max_messages:] if len(lines) > max_messages else lines
            
            for line in recent_lines:
                try:
                    msg = json.loads(line.strip())
                    local_messages.append(msg)
                except json.JSONDecodeError:
                    continue
    except Exception as e:
        print(f"❌ Error reading local bus: {e}", file=sys.stderr)
        return 0
    
    # Read GitHub messages to check what's already posted
    github_messages = read_bus_from_github()
    github_correlation_ids = {msg.get('correlation_id') for msg in github_messages if msg.get('correlation_id')}
    
    # Post missing messages
    synced = 0
    for msg in local_messages:
        cid = msg.get('correlation_id')
        if cid and cid not in github_correlation_ids:
            if post_bus_to_github(msg):
                synced += 1
    
    return synced


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "sync":
        # Sync local bus to GitHub
        local_bus = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
        count = sync_local_to_github(local_bus)
        print(f"✅ Synced {count} messages to GitHub Issue #{BUS_ISSUE_NUMBER}")
    else:
        # Test read
        messages = read_bus_from_github()
        print(f"✅ Read {len(messages)} messages from GitHub Issue #{BUS_ISSUE_NUMBER}")

