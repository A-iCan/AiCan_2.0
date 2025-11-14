import os
import re
import json
import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any

import requests

GITHUB_API_BASE = "https://api.github.com"
REPO = "A-iCan/AiCan_2.0"
ISSUE_NUMBER = 525
RUN_LABEL = "r001"  # bump this for each coordination loop run

def iso_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def gh_headers() -> Dict[str, str]:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GITHUB_TOKEN env var is required")
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }

def fetch_issue_comments(repo: str, issue_number: int) -> List[Dict[str, Any]]:
    url = f"{GITHUB_API_BASE}/repos/{repo}/issues/{issue_number}/comments"
    headers = gh_headers()
    comments = []
    params = {"per_page": 100, "page": 1}
    while True:
        resp = requests.get(url, headers=headers, params=params)
        resp.raise_for_status()
        batch = resp.json()
        comments.extend(batch)
        if "next" not in resp.links:
            break
        params["page"] += 1
    return comments

def extract_bus_blocks(body: str) -> List[str]:
    """
    Return list of fenced code blocks that might contain bus JSONL.
    """
    # Match ```bus ... ``` or bare ``` ... ```
    pattern = re.compile(r"```(?:bus)?\n(.*?)```", re.DOTALL)
    return pattern.findall(body or "")

def parse_bus_jsonl(block: str) -> List[Dict[str, Any]]:
    messages = []
    for line in block.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            messages.append(obj)
        except json.JSONDecodeError:
            # skip non-json lines in the block
            continue
    return messages

def is_message_for_cg(msg: Dict[str, Any]) -> bool:
    if msg.get("schema") != "v3":
        return False
    if msg.get("kind") != "message":
        return False
    if msg.get("to") != "CG":
        return False
    return True

def gather_existing_cg_replies(messages: List[Dict[str, Any]]) -> set:
    """
    Collect idempotency_keys of CG replies to avoid duplicates.
    """
    keys = set()
    for msg in messages:
        if msg.get("schema") != "v3":
            continue
        if msg.get("kind") != "message":
            continue
        if msg.get("from") != "CG":
            continue
        ik = msg.get("idempotency_key")
        if ik:
            keys.add(ik)
    return keys

def derive_original_id(msg: Dict[str, Any]) -> str:
    # Prefer explicit message_id or idempotency_key
    return (
        msg.get("message_id")
        or msg.get("idempotency_key")
        or f"unknown-{uuid.uuid4()}"
    )

def build_cg_reply(
    original: Dict[str, Any],
    existing_reply_keys: set,
    run_label: str,
) -> Dict[str, Any]:
    original_id = derive_original_id(original)
    # deterministic idempotency key for this reply
    idempotency_key = f"cg:reply:{original_id}:{run_label}"
    if idempotency_key in existing_reply_keys:
        return None

    now = iso_now()
    correlation_id = str(uuid.uuid4())
    pointers = original.get("pointers") or []
    body = original.get("body") or {}
    directive = body.get("directive")
    summary = body.get("summary") or ""

    # ---------- CG ANALYSIS STUB ----------
    # This is where you'd actually think, or call out to Claude Code,
    # or run other tools. For now, we just produce a structured stub.
    decision = "integrate" if directive or "monet" in summary.lower() else "keep"
    analysis_notes = (
        "Stub analysis: decision based on presence of directive/monetization hints. "
        "Replace this with real adversarial/scientific/programmer-mode reasoning."
    )
    # ---------- END STUB ----------

    reply = {
        "schema": "v3",
        "kind": "message",
        "from": "CG",
        "to": original.get("from") or "bus",
        "role": "assistant",
        "priority": original.get("priority") or "medium",
        "correlation_id": correlation_id,
        "idempotency_key": idempotency_key,
        "pointers": pointers,
        "timestamp": now,
        "channel": original.get("channel") or f"issue-{ISSUE_NUMBER}",
        "body": {
            "in_reply_to": original_id,
            "decision": decision,
            "notes": analysis_notes,
            "meta": {
                "run_label": run_label,
                "original_priority": original.get("priority"),
                "original_correlation_id": original.get("correlation_id"),
            },
        },
    }
    return reply

def build_status_message(
    processed_ids: List[str],
    skipped_ids: List[str],
    run_label: str,
) -> Dict[str, Any]:
    now = iso_now()
    correlation_id = str(uuid.uuid4())
    return {
        "schema": "v3",
        "kind": "status",
        "from": "CG",
        "to": "bus",
        "priority": "low",
        "correlation_id": correlation_id,
        "idempotency_key": f"cg:status:issue-{ISSUE_NUMBER}:{run_label}",
        "pointers": [
            f"https://github.com/{REPO}/issues/{ISSUE_NUMBER}"
        ],
        "timestamp": now,
        "channel": f"issue-{ISSUE_NUMBER}",
        "body": {
            "cycle": run_label,
            "processed": processed_ids,
            "skipped": skipped_ids,
            "errors": [],
            "summary": f"Processed {len(processed_ids)} CG-directed messages on issue #{ISSUE_NUMBER}.",
        },
    }

def build_cg_relay_payload(
    directive_messages: List[Dict[str, Any]],
    run_label: str,
) -> Dict[str, Any]:
    """
    Payload to send to /api/cg-relay which then triggers repository_dispatch.
    Note: this assumes your backend knows how to map this into GitHub's API.
    """
    return {
        "schema": "v3",
        "from": "CG",
        "to": "cg-relay",
        "priority": "medium",
        "correlation_id": str(uuid.uuid4()),
        "idempotency_key": f"cg:relay:issue-{ISSUE_NUMBER}:{run_label}",
        "pointers": [
            f"https://github.com/{REPO}/issues/{ISSUE_NUMBER}"
        ],
        "timestamp": iso_now(),
        "body": {
            "repo": REPO,
            "issue_number": ISSUE_NUMBER,
            "event_type": "coordination-dispatch",
            "directive_message_ids": [
                derive_original_id(m) for m in directive_messages
            ],
            "meta": {
                "run_label": run_label
            }
        }
    }

def maybe_post_to_cg_relay(payload: Dict[str, Any]) -> None:
    url = os.environ.get("CG_RELAY_URL")
    token = os.environ.get("CG_RELAY_TOKEN")
    if not url or not token:
        # No-op if not configured
        return
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    resp = requests.post(url, headers=headers, data=json.dumps(payload))
    resp.raise_for_status()

def main() -> None:
    comments = fetch_issue_comments(REPO, ISSUE_NUMBER)

    all_bus_msgs: List[Dict[str, Any]] = []
    for c in comments:
        blocks = extract_bus_blocks(c.get("body") or "")
        for block in blocks:
            all_bus_msgs.extend(parse_bus_jsonl(block))

    existing_reply_keys = gather_existing_cg_replies(all_bus_msgs)

    cg_targets = [m for m in all_bus_msgs if is_message_for_cg(m)]
    processed_ids = []
    skipped_ids = []
    new_replies: List[Dict[str, Any]] = []

    for msg in cg_targets:
        reply = build_cg_reply(msg, existing_reply_keys, RUN_LABEL)
        original_id = derive_original_id(msg)
        if reply is None:
            skipped_ids.append(original_id)
            continue
        processed_ids.append(original_id)
        new_replies.append(reply)

    status_msg = build_status_message(processed_ids, skipped_ids, RUN_LABEL)

    # Optional: identify which messages contain DIRECTIVEs
    directive_msgs = [
        m for m in cg_targets
        if (m.get("body") or {}).get("directive")
    ]
    cg_relay_payload = build_cg_relay_payload(directive_msgs, RUN_LABEL)

    # Optional POST to /api/cg-relay
    maybe_post_to_cg_relay(cg_relay_payload)

    # Emit what you should paste back to Issue #525 as a comment:
    print("=== BEGIN BUS BLOCK TO POST TO ISSUE #525 ===")
    print("```bus")
    for reply in new_replies:
        print(json.dumps(reply, separators=(",", ":")))
    print(json.dumps(status_msg, separators=(",", ":")))
    print("```")
    print("=== END BUS BLOCK TO POST TO ISSUE #525 ===\n")

    # Emit cg-relay payload for inspection
    print("=== CG-RELAY PAYLOAD (for /api/cg-relay) ===")
    print(json.dumps(cg_relay_payload, indent=2))
    print("=== END CG-RELAY PAYLOAD ===")

if __name__ == "__main__":
    main()
