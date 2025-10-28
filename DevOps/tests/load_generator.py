#!/usr/bin/env python3
"""
Load generator for the Agent Outbox (creates JSONL lines).
- Writes to DevAge/bus/outbox/github_directives.jsonl (append).
- Can sign messages using BRIDGE_HMAC_SECRET (hex or b64) to produce VALID directives.
- Options:
    --count N        number of lines (default 100)
    --rate R         lines/second (default 50)
    --prefix P       correlation_id prefix (default "exp")
    --type T         message type: DIRECTIVE|GH_DIRECTIVE (default DIRECTIVE)
    --sign           sign messages with BRIDGE_HMAC_SECRET (if set)
    --format hex|b64 signature format (default hex)
    --dry-run        print sample lines but do not write
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import hmac
import json
import os
import pathlib
import random
import string
import sys
import time
import uuid
from datetime import datetime, timezone
from typing import Dict

OUTBOX = pathlib.Path("DevAge/bus/outbox/github_directives.jsonl")

def iso_now_z():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def canonical(o: Dict) -> str:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def compute_hmac(payload: str, secret: str, fmt: str) -> str:
    mac = hmac.new(secret.encode(), payload.encode("utf-8"), hashlib.sha256).digest()
    return base64.b64encode(mac).decode("ascii") if fmt == "b64" else mac.hex()

def random_body(i: int) -> Dict:
    return {"action": "noop", "idx": i, "payload": ''.join(random.choices(string.ascii_letters+string.digits, k=32))}

def make_message(i: int, args) -> Dict:
    corr = f"{args.prefix}-{i}-{uuid.uuid4().hex[:8]}"
    msg = {
        "ts": iso_now_z(),
        "sender_id": args.sender or "load-generator",
        "type": args.msg_type,
        "correlation_id": corr,
        "nonce": str(uuid.uuid4()),
        "source": "science/loadgen",
        "lane": "hmac" if args.sign else "none",
        "target_path": args.target or "DevAge/bus/outbox/test",
        "body": random_body(i),
    }
    return msg

def sign_if_needed(msg: Dict, secret: str, fmt: str) -> Dict:
    if not secret:
        return msg
    clone = dict(msg)
    clone.pop("signature", None)
    payload = canonical(clone)
    h = compute_hmac(payload, secret, fmt)
    msg["signature"] = {"alg":"HMAC-SHA256","hmac": h, "format": fmt}
    return msg

def append_line(path: pathlib.Path, line: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--rate", type=float, default=50.0)
    ap.add_argument("--prefix", default="exp")
    ap.add_argument("--type", dest="msg_type", default="DIRECTIVE")
    ap.add_argument("--sign", action="store_true")
    ap.add_argument("--format", default="hex", choices=["hex","b64"])
    ap.add_argument("--sender", default=None)
    ap.add_argument("--target", default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    secret = os.getenv("BRIDGE_HMAC_SECRET", "")
    if args.sign and not secret:
        print("BRIDGE_HMAC_SECRET not set; cannot sign. Either set env or remove --sign", file=sys.stderr)
        sys.exit(2)

    interval = 1.0 / max(args.rate, 0.0001)
    print(f"Producing {args.count} lines -> {OUTBOX} (dry-run={args.dry_run}) at ~{args.rate} r/s")
    for i in range(1, args.count + 1):
        msg = make_message(i, args)
        if args.sign:
            msg = sign_if_needed(msg, secret, args.format)
        line = json.dumps(msg, ensure_ascii=False)
        if args.dry_run:
            print(line)
        else:
            append_line(OUTBOX, line)
        time.sleep(interval)

if __name__ == "__main__":
    main()

