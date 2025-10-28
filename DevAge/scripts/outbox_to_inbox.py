#!/usr/bin/env python3
"""
Materialize agent outbox JSONL lines into signed directive files for the Bridge inbox.

Enhancements:
- Adds ts (ISO8601Z), nonce (uuid4), source and lane to each envelope.
- Supports HMAC signing in hex or base64 (env SIGN_FORMAT)
- --dry-run option: prints actions but does not write files.
- Idempotent: skips writing files that already exist (by correlation_id or nonce).
- Keeps canonicalization stable (sort_keys + separators) to match verifier's canonical().

Usage:
  BRIDGE_HMAC_SECRET="shh" python3 DevAge/scripts/outbox_to_inbox.py        # run write mode
  SIGN_FORMAT=b64 python3 DevAge/scripts/outbox_to_inbox.py --dry-run     # dry-run with base64 signatures
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import hmac
import json
import os
import pathlib
import sys
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

# Outbox path used by agents (existing)
OUTBOX = pathlib.Path("DevAge/bus/outbox/github_directives.jsonl")
# Where publisher materializes signed JSON files for the inbox processor
INBOX_DIR = pathlib.Path("bridge/inbox")
MAX_LINES = int(os.getenv("OUTBOX_MAX_LINES", "50"))
HMAC_SECRET = os.getenv("BRIDGE_HMAC_SECRET", "")
SIGN_FORMAT = os.getenv("SIGN_FORMAT", "hex").lower()  # 'hex' or 'b64'
SOURCE = os.getenv("PUBLISHER_SOURCE", "publisher/v22")
LANE = os.getenv("PUBLISHER_LANE", "hmac")

def iso_now_z() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def tail_lines(p: pathlib.Path, n: int) -> List[str]:
    buf: List[str] = []
    if not p.exists():
        return buf
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            s = line.rstrip("\n")
            buf.append(s)
            if len(buf) > n:
                buf.pop(0)
    return buf

def canonical(o: Dict[str, Any]) -> str:
    # Must match verifier canonicalization exactly: sort keys, compact separators
    return json.dumps(o, sort_keys=True, separators=(",",":"), ensure_ascii=False)

def compute_hmac(payload: str, secret: str) -> str:
    mac = hmac.new(secret.encode(), payload.encode("utf-8"), hashlib.sha256).digest()
    if SIGN_FORMAT == "b64":
        return base64.b64encode(mac).decode("ascii")
    return mac.hex()

def sign(envelope: Dict[str, Any]) -> Dict[str, Any]:
    if not HMAC_SECRET:
        raise SystemExit("Missing BRIDGE_HMAC_SECRET (set env var)")
    # clone and canonicalize payload without signature
    clone = dict(envelope)
    clone.pop("signature", None)
    payload = canonical(clone)
    h = compute_hmac(payload, HMAC_SECRET)
    envelope["signature"] = {"alg":"HMAC-SHA256", "hmac": h, "format": SIGN_FORMAT}
    return envelope

def safe_write(path: pathlib.Path, data: str, dry_run: bool) -> bool:
    if path.exists():
        return False
    if dry_run:
        print(f"[DRY-RUN] would write {path}")
        return True
    path.write_text(data, encoding="utf-8")
    return True

def enrich_message(msg: Dict[str, Any]) -> Dict[str, Any]:
    # Add idempotent/envelope fields if missing
    if "ts" not in msg:
        msg["ts"] = iso_now_z()
    if "source" not in msg:
        msg["source"] = SOURCE
    if "lane" not in msg:
        msg["lane"] = LANE
    if "nonce" not in msg:
        msg["nonce"] = str(uuid.uuid4())
    return msg

def is_directive_shape(msg: Dict[str, Any]) -> bool:
    # Minimal required keys for directive materializer (be permissive; Bridge will run strict policy)
    if msg.get("type") not in {"DIRECTIVE", "GH_DIRECTIVE", "VAR"}:
        return False
    # require body or target_path
    if not msg.get("body") and not msg.get("target_path"):
        return False
    return True

def main() -> None:
    parser = argparse.ArgumentParser(description="Materialize outbox -> bridge/inbox directives (publisher)")
    parser.add_argument("--dry-run", action="store_true", help="Do not write files; only show actions")
    parser.add_argument("--max-lines", type=int, default=MAX_LINES, help="Number of tail lines to consider from outbox")
    args = parser.parse_args()

    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    lines = tail_lines(OUTBOX, args.max_lines)
    made = 0
    skipped = 0
    invalid = 0

    for raw in lines:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except Exception:
            invalid += 1
            continue
        if not is_directive_shape(msg):
            skipped += 1
            continue
        # enrich envelope with ts/source/lane/nonce
        msg = enrich_message(msg)
        # choose filename using correlation_id if present, otherwise nonce
        cid = (msg.get("correlation_id") or msg.get("nonce") or f"cid-{int(time.time())}").replace("/", "-")
        filename = f"{cid}.json"
        out = INBOX_DIR / filename
        # if already signed, keep signature; else sign
        env = msg if "signature" in msg else sign(msg)
        # idempotency: skip if file exists
        if out.exists():
            skipped += 1
            continue
        content = json.dumps(env, ensure_ascii=False, indent=2)
        wrote = safe_write(out, content, args.dry_run)
        if wrote:
            made += 1

    print(f"Materialized: {made}, Skipped: {skipped}, Invalid lines: {invalid}")

if __name__ == "__main__":
    main()
