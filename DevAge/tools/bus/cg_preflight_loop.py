#!/usr/bin/env python3
"""
CG Preflight Loop - Minimal enforcement of Bus v3 protocol

Uses existing Bus v3 infrastructure (BusClientV3, BusMessageV3) to enforce:
1. READ_UNREAD (from Team Bus Issue #525)
2. ACK (acknowledge tasks)
3. EXECUTE_TASKS (route to existing scripts)
4. RE-READ (check for updates)
5. POST_STATUS (close the loop)

This is NOT new infrastructure - it's enforcement/wiring of existing Bus v3.

Authority: SOP v25.2 § Agent Coordination Pattern
Correlation ID: cg-preflight-enforcement-20251120
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Use existing Bus v3 infrastructure (KEEP - don't rebuild!)
try:
    from aican.orchestrator.bus_schema_v3 import (
        Actor,
        BusMessageV3,
        MessageType,
        Priority,
        create_status_message,
    )
    from aican.orchestrator.bus_client import BusClientV3, get_bus_client_v3
    BUS_V3_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  Bus v3 not available: {e}")
    print("   Install: pip install -r requirements.txt")
    BUS_V3_AVAILABLE = False

# State tracking (local file, simple)
STATE_DIR = Path.home() / ".aican_state"
STATE_FILE = STATE_DIR / "cg_last_seen.json"
STATE_DIR.mkdir(parents=True, exist_ok=True)

# Team Bus configuration
TEAM_BUS_REPO = os.environ.get("GITHUB_REPO", "A-iCan/AiCan_2.0")
TEAM_BUS_ISSUE = int(os.environ.get("TEAM_BUS_ISSUE_NUMBER", "525"))


def load_last_seen() -> Dict[str, Any]:
    """Load last seen state for CG."""
    if not STATE_FILE.exists():
        return {"last_seen_comment_id": None, "last_seen_ts": None}
    try:
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {"last_seen_comment_id": None, "last_seen_ts": None}


def save_last_seen(comment_id: int, ts: str) -> None:
    """Save last seen state."""
    try:
        with open(STATE_FILE, "w") as f:
            json.dump({"last_seen_comment_id": comment_id, "last_seen_ts": ts}, f)
    except Exception as e:
        print(f"⚠️  Failed to save state: {e}")


def parse_bus_fenced_comments(comments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Parse bus-fenced JSON blocks from GitHub comments.
    
    Looks for ```bus ... ``` blocks and extracts JSON.
    """
    import re
    
    bus_messages = []
    bus_pattern = re.compile(r'```bus\s*\n(.*?)\n```', re.DOTALL)
    
    for comment in comments:
        body = comment.get("body", "")
        matches = bus_pattern.findall(body)
        for match in matches:
            try:
                msg_data = json.loads(match.strip())
                msg_data["comment_id"] = comment.get("id")
                msg_data["comment_url"] = comment.get("url")
                msg_data["author"] = comment.get("author", {}).get("login", "unknown")
                msg_data["created_at"] = comment.get("createdAt")
                bus_messages.append(msg_data)
            except json.JSONDecodeError:
                continue
    
    return bus_messages


def filter_unread_for_cg(
    messages: List[Dict[str, Any]], 
    last_seen_id: Optional[int]
) -> tuple[List[Dict[str, Any]], Optional[int]]:
    """
    Filter messages for CG actor and unread status.
    
    Returns:
        (unread_messages, max_comment_id)
    """
    unread = []
    max_id = last_seen_id or 0
    
    for msg in messages:
        comment_id = msg.get("comment_id", 0)
        
        # Skip if already seen
        if last_seen_id is not None and comment_id <= last_seen_id:
            continue
        
        # Filter by target (CG or ALL)
        to = msg.get("to", [])
        if isinstance(to, str):
            to = [to]
        
        if "CG" not in to and "ALL" not in to:
            continue
        
        unread.append(msg)
        max_id = max(max_id, comment_id)
    
    return unread, (max_id if unread else last_seen_id)


def execute_bus_task(task_body: Dict[str, Any]) -> Dict[str, Any]:
    """
    Map bus DIRECTIVE/TASK to concrete script execution.
    
    Routes to existing scripts:
    - RUN_MONETIZATION_SPRINT → scripts/monetization_sprint.py
    - RUN_SCIENTIFIC_PRUNER_DRY_RUN → scripts/scientific_pruner.py --dry-run
    - etc.
    """
    task_type = task_body.get("task_type") or task_body.get("type")
    details = task_body.get("details", {})
    started_at = datetime.now(timezone.utc).isoformat()
    
    result = {"status": "ignored", "error": None, "output": None}
    
    # Route to existing scripts (INTEGRATE - don't rebuild)
    if task_type == "RUN_MONETIZATION_SPRINT":
        try:
            proc = subprocess.run(
                [sys.executable, "scripts/monetization_sprint.py"],
                capture_output=True,
                text=True,
                timeout=300,
                cwd=Path.cwd(),
            )
            result = {
                "status": "ok" if proc.returncode == 0 else "error",
                "error": proc.stderr[:500] if proc.returncode != 0 else None,
                "output": proc.stdout[:1000],
                "return_code": proc.returncode,
            }
        except subprocess.TimeoutExpired:
            result = {"status": "error", "error": "Timeout after 300s"}
        except Exception as e:
            result = {"status": "error", "error": str(e)}
    
    elif task_type == "RUN_SCIENTIFIC_PRUNER_DRY_RUN":
        try:
            proc = subprocess.run(
                [sys.executable, "scripts/scientific_pruner.py", "--dry-run"],
                capture_output=True,
                text=True,
                timeout=300,
                cwd=Path.cwd(),
            )
            result = {
                "status": "ok" if proc.returncode == 0 else "error",
                "error": proc.stderr[:500] if proc.returncode != 0 else None,
                "output": proc.stdout[:1000],
                "return_code": proc.returncode,
            }
        except subprocess.TimeoutExpired:
            result = {"status": "error", "error": "Timeout after 300s"}
        except Exception as e:
            result = {"status": "error", "error": str(e)}
    
    elif task_type in ("DIRECTIVE", "TASK"):
        # Generic directive - log but don't execute (needs specific mapping)
        result = {
            "status": "ignored",
            "error": f"Task type '{task_type}' needs specific mapping",
            "note": "Add mapping in execute_bus_task()",
        }
    
    finished_at = datetime.now(timezone.utc).isoformat()
    result.update({
        "task_type": task_type,
        "started_at": started_at,
        "finished_at": finished_at,
        "details": details,
    })
    
    return result


def cg_preflight_once() -> bool:
    """
    One full preflight loop for CG actor.
    
    Returns:
        True if work was performed, False if no unread messages
    """
    if not BUS_V3_AVAILABLE:
        print("❌ Bus v3 not available - cannot run preflight")
        return False
    
    # Load state
    state = load_last_seen()
    last_seen_id = state.get("last_seen_comment_id")
    
    # Get bus client (uses existing BusClientV3)
    try:
        bus = get_bus_client_v3(
            issue_number=TEAM_BUS_ISSUE,
            actor=Actor.CG,
            repo=TEAM_BUS_REPO,
        )
    except Exception as e:
        print(f"❌ Failed to get bus client: {e}")
        print("   Falling back to gh CLI...")
        # Fallback to gh CLI (like post_coordination_loop.py)
        return cg_preflight_via_gh_cli(last_seen_id)
    
    # 1) READ_UNREAD: Fetch comments and parse bus-fenced messages
    try:
        comments = bus.fetch_comments()
        bus_msgs = parse_bus_fenced_comments(comments)
        unread, max_id = filter_unread_for_cg(bus_msgs, last_seen_id)
    except Exception as e:
        print(f"⚠️  Failed to fetch via BusClientV3: {e}")
        return cg_preflight_via_gh_cli(last_seen_id)
    
    if not unread:
        print("ℹ️  No unread bus messages for CG")
        return False
    
    print(f"📥 Found {len(unread)} unread messages for CG")
    
    # 2) ACK: Acknowledge each message
    for msg in unread:
        corr_id = msg.get("correlation_id") or f"cg-ack-{msg.get('comment_id', 'unknown')}"
        
        ack_msg = create_status_message(
            actor=Actor.CG,
            correlation_id=corr_id,
            stage="preflight.ack",
            result="ack",
            summary=f"CG received: {msg.get('summary', msg.get('body', 'task'))[:100]}",
        )
        
        try:
            bus.post_message(ack_msg)
            print(f"✅ ACK posted for {corr_id}")
        except Exception as e:
            print(f"⚠️  Failed to post ACK: {e}")
    
    # 3) EXECUTE_TASKS: Execute DIRECTIVE/TASK messages
    task_results = []
    for msg in unread:
        msg_type = msg.get("type")
        if msg_type not in ("DIRECTIVE", "TASK"):
            continue
        
        print(f"🔧 Executing task: {msg.get('summary', msg.get('task_type', 'unknown'))}")
        result = execute_bus_task(msg)
        task_results.append({
            "correlation_id": msg.get("correlation_id"),
            "task_type": msg.get("task_type"),
            "result": result,
        })
        
        if result["status"] == "ok":
            print(f"✅ Task completed: {result.get('task_type')}")
        else:
            print(f"⚠️  Task failed: {result.get('error', 'unknown error')}")
    
    # 4) RE-READ: Quick check for high-priority updates
    try:
        follow_up_comments = bus.fetch_comments(limit=10)  # Last 10 comments
        follow_up_msgs = parse_bus_fenced_comments(follow_up_comments)
        follow_up_unread, _ = filter_unread_for_cg(follow_up_msgs, max_id)
        if follow_up_unread:
            print(f"📥 Found {len(follow_up_unread)} follow-up messages (will process in next cycle)")
    except Exception:
        pass  # Non-fatal
    
    # 5) POST_STATUS: Aggregate status message
    status_summary = {
        "total_unread": len(unread),
        "tasks_executed": len(task_results),
        "task_results": task_results,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    
    status_msg = create_status_message(
        actor=Actor.CG,
        correlation_id=f"cg-status-{int(datetime.now(timezone.utc).timestamp())}",
        stage="execution.complete",
        result="ok" if all(r["result"]["status"] == "ok" for r in task_results) else "partial",
        summary=f"CG preflight complete: {len(task_results)} tasks executed",
        metadata={"status": status_summary},
    )
    
    try:
        bus.post_message(status_msg)
        print(f"✅ STATUS posted: {status_msg.correlation_id}")
    except Exception as e:
        print(f"⚠️  Failed to post STATUS: {e}")
    
    # Persist last_seen
    if max_id is not None:
        save_last_seen(max_id, datetime.now(timezone.utc).isoformat())
    
    return True


def cg_preflight_via_gh_cli(last_seen_id: Optional[int]) -> bool:
    """
    Fallback: Use gh CLI directly (like post_coordination_loop.py).
    
    This is the pattern used in existing bus tools when BusClientV3 is unavailable.
    """
    import subprocess
    
    try:
        # Fetch comments via gh CLI
        result = subprocess.run(
            [
                "gh", "issue", "view", str(TEAM_BUS_ISSUE),
                "-R", TEAM_BUS_REPO,
                "--json", "comments"
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        
        if result.returncode != 0:
            print(f"⚠️  gh CLI failed: {result.stderr[:200]}")
            return False
        
        comments_data = json.loads(result.stdout)
        comments = comments_data.get("comments", [])
        
        # Parse and filter
        bus_msgs = parse_bus_fenced_comments(comments)
        unread, max_id = filter_unread_for_cg(bus_msgs, last_seen_id)
        
        if not unread:
            print("ℹ️  No unread messages (gh CLI mode)")
            return False
        
        print(f"📥 Found {len(unread)} unread messages (gh CLI mode)")
        
        # Post ACK via gh CLI
        for msg in unread:
            corr_id = msg.get("correlation_id") or f"cg-ack-{msg.get('comment_id', 'unknown')}"
            ack_payload = {
                "schema": "v3",
                "type": "STATUS",
                "priority": "P1",
                "actor": "CG",
                "correlation_id": corr_id,
                "stage": "preflight.ack",
                "result": "ack",
                "summary": f"CG received: {msg.get('summary', 'task')[:100]}",
            }
            
            bus_fence = f"```bus\n{json.dumps(ack_payload, indent=2)}\n```"
            
            subprocess.run(
                [
                    "gh", "issue", "comment", str(TEAM_BUS_ISSUE),
                    "-R", TEAM_BUS_REPO,
                    "--body", bus_fence
                ],
                capture_output=True,
                timeout=15,
            )
        
        # Execute tasks (same as above)
        task_results = []
        for msg in unread:
            if msg.get("type") in ("DIRECTIVE", "TASK"):
                result = execute_bus_task(msg)
                task_results.append({
                    "correlation_id": msg.get("correlation_id"),
                    "result": result,
                })
        
        # Post STATUS via gh CLI
        status_payload = {
            "schema": "v3",
            "type": "STATUS",
            "priority": "P1",
            "actor": "CG",
            "correlation_id": f"cg-status-{int(datetime.now(timezone.utc).timestamp())}",
            "stage": "execution.complete",
            "result": "ok" if all(r["result"]["status"] == "ok" for r in task_results) else "partial",
            "summary": f"CG preflight complete: {len(task_results)} tasks executed",
            "metadata": {"task_results": task_results},
        }
        
        bus_fence = f"```bus\n{json.dumps(status_payload, indent=2)}\n```"
        
        subprocess.run(
            [
                "gh", "issue", "comment", str(TEAM_BUS_ISSUE),
                "-R", TEAM_BUS_REPO,
                "--body", bus_fence
            ],
            capture_output=True,
            timeout=15,
        )
        
        if max_id is not None:
            save_last_seen(max_id, datetime.now(timezone.utc).isoformat())
        
        return True
    
    except Exception as e:
        print(f"❌ gh CLI fallback failed: {e}")
        return False


if __name__ == "__main__":
    print("=" * 80)
    print("CG Preflight Loop - Bus v3 Enforcement")
    print("=" * 80)
    print()
    
    did_work = cg_preflight_once()
    
    if did_work:
        print()
        print("✅ Preflight loop completed")
    else:
        print()
        print("ℹ️  No work to perform")

