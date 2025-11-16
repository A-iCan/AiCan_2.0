#!/usr/bin/env python3
"""
Agent A: Gumroad Sale Listener
Purpose: Monitor bus for GUMROAD_SALE events and trigger audit workflow
Pattern: Continuous polling daemon (60s interval)

Part of the Red Team Blocker #2 solution for end-to-end customer journey.
"""
import json
import time
import sys
from pathlib import Path
from typing import Dict, List, Optional
from uuid import uuid4

# Paths
BUS_PATH = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
STATE_FILE = Path("/Users/nguythe/AiCan_2.0/aican/agents/processed_sales.json")

# Import outbox writer for posting triggers
sys.path.insert(0, str(Path(__file__).parent.parent))
from agents.io.outbox_writer import post_bus_message
from aican.domain import new_lead, new_opportunity
from aican.utils.scientific_notebook_logger import ScientificNotebookLogger

AGENT_ID = "gumroad_sale_listener"
POLL_INTERVAL = 60  # seconds
logger = ScientificNotebookLogger()


def load_processed_sales() -> set:
    """Load set of already-processed sale IDs to avoid duplicates."""
    if not STATE_FILE.exists():
        return set()
    try:
        with STATE_FILE.open('r') as f:
            data = json.load(f)
            return set(data.get("processed_sale_ids", []))
    except Exception as e:
        print(f"⚠️  Warning: Could not load processed sales: {e}", file=sys.stderr)
        return set()


def save_processed_sales(sale_ids: set) -> None:
    """Save processed sale IDs to state file."""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        with STATE_FILE.open('w') as f:
            json.dump({"processed_sale_ids": list(sale_ids)}, f, indent=2)
    except Exception as e:
        print(f"❌ Error saving processed sales: {e}", file=sys.stderr)


def read_recent_bus_messages(n: int = 100) -> List[Dict]:
    """Read last N messages from bus."""
    if not BUS_PATH.exists():
        print(f"⚠️  Bus file not found: {BUS_PATH}", file=sys.stderr)
        return []
    
    try:
        with BUS_PATH.open('r') as f:
            lines = f.readlines()
        
        # Take last N lines
        recent_lines = lines[-n:] if len(lines) > n else lines
        
        messages = []
        for line in recent_lines:
            try:
                msg = json.loads(line.strip())
                messages.append(msg)
            except json.JSONDecodeError:
                continue  # Skip malformed lines
        
        return messages
    except Exception as e:
        print(f"❌ Error reading bus: {e}", file=sys.stderr)
        return []


def find_gumroad_sales(messages: List[Dict], processed: set) -> List[Dict]:
    """Filter for unprocessed GUMROAD_SALE events."""
    sales = []
    
    for msg in messages:
        # Check if this is a GUMROAD_SALE event
        if msg.get("from") == "GUMROAD_WEBHOOK" and msg.get("type") == "TELEMETRY":
            body = msg.get("body", {})
            if body.get("action") == "SALE":
                sale_id = body.get("sale_id")
                
                # Skip if already processed
                if sale_id and sale_id not in processed:
                    sales.append({
                        "sale_id": sale_id,
                        "email": body.get("email"),
                        "product_id": body.get("product_id"),
                        "price": body.get("price"),
                        "repo_url": body.get("repo_url"),
                        "storybook_url": body.get("storybook_url"),
                        "timestamp": msg.get("ts")
                    })
    
    return sales


def trigger_audit(sale: Dict) -> bool:
    """Post AUDIT_TRIGGER message to bus for Agent B."""
    try:
        correlation_id = f"gumroad-{sale['sale_id']}-{uuid4().hex[:8]}"

        # Create canonical records for meta-learning and downstream agents
        lead = new_lead(sale.get("email") or f"{sale['sale_id']}@unknown.local", name=None, source="gumroad_sale").with_metadata("product_id", sale.get("product_id"))
        opp = new_opportunity(lead.id, stage="qualified", product_sku=sale.get("product_id"), probability=0.6)

        # Log activity for TAA with correlation
        logger.log_activity(
            agent_id=AGENT_ID,
            action_type="GUMROAD_SALE_INTake",
            action_detail=f"sale_id={sale['sale_id']}",
            status="success",
            result={"lead": lead.serialize(), "opportunity": opp.serialize(), "price": sale.get("price")},
            correlation_id=correlation_id,
        )

        body = {
            "action": "START_AUDIT",
            "sale_id": sale["sale_id"],
            "repo_url": sale.get("repo_url"),
            "storybook_url": sale.get("storybook_url"),
            "customer_email": sale.get("email"),
            "product_id": sale.get("product_id"),
            "price": sale.get("price"),
            "timestamp": sale.get("timestamp"),
            "lead": lead.serialize(),
            "opportunity": opp.serialize(),
        }
        
        cid = post_bus_message(
            from_id=AGENT_ID,
            to="dsm_audit_coordinator",
            msg_type="DIRECTIVE",
            body=body,
            priority="P0",
            sop="v17.2"
        )
        
        # Log dispatch
        logger.log_activity(
            agent_id=AGENT_ID,
            action_type="AUDIT_TRIGGER_DISPATCHED",
            action_detail=f"sale_id={sale['sale_id']}",
            status="communicated",
            result={"bus_correlation_id": cid},
            correlation_id=correlation_id,
        )

        print(f"✅ Triggered audit for sale {sale['sale_id']}: {cid}")
        return True
        
    except Exception as e:
        print(f"❌ Failed to trigger audit for {sale['sale_id']}: {e}", file=sys.stderr)
        return False


def run_once() -> int:
    """Run one polling cycle. Returns number of sales processed."""
    print(f"🔍 Polling bus for GUMROAD_SALE events...")
    
    # Load processed sales
    processed = load_processed_sales()
    print(f"   Already processed: {len(processed)} sale(s)")
    
    # Read recent bus messages
    messages = read_recent_bus_messages(n=100)
    print(f"   Read {len(messages)} recent messages")
    
    # Find new sales
    new_sales = find_gumroad_sales(messages, processed)
    
    if not new_sales:
        print(f"   No new sales detected")
        return 0
    
    print(f"🎉 Found {len(new_sales)} new sale(s)!")
    
    # Process each sale
    successful = 0
    for sale in new_sales:
        print(f"\n📦 Processing sale: {sale['sale_id']}")
        print(f"   Customer: {sale.get('email')}")
        print(f"   Repo: {sale.get('repo_url')}")
        
        if trigger_audit(sale):
            processed.add(sale["sale_id"])
            successful += 1
    
    # Save updated processed list
    if successful > 0:
        save_processed_sales(processed)
        print(f"\n✅ Processed {successful} new sale(s)")
    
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
                # Post status update to bus
                post_bus_message(
                    from_id=AGENT_ID,
                    to="CC,ALL",
                    msg_type="STATUS",
                    body={
                        "agent": AGENT_ID,
                        "cycle": cycle,
                        "sales_processed": count,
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
    
    parser = argparse.ArgumentParser(description="Gumroad Sale Listener Agent")
    parser.add_argument("--once", action="store_true", help="Run once and exit (for testing)")
    parser.add_argument("--daemon", action="store_true", help="Run as continuous daemon")
    args = parser.parse_args()
    
    if args.once:
        count = run_once()
        sys.exit(0 if count >= 0 else 1)
    elif args.daemon:
        run_daemon()
    else:
        print("Usage: python gumroad_sale_listener.py [--once|--daemon]")
        sys.exit(1)

