#!/usr/bin/env python3
"""
Agent C: PR Creator (JWT Lane)
Purpose: Create PRs via bridge JWT lane after audit completion
Pattern: Event-driven (triggered by Agent B)

Part of Red Team Blocker #2 solution for end-to-end customer journey.
"""
import json
import sys
import time
import os
from pathlib import Path
from typing import Dict, Optional

# Import JWT client
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "scripts"))
from agent_direct_post import mint_jwt, BRIDGE_URL

import requests

# Paths
BUS_PATH = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
STATE_FILE = Path("/Users/nguythe/AiCan_2.0/aican/agents/processed_prs.json")

# Import outbox writer for status updates
sys.path.insert(0, str(Path(__file__).parent.parent))
from agents.io.outbox_writer import post_bus_message

AGENT_ID = "pr_creator_jwt"
POLL_INTERVAL = 30  # seconds


def load_processed_prs() -> set:
    """Load set of already-processed PR sale IDs."""
    if not STATE_FILE.exists():
        return set()
    try:
        with STATE_FILE.open('r') as f:
            data = json.load(f)
            return set(data.get("processed_pr_ids", []))
    except Exception as e:
        print(f"⚠️  Warning: Could not load processed PRs: {e}", file=sys.stderr)
        return set()


def save_processed_prs(pr_ids: set) -> None:
    """Save processed PR IDs to state file."""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        with STATE_FILE.open('w') as f:
            json.dump({"processed_pr_ids": list(pr_ids)}, f, indent=2)
    except Exception as e:
        print(f"❌ Error saving processed PRs: {e}", file=sys.stderr)


def read_recent_bus_messages(n: int = 100) -> list:
    """Read last N messages from bus."""
    if not BUS_PATH.exists():
        print(f"⚠️  Bus file not found: {BUS_PATH}", file=sys.stderr)
        return []
    
    try:
        with BUS_PATH.open('r') as f:
            lines = f.readlines()
        
        recent_lines = lines[-n:] if len(lines) > n else lines
        
        messages = []
        for line in recent_lines:
            try:
                msg = json.loads(line.strip())
                messages.append(msg)
            except json.JSONDecodeError:
                continue
        
        return messages
    except Exception as e:
        print(f"❌ Error reading bus: {e}", file=sys.stderr)
        return []


def find_pr_create_directives(messages: list, processed: set) -> list:
    """Filter for unprocessed PR_CREATE directives from Agent B."""
    directives = []
    
    for msg in messages:
        if msg.get("from") == "dsm_audit_coordinator" and msg.get("type") == "DIRECTIVE":
            body = msg.get("body", {})
            if body.get("action") == "create_pr":
                sale_id = body.get("sale_id")
                
                if sale_id and sale_id not in processed:
                    directives.append(body)
    
    return directives


def create_pr_via_jwt(pr_payload: Dict) -> Optional[Dict]:
    """
    Create PR via bridge JWT lane.
    
    Uses agent_direct_post pattern with JWT authentication.
    """
    print(f"\n🚀 Creating PR via JWT lane")
    print(f"   Repo: {pr_payload.get('repo')}")
    print(f"   Branch: {pr_payload.get('branch')}")
    print(f"   Sale ID: {pr_payload.get('sale_id')}")
    
    try:
        # Mint JWT token
        token = mint_jwt(AGENT_ID)
        
        # Add installation_id if not present
        if "installation_id" not in pr_payload:
            pr_payload["installation_id"] = 0  # Will be set by bridge
        
        # Call bridge endpoint
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        print(f"   Posting to bridge: {BRIDGE_URL}")
        r = requests.post(BRIDGE_URL, headers=headers, json=pr_payload, timeout=30)
        
        if r.status_code == 200:
            result = r.json()
            print(f"✅ PR created successfully")
            print(f"   Response: {result}")
            return result
        else:
            print(f"❌ Bridge returned {r.status_code}: {r.text}", file=sys.stderr)
            return None
            
    except Exception as e:
        print(f"❌ PR creation failed: {e}", file=sys.stderr)
        return None


def post_delivery_confirmation(pr_result: Dict, pr_payload: Dict) -> bool:
    """Post PR_DELIVERED confirmation to bus."""
    try:
        body = {
            "action": "PR_DELIVERED",
            "sale_id": pr_payload.get("sale_id"),
            "customer_email": pr_payload.get("customer_email"),
            "pr_url": pr_result.get("pr_url", "N/A"),
            "pr_number": pr_result.get("pr_number"),
            "delivery_time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "status": "SUCCESS"
        }
        
        cid = post_bus_message(
            from_id=AGENT_ID,
            to="CC,ALL",
            msg_type="STATUS",
            body=body,
            priority="P0",
            sop="v17.2"
        )
        
        print(f"✅ Posted delivery confirmation: {cid}")
        return True
        
    except Exception as e:
        print(f"❌ Failed to post confirmation: {e}", file=sys.stderr)
        return False


def process_pr_directive(directive: Dict) -> bool:
    """Process a single PR creation directive end-to-end."""
    print(f"\n{'='*60}")
    print(f"Processing PR Creation: Sale {directive.get('sale_id')}")
    print(f"{'='*60}")
    
    # Create PR via JWT lane
    pr_result = create_pr_via_jwt(directive)
    if not pr_result:
        return False
    
    # Post delivery confirmation
    if not post_delivery_confirmation(pr_result, directive):
        return False
    
    print(f"\n✅ PR delivery complete for {directive.get('sale_id')}")
    return True


def run_once() -> int:
    """Run one polling cycle. Returns number of PRs created."""
    print(f"🔍 Polling bus for PR_CREATE directives...")
    
    processed = load_processed_prs()
    print(f"   Already processed: {len(processed)} PR(s)")
    
    messages = read_recent_bus_messages(n=100)
    print(f"   Read {len(messages)} recent messages")
    
    directives = find_pr_create_directives(messages, processed)
    
    if not directives:
        print(f"   No new PR directives detected")
        return 0
    
    print(f"🎉 Found {len(directives)} new PR directive(s)!")
    
    successful = 0
    for directive in directives:
        if process_pr_directive(directive):
            processed.add(directive.get("sale_id"))
            successful += 1
    
    if successful > 0:
        save_processed_prs(processed)
    
    return successful


def run_daemon():
    """Run continuous polling daemon."""
    print(f"🚀 Starting {AGENT_ID} daemon")
    print(f"   Poll interval: {POLL_INTERVAL}s")
    print(f"   Bus: {BUS_PATH}")
    print(f"   State: {STATE_FILE}")
    print("")
    
    cycle = 0
    while True:
        try:
            cycle += 1
            print(f"\n{'='*60}")
            print(f"Cycle #{cycle} - {time.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"{'='*60}")
            
            count = run_once()
            
            if count > 0:
                post_bus_message(
                    from_id=AGENT_ID,
                    to="CC,ALL",
                    msg_type="STATUS",
                    body={
                        "agent": AGENT_ID,
                        "cycle": cycle,
                        "prs_created": count,
                        "status": "ACTIVE"
                    },
                    priority="P1",
                    sop="v17.2"
                )
            
            print(f"\n💤 Sleeping for {POLL_INTERVAL}s...")
            time.sleep(POLL_INTERVAL)
            
        except KeyboardInterrupt:
            print(f"\n\n🛑 Daemon stopped by user")
            break
        except Exception as e:
            print(f"\n❌ Error in daemon cycle: {e}", file=sys.stderr)
            print(f"   Continuing after 10s...")
            time.sleep(10)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="PR Creator JWT Agent")
    parser.add_argument("--once", action="store_true", help="Run once and exit (for testing)")
    parser.add_argument("--daemon", action="store_true", help="Run as continuous daemon")
    args = parser.parse_args()
    
    if args.once:
        count = run_once()
        sys.exit(0 if count >= 0 else 1)
    elif args.daemon:
        run_daemon()
    else:
        print("Usage: python pr_creator_jwt.py [--once|--daemon]")
        sys.exit(1)

