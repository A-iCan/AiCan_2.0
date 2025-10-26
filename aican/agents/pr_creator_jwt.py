#!/usr/bin/env python3
"""
Agent C: PR Creator (JWT Lane)
Purpose: Receive PR_CREATE directives, mint JWT, call bridge to create PR
Pattern: Event-driven (triggered by Agent B)

Part of the Red Team Blocker #2 solution for end-to-end customer journey.
"""
import json
import os
import sys
import time
import jwt
import requests
from pathlib import Path
from typing import Dict, List, Optional

# Import outbox writer for posting results
sys.path.insert(0, str(Path(__file__).parent.parent))
from agents.io.outbox_writer import post_bus_message

AGENT_ID = "pr_creator_jwt"
BUS_PATH = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
STATE_FILE = Path("/Users/nguythe/AiCan_2.0/aican/agents/created_prs.json")

# Configuration (from environment or defaults)
BRIDGE_URL = os.environ.get("BRIDGE_URL", "http://localhost:3001/agent")
PRIVATE_KEY_PATH = os.environ.get("SERVICE_JWT_PRIVATE_KEY_PATH", "/Users/nguythe/DevAge/.secrets/service_jwt_private.pem")
INSTALLATION_ID = os.environ.get("GITHUB_INSTALLATION_ID", "0")


def load_created_prs() -> set:
    """Load set of already-created PRs to avoid duplicates."""
    if not STATE_FILE.exists():
        return set()
    try:
        with STATE_FILE.open('r') as f:
            data = json.load(f)
            return set(data.get("created_pr_sale_ids", []))
    except Exception as e:
        print(f"⚠️  Warning: Could not load created PRs: {e}", file=sys.stderr)
        return set()


def save_created_prs(sale_ids: set) -> None:
    """Save created PR sale IDs to state file."""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        with STATE_FILE.open('w') as f:
            json.dump({"created_pr_sale_ids": list(sale_ids)}, f, indent=2)
    except Exception as e:
        print(f"❌ Error saving created PRs: {e}", file=sys.stderr)


def read_recent_bus_messages(n: int = 100) -> List[Dict]:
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


def find_pr_create_directives(messages: List[Dict], processed: set) -> List[Dict]:
    """Filter for unprocessed PR_CREATE directives."""
    directives = []
    
    for msg in messages:
        # Check if this is a PR_CREATE from Agent B
        if (msg.get("from") == "dsm_audit_coordinator" and 
            msg.get("to") == AGENT_ID and 
            msg.get("type") == "DIRECTIVE"):
            
            body = msg.get("body", {})
            if body.get("action") == "create_pr":
                sale_id = body.get("sale_id")
                
                # Skip if already processed
                if sale_id and sale_id not in processed:
                    directives.append(body)
    
    return directives


def mint_jwt() -> str:
    """Mint JWT for bridge authentication."""
    try:
        with open(PRIVATE_KEY_PATH, 'r') as f:
            private_key = f.read()
    except FileNotFoundError:
        raise RuntimeError(f"Private key not found: {PRIVATE_KEY_PATH}")
    
    now = int(time.time())
    payload = {
        "iss": "AiCan-Service",
        "sub": AGENT_ID,
        "aud": "AiCan-Bridge",
        "agent_id": AGENT_ID,
        "iat": now - 10,
        "exp": now + 300
    }
    return jwt.encode(payload, private_key, algorithm="RS256")


def create_pr_via_bridge(directive: Dict) -> Optional[Dict]:
    """Create PR by calling bridge JWT endpoint."""
    print(f"\n📤 Creating PR via bridge JWT lane...")
    print(f"   Repo: {directive.get('repo')}")
    print(f"   Branch: {directive.get('branch')}")
    
    try:
        # Mint JWT
        token = mint_jwt()
        
        # Prepare bridge request
        bridge_payload = {
            "action": "create_pr",
            "repo": directive.get("repo"),
            "branch": directive.get("branch"),
            "files": directive.get("files", {}),
            "title": directive.get("title"),
            "body": directive.get("body"),
            "installation_id": int(INSTALLATION_ID)
        }
        
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        # Call bridge
        print(f"   Bridge URL: {BRIDGE_URL}")
        r = requests.post(BRIDGE_URL, headers=headers, json=bridge_payload, timeout=30)
        
        if r.status_code == 200:
            result = r.json()
            print(f"✅ PR created successfully!")
            print(f"   PR Number: {result.get('pr_number')}")
            print(f"   PR URL: {result.get('pr_url')}")
            return result
        else:
            print(f"❌ Bridge returned {r.status_code}: {r.text}", file=sys.stderr)
            return None
            
    except Exception as e:
        print(f"❌ Error creating PR: {e}", file=sys.stderr)
        return None


def run_once() -> int:
    """Run one processing cycle. Returns number of PRs created."""
    print(f"🔍 Checking bus for PR_CREATE directives...")
    
    # Load created PRs
    processed = load_created_prs()
    print(f"   Already created: {len(processed)} PR(s)")
    
    # Read recent bus messages
    messages = read_recent_bus_messages(n=100)
    print(f"   Read {len(messages)} recent messages")
    
    # Find new PR create directives
    directives = find_pr_create_directives(messages, processed)
    
    if not directives:
        print(f"   No new PR_CREATE directives detected")
        return 0
    
    print(f"🎯 Found {len(directives)} new PR_CREATE directive(s)!")
    
    # Process each directive
    successful = 0
    for directive in directives:
        sale_id = directive.get("sale_id")
        print(f"\n{'='*60}")
        print(f"Processing PR creation for sale {sale_id}")
        print(f"{'='*60}")
        
        # Create PR via bridge
        result = create_pr_via_bridge(directive)
        
        if result:
            processed.add(sale_id)
            successful += 1
            
            # Post delivery confirmation
            post_bus_message(
                from_id=AGENT_ID,
                to="CC,ALL",
                msg_type="STATUS",
                body={
                    "agent": AGENT_ID,
                    "action": "PR_DELIVERED",
                    "sale_id": sale_id,
                    "pr_number": result.get("pr_number"),
                    "pr_url": result.get("pr_url"),
                    "customer_email": directive.get("customer_email"),
                    "status": "DELIVERED"
                },
                priority="P0",
                sop="v17.2"
            )
    
    # Save updated processed list
    if successful > 0:
        save_created_prs(processed)
        print(f"\n✅ Created {successful} PR(s)")
    
    return successful


def run_daemon():
    """Run continuous event-driven daemon."""
    print(f"🚀 Starting {AGENT_ID} daemon")
    print(f"   Bridge: {BRIDGE_URL}")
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
            
            print(f"\n💤 Sleeping for 60s...")
            time.sleep(60)
            
        except KeyboardInterrupt:
            print(f"\n\n🛑 Daemon stopped by user")
            break
        except Exception as e:
            print(f"\n❌ Error in daemon cycle: {e}", file=sys.stderr)
            print(f"   Continuing after 10s...")
            time.sleep(10)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="PR Creator Agent (JWT Lane)")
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

