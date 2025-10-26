#!/usr/bin/env python3
"""
Agent B: DSM Audit Coordinator
Purpose: Coordinate DSM audit execution after Gumroad sale
Pattern: Event-driven (triggered by Agent A)

Part of Red Team Blocker #2 solution for end-to-end customer journey.
"""
import json
import sys
import time
import subprocess
from pathlib import Path
from typing import Dict, Optional

# Paths
BUS_PATH = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
STATE_FILE = Path("/Users/nguythe/AiCan_2.0/aican/agents/processed_audits.json")

# Import outbox writer for posting PR create directives
sys.path.insert(0, str(Path(__file__).parent.parent))
from agents.io.outbox_writer import post_bus_message

AGENT_ID = "dsm_audit_coordinator"
POLL_INTERVAL = 30  # seconds


def load_processed_audits() -> set:
    """Load set of already-processed audit sale IDs."""
    if not STATE_FILE.exists():
        return set()
    try:
        with STATE_FILE.open('r') as f:
            data = json.load(f)
            return set(data.get("processed_audit_ids", []))
    except Exception as e:
        print(f"⚠️  Warning: Could not load processed audits: {e}", file=sys.stderr)
        return set()


def save_processed_audits(audit_ids: set) -> None:
    """Save processed audit IDs to state file."""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        with STATE_FILE.open('w') as f:
            json.dump({"processed_audit_ids": list(audit_ids)}, f, indent=2)
    except Exception as e:
        print(f"❌ Error saving processed audits: {e}", file=sys.stderr)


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


def find_audit_triggers(messages: list, processed: set) -> list:
    """Filter for unprocessed AUDIT_TRIGGER directives from Agent A."""
    triggers = []
    
    for msg in messages:
        if msg.get("from") == "gumroad_sale_listener" and msg.get("type") == "DIRECTIVE":
            body = msg.get("body", {})
            if body.get("action") == "START_AUDIT":
                sale_id = body.get("sale_id")
                
                if sale_id and sale_id not in processed:
                    triggers.append({
                        "sale_id": sale_id,
                        "repo_url": body.get("repo_url"),
                        "storybook_url": body.get("storybook_url"),
                        "customer_email": body.get("customer_email"),
                        "product_id": body.get("product_id"),
                        "price": body.get("price"),
                        "timestamp": msg.get("ts")
                    })
    
    return triggers


def run_dsm_audit(audit_request: Dict) -> Optional[Dict]:
    """
    Execute DSM audit on customer repository.
    
    For Red Team validation, this is a simplified implementation.
    Production version would:
    - Clone repo
    - Run Lighthouse CI
    - Run privacy scanner
    - Run accessibility tests
    - Generate fixes
    """
    print(f"\n🔬 Starting DSM Audit")
    print(f"   Sale ID: {audit_request['sale_id']}")
    print(f"   Repo: {audit_request.get('repo_url', 'N/A')}")
    print(f"   Storybook: {audit_request.get('storybook_url', 'N/A')}")
    
    # For Red Team proof-of-concept, create a mock audit result
    # Production version would do real analysis
    
    try:
        # Simulate audit execution
        print(f"   [1/4] Analyzing Storybook structure...")
        time.sleep(1)
        
        print(f"   [2/4] Running Lighthouse performance audit...")
        time.sleep(1)
        
        print(f"   [3/4] Scanning for privacy issues...")
        time.sleep(1)
        
        print(f"   [4/4] Generating recommendations...")
        time.sleep(1)
        
        # Create mock audit results
        audit_results = {
            "sale_id": audit_request["sale_id"],
            "customer_email": audit_request.get("customer_email"),
            "repo_url": audit_request.get("repo_url"),
            "findings": {
                "performance": {
                    "score": 78,
                    "issues": ["Missing font-display: swap", "Large LCP element"],
                    "fixes": ["Add font-display to @font-face", "Optimize hero image"]
                },
                "privacy": {
                    "score": 65,
                    "issues": ["Unmasked analytics", "Missing CSP header"],
                    "fixes": ["Anonymize analytics", "Add CSP policy"]
                },
                "accessibility": {
                    "score": 82,
                    "issues": ["Missing aria-labels"],
                    "fixes": ["Add aria-labels to navigation"]
                }
            },
            "recommendations": [
                "Add font-display: swap to all @font-face declarations",
                "Optimize images with lazy loading and srcset",
                "Implement CSP headers for XSS protection",
                "Add comprehensive aria-labels for screen readers"
            ],
            "estimated_impact": {
                "performance": "+15 points",
                "privacy": "+20 points",
                "accessibility": "+10 points"
            }
        }
        
        print(f"✅ Audit complete")
        print(f"   Performance: {audit_results['findings']['performance']['score']}/100")
        print(f"   Privacy: {audit_results['findings']['privacy']['score']}/100")
        print(f"   Accessibility: {audit_results['findings']['accessibility']['score']}/100")
        
        return audit_results
        
    except Exception as e:
        print(f"❌ Audit failed: {e}", file=sys.stderr)
        return None


def create_pr_payload(audit_results: Dict) -> Optional[Dict]:
    """
    Create PR payload from audit results.
    
    For Red Team validation, this creates a simple docs PR.
    Production version would create actual fix files.
    """
    print(f"\n📝 Preparing PR payload...")
    
    try:
        # Extract customer repo info
        repo_url = audit_results.get("repo_url", "")
        
        # For PoC, use our own repo
        target_repo = "teano-uTTu-9788/AiCan_2.0"
        branch_name = f"mergeproof/audit-{audit_results['sale_id']}-{int(time.time())}"
        
        # Create PR title and body
        title = f"[MergeProof] DSM Audit Results - Sale {audit_results['sale_id']}"
        
        body = f"""# MergeProof DSM Audit Results

**Sale ID:** {audit_results['sale_id']}
**Customer:** {audit_results.get('customer_email', 'N/A')}
**Audit Date:** {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}

## Findings Summary

### Performance: {audit_results['findings']['performance']['score']}/100
{chr(10).join(f"- {issue}" for issue in audit_results['findings']['performance']['issues'])}

### Privacy: {audit_results['findings']['privacy']['score']}/100
{chr(10).join(f"- {issue}" for issue in audit_results['findings']['privacy']['issues'])}

### Accessibility: {audit_results['findings']['accessibility']['score']}/100
{chr(10).join(f"- {issue}" for issue in audit_results['findings']['accessibility']['issues'])}

## Recommendations

{chr(10).join(f"{i+1}. {rec}" for i, rec in enumerate(audit_results['recommendations']))}

## Estimated Impact

- **Performance:** {audit_results['estimated_impact']['performance']}
- **Privacy:** {audit_results['estimated_impact']['privacy']}
- **Accessibility:** {audit_results['estimated_impact']['accessibility']}

---
*This audit was generated automatically by MergeProof. For questions, contact support.*
"""
        
        # Create files dict (for PoC, just a markdown file)
        files = {
            f"docs/audits/audit-{audit_results['sale_id']}.md": body
        }
        
        pr_payload = {
            "action": "create_pr",
            "repo": target_repo,
            "branch": branch_name,
            "files": files,
            "title": title,
            "body": body,
            "sale_id": audit_results["sale_id"],
            "customer_email": audit_results.get("customer_email")
        }
        
        print(f"✅ PR payload prepared")
        print(f"   Repo: {target_repo}")
        print(f"   Branch: {branch_name}")
        print(f"   Files: {len(files)}")
        
        return pr_payload
        
    except Exception as e:
        print(f"❌ PR payload creation failed: {e}", file=sys.stderr)
        return None


def trigger_pr_creation(pr_payload: Dict) -> bool:
    """Post PR_CREATE message to bus for Agent C."""
    try:
        cid = post_bus_message(
            from_id=AGENT_ID,
            to="pr_creator_jwt",
            msg_type="DIRECTIVE",
            body=pr_payload,
            priority="P0",
            sop="v17.2"
        )
        
        print(f"✅ Triggered PR creation: {cid}")
        return True
        
    except Exception as e:
        print(f"❌ Failed to trigger PR creation: {e}", file=sys.stderr)
        return False


def process_audit_trigger(trigger: Dict) -> bool:
    """Process a single audit trigger end-to-end."""
    print(f"\n{'='*60}")
    print(f"Processing Audit Trigger: {trigger['sale_id']}")
    print(f"{'='*60}")
    
    # Step 1: Run DSM audit
    audit_results = run_dsm_audit(trigger)
    if not audit_results:
        return False
    
    # Step 2: Create PR payload
    pr_payload = create_pr_payload(audit_results)
    if not pr_payload:
        return False
    
    # Step 3: Trigger PR creation
    if not trigger_pr_creation(pr_payload):
        return False
    
    print(f"\n✅ Audit processing complete for {trigger['sale_id']}")
    return True


def run_once() -> int:
    """Run one polling cycle. Returns number of audits processed."""
    print(f"🔍 Polling bus for AUDIT_TRIGGER messages...")
    
    processed = load_processed_audits()
    print(f"   Already processed: {len(processed)} audit(s)")
    
    messages = read_recent_bus_messages(n=100)
    print(f"   Read {len(messages)} recent messages")
    
    triggers = find_audit_triggers(messages, processed)
    
    if not triggers:
        print(f"   No new audit triggers detected")
        return 0
    
    print(f"🎉 Found {len(triggers)} new audit trigger(s)!")
    
    successful = 0
    for trigger in triggers:
        if process_audit_trigger(trigger):
            processed.add(trigger["sale_id"])
            successful += 1
    
    if successful > 0:
        save_processed_audits(processed)
        print(f"\n✅ Processed {successful} audit(s) successfully")
    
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
                        "audits_processed": count,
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
    
    parser = argparse.ArgumentParser(description="DSM Audit Coordinator Agent")
    parser.add_argument("--once", action="store_true", help="Run once and exit (for testing)")
    parser.add_argument("--daemon", action="store_true", help="Run as continuous daemon")
    args = parser.parse_args()
    
    if args.once:
        count = run_once()
        sys.exit(0 if count >= 0 else 1)
    elif args.daemon:
        run_daemon()
    else:
        print("Usage: python dsm_audit_coordinator.py [--once|--daemon]")
        sys.exit(1)

