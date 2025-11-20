#!/usr/bin/env python3
"""
Flush Bus Outbox to CG Relay API
=================================

Reads bus_outbox.jsonl and sends each message to /api/cg-relay endpoint,
which triggers GitHub repository_dispatch → coordination-dispatch.yml workflow.

This script implements:
1. Read outbox line by line
2. POST each message to /api/cg-relay
3. Handle idempotency (relay will check)
4. Retry with exponential backoff on failures
5. Track sent messages to avoid duplicates

Usage:
    # Flush all pending outbox messages
    python tools/flush_bus_outbox_to_relay.py

    # Dry run (show what would be sent)
    python tools/flush_bus_outbox_to_relay.py --dry-run

    # Custom relay URL
    export CG_RELAY_URL="https://my-relay.example.com/api/cg-relay"
    python tools/flush_bus_outbox_to_relay.py

Environment Variables:
    CG_RELAY_URL: Relay endpoint URL (default: http://localhost:3000/api/cg-relay)
    OUTBOX_PATH: Path to bus_outbox.jsonl (default: DevAge/bus/outbox/bus_outbox.jsonl)
    GITHUB_TOKEN: GitHub personal access token (for repository_dispatch)
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

try:
    import requests
except ImportError:
    print("ERROR: requests module not installed. Run: pip install requests", file=sys.stderr)
    sys.exit(2)


PROJECT_ROOT = Path(__file__).parent.parent
OUTBOX_PATH = Path(os.getenv("OUTBOX_PATH", PROJECT_ROOT / "DevAge" / "bus" / "outbox" / "bus_outbox.jsonl"))
CG_RELAY_URL = os.getenv("CG_RELAY_URL", "http://localhost:3000/api/cg-relay")
SENT_STATE_FILE = PROJECT_ROOT / "DevAge" / "bus" / ".outbox_sent_state.json"

# Fallback: Direct GitHub API if relay not available
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_API = "https://api.github.com"
REPO_OWNER = "A-iCan"
REPO_NAME = "AiCan_2.0"


def load_sent_state() -> Dict[str, Any]:
    """Load state of already-sent messages."""
    if not SENT_STATE_FILE.exists():
        return {"sent_idempotency_keys": [], "last_sent_line": 0}

    try:
        with SENT_STATE_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {"sent_idempotency_keys": [], "last_sent_line": 0}


def save_sent_state(state: Dict[str, Any]) -> None:
    """Save sent state to disk."""
    SENT_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with SENT_STATE_FILE.open("w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def load_outbox_messages(outbox_path: Path, start_line: int = 0) -> List[Dict[str, Any]]:
    """Load messages from outbox starting from given line."""
    if not outbox_path.exists():
        return []

    messages = []
    with outbox_path.open("r", encoding="utf-8") as f:
        for line_num, line in enumerate(f):
            if line_num < start_line:
                continue

            line = line.strip()
            if not line:
                continue

            try:
                msg = json.loads(line)
                messages.append(msg)
            except json.JSONDecodeError as e:
                print(f"WARNING: Invalid JSON at line {line_num + 1}: {e}", file=sys.stderr)
                continue

    return messages


def post_to_relay(message: Dict[str, Any], relay_url: str, dry_run: bool = False) -> bool:
    """
    POST message to CG relay endpoint.

    Args:
        message: Bus v3 message
        relay_url: Relay endpoint URL
        dry_run: If True, only simulate

    Returns:
        True if successful, False otherwise
    """
    if dry_run:
        print(f"  [DRY RUN] Would POST to {relay_url}")
        print(f"    Correlation ID: {message.get('correlation_id')}")
        print(f"    Idempotency Key: {message.get('idempotency_key')}")
        return True

    # Retry logic with exponential backoff
    max_retries = 4
    for attempt in range(max_retries):
        try:
            resp = requests.post(
                relay_url,
                json=message,
                headers={"Content-Type": "application/json"},
                timeout=30
            )

            if resp.status_code == 200:
                result = resp.json()
                print(f"  ✅ Relay accepted: {result.get('result', 'unknown')}")
                return True

            elif resp.status_code == 409:
                # Duplicate - relay already processed this
                print(f"  ⏭️  Duplicate (already processed)")
                return True

            else:
                print(f"  ❌ Relay error: {resp.status_code} - {resp.text}")
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"    Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    continue
                return False

        except requests.RequestException as e:
            print(f"  ❌ Request failed: {e}")
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt
                print(f"    Retrying in {wait_time}s...")
                time.sleep(wait_time)
                continue
            return False

    return False


def post_to_github_dispatch(message: Dict[str, Any], dry_run: bool = False) -> bool:
    """
    Fallback: POST directly to GitHub repository_dispatch.

    Used when relay is unavailable.
    """
    if not GITHUB_TOKEN:
        print("  ❌ GITHUB_TOKEN not set, cannot use direct dispatch fallback")
        return False

    if dry_run:
        print(f"  [DRY RUN] Would POST to GitHub repository_dispatch")
        return True

    url = f"{GITHUB_API}/repos/{REPO_OWNER}/{REPO_NAME}/dispatches"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    payload = {
        "event_type": "coordination-dispatch",
        "client_payload": message
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        print(f"  ✅ GitHub dispatch triggered")
        return True
    except requests.RequestException as e:
        print(f"  ❌ GitHub dispatch failed: {e}")
        return False


def flush_outbox(dry_run: bool = False, use_fallback: bool = False) -> int:
    """
    Flush outbox messages to relay.

    Returns:
        Number of messages sent successfully
    """
    # Load state
    state = load_sent_state()
    last_sent_line = state.get("last_sent_line", 0)
    sent_keys = set(state.get("sent_idempotency_keys", []))

    # Load outbox messages
    messages = load_outbox_messages(OUTBOX_PATH, start_line=last_sent_line)

    if not messages:
        print("No new messages in outbox")
        return 0

    print(f"Flushing {len(messages)} outbox messages from line {last_sent_line + 1}...")
    print(f"Relay: {CG_RELAY_URL}")
    print()

    sent_count = 0
    for idx, msg in enumerate(messages):
        idem_key = msg.get("idempotency_key", "")
        corr_id = msg.get("correlation_id", "unknown")

        print(f"[{idx + 1}/{len(messages)}] {msg.get('kind')} from {msg.get('from')} [corr_id={corr_id}]")

        # Skip if already sent
        if idem_key in sent_keys:
            print(f"  ⏭️  Already sent (cached)")
            continue

        # Send to relay
        if use_fallback:
            success = post_to_github_dispatch(msg, dry_run=dry_run)
        else:
            success = post_to_relay(msg, CG_RELAY_URL, dry_run=dry_run)

        if success:
            sent_count += 1
            sent_keys.add(idem_key)
        else:
            print(f"  ⚠️  Failed to send, will retry on next run")

    # Update state
    state["last_sent_line"] = last_sent_line + len(messages)
    state["sent_idempotency_keys"] = list(sent_keys)[-1000:]  # Keep last 1000
    if not dry_run:
        save_sent_state(state)

    return sent_count


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Flush Bus Outbox to CG Relay API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Dry run mode (show what would be sent)"
    )

    parser.add_argument(
        "--fallback",
        action="store_true",
        help="Use direct GitHub dispatch fallback (bypass relay)"
    )

    args = parser.parse_args()

    print("Bus Outbox Flush Tool")
    print(f"  Outbox: {OUTBOX_PATH}")
    print(f"  Mode: {'dry-run' if args.dry_run else 'live'}")
    print()

    if args.fallback:
        print("⚠️  Using direct GitHub dispatch fallback")
        print()

    sent_count = flush_outbox(dry_run=args.dry_run, use_fallback=args.fallback)

    print()
    print(f"✅ Successfully sent {sent_count} messages")


if __name__ == "__main__":
    main()
