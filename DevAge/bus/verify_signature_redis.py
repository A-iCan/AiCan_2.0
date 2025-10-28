#!/usr/bin/env python3
"""
Drop-in variant of verify_signature that uses Redis for replay protection.
Needs: pip install redis (or vendor the module).
Env:
  REDIS_URL (default redis://localhost:6379/0)
  BRIDGE_HMAC_SECRET (required)
  VERIFY_TS_TOLERANCE_S (default 300)
  VERIFY_ALLOW_CLOCK_SKEW_S (default 60)
  VERIFY_REPLAY_TTL_S (default 3600)
"""
from __future__ import annotations
import argparse, base64, hashlib, hmac, json, os, sys
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple
import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
HMAC_SECRET = os.getenv("BRIDGE_HMAC_SECRET", "")
TS_TOL = int(os.getenv("VERIFY_TS_TOLERANCE_S", "300"))
SKEW = int(os.getenv("VERIFY_ALLOW_CLOCK_SKEW_S", "60"))
TTL = int(os.getenv("VERIFY_REPLAY_TTL_S", "3600"))

def canonical(obj: Dict[str, Any]) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def compute_hmac(payload: str, secret: str) -> bytes:
    return hmac.new(secret.encode(), payload.encode("utf-8"), hashlib.sha256).digest()

def normalize_sig(sig: Dict[str, Any]) -> Tuple[str, str]:
    fmt = sig.get("format") or "hex"
    if "hmac" in sig: val = sig["hmac"]
    elif "hmac_hex" in sig: val = sig["hmac_hex"]
    else: raise ValueError("missing hmac")
    return fmt, val

def verify_hmac_env(env: Dict[str, Any], secret: str) -> bool:
    sig = env.get("signature");  fmt, got = normalize_sig(sig)
    clone = dict(env); clone.pop("signature", None)
    expect_raw = compute_hmac(canonical(clone), secret)
    expect = base64.b64encode(expect_raw).decode("ascii") if fmt == "b64" else expect_raw.hex()
    return hmac.compare_digest(expect, str(got))

def verify_ts(env: Dict[str, Any]) -> bool:
    ts = env.get("ts") or env.get("timestamp")
    if not ts: return False
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return False
    now = datetime.now(timezone.utc)
    if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
    delta = abs((now - dt).total_seconds())
    if delta > (TS_TOL + SKEW): return False
    if (dt - now).total_seconds() > SKEW: return False
    return True

def sig_hex(env: Dict[str, Any]) -> str:
    fmt, val = normalize_sig(env.get("signature", {}))
    return base64.b64decode(val).hex() if fmt == "b64" else val.lower()

def verify_envelope(env: Dict[str, Any], r: redis.Redis, secret: str) -> Tuple[bool, Optional[str]]:
    if not verify_ts(env): return False, "timestamp-freshness-failed"
    if not verify_hmac_env(env, secret): return False, "signature-mismatch"
    cid = env.get("correlation_id") or "no-cid"
    s = sig_hex(env)
    key = f"seen:{cid}:{s}"
    # set if not exists with TTL → replay if already present
    if not r.set(name=key, value="1", ex=TTL, nx=True):
        return False, "replay-detected"
    return True, None

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd")
    sf = sub.add_parser("verify-file"); sf.add_argument("path")
    ss = sub.add_parser("verify-stdin")
    args = ap.parse_args()

    if not HMAC_SECRET:
        print("BRIDGE_HMAC_SECRET is required", file=sys.stderr); return 1
    r = redis.from_url(REDIS_URL)

    def handle_obj(obj: Dict[str, Any]) -> int:
        ok, reason = verify_envelope(obj, r, HMAC_SECRET)
        if ok: print(json.dumps({"ok": True, "cid": obj.get("correlation_id")})); return 0
        print(json.dumps({"ok": False, "reason": reason})); return 2

    if args.cmd == "verify-file":
        with open(args.path, "r", encoding="utf-8") as f:
            data = f.read().strip()
        # accept single JSON or JSONL
        if data.startswith("{"):
            return handle_obj(json.loads(data))
        rc = 0
        for line in data.splitlines():
            s = line.strip()
            if not s: continue
            rc |= handle_obj(json.loads(s))
        return rc
    if args.cmd == "verify-stdin":
        data = sys.stdin.read().strip()
        return handle_obj(json.loads(data))
    ap.print_help(); return 1

if __name__ == "__main__":
    sys.exit(main())

