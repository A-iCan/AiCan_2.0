#!/usr/bin/env python3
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
from datetime import datetime, timezone
from typing import Any, Dict, List

OUTBOX = pathlib.Path(os.getenv("OUTBOX_FILE", "DevAge/bus/outbox/bus_outbox.jsonl"))
INBOX_DIR = pathlib.Path("DevAge/bridge/inbox")  # aligned to repo workflow
MAX_LINES = int(os.getenv("OUTBOX_MAX_LINES", "50"))
HMAC_SECRET = os.getenv("BRIDGE_HMAC_SECRET", "")
SIGN_FORMAT = os.getenv("SIGN_FORMAT", "hex").lower()  # 'hex' | 'b64'


def tail_lines(p: pathlib.Path, n: int) -> List[str]:
    buf: List[str] = []
    if not p.exists():
        return buf
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            buf.append(line.rstrip("\n"))
            if len(buf) > n:
                buf.pop(0)
    return buf


def canonical(o: Dict[str, Any]) -> str:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_hmac(payload: str, secret: str) -> str:
    mac = hmac.new(secret.encode(), payload.encode("utf-8"), hashlib.sha256).digest()
    return base64.b64encode(mac).decode("ascii") if SIGN_FORMAT == "b64" else mac.hex()


def sign(envelope: Dict[str, Any]) -> Dict[str, Any]:
    if not HMAC_SECRET:
        raise SystemExit("Missing BRIDGE_HMAC_SECRET (env)")

    # Add timestamp if not present (required by verifier)
    if "ts" not in envelope and "timestamp" not in envelope:
        envelope["ts"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    clone = dict(envelope)
    clone.pop("signature", None)
    payload = canonical(clone)
    h = compute_hmac(payload, HMAC_SECRET)
    envelope["signature"] = {"alg": "HMAC-SHA256", "hmac": h, "format": SIGN_FORMAT}
    return envelope


def safe_write(path: pathlib.Path, data: str, dry_run: bool) -> bool:
    if path.exists():
        return False
    if dry_run:
        print(f"[DRY-RUN] would write {path}")
        return True
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")
    return True


def is_directive_shape(msg: Dict[str, Any]) -> bool:
    need = ("type", "target_path", "body")
    return all(k in msg for k in need) and msg.get("type") in {"DIRECTIVE", "GH_DIRECTIVE", "VAR"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-lines", type=int, default=MAX_LINES)
    args = ap.parse_args()

    lines = tail_lines(OUTBOX, args.max_lines)
    made = skipped = invalid = 0
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        try:
            msg = json.loads(s)
        except Exception:
            invalid += 1
            continue
        if not is_directive_shape(msg):
            skipped += 1
            continue
        env = msg if "signature" in msg else sign(msg)
        cid = (msg.get("correlation_id") or f"cid-{int(time.time())}").replace("/", "-")
        out = INBOX_DIR / f"{cid}.json"
        content = json.dumps(env, ensure_ascii=False, indent=2)
        if safe_write(out, content, args.dry_run):
            made += 1
        else:
            skipped += 1
    print(f"Materialized: {made}, Skipped: {skipped}, Invalid lines: {invalid}")


if __name__ == "__main__":
    main()
