#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import pathlib
import sqlite3
import sys
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, Optional, Tuple

DB_PATH = os.getenv("VERIFY_DB_PATH", "DevAge/bus/verify.db")
HMAC_SECRET = os.getenv("BRIDGE_HMAC_SECRET", "")
TIMESTAMP_TOLERANCE_S = int(os.getenv("VERIFY_TS_TOLERANCE_S", "300"))
REPLAY_TTL_S = int(os.getenv("VERIFY_REPLAY_TTL_S", "3600"))
ALLOW_CLOCK_SKEW_S = int(os.getenv("VERIFY_ALLOW_CLOCK_SKEW_S", "60"))
REPLAY_BACKEND = os.getenv("VERIFY_REPLAY_BACKEND", "sqlite")  # sqlite|redis
METRICS_PORT = int(os.getenv("VERIFY_METRICS_PORT", "9108"))

# --- metrics (no external deps) ---
METRICS = {
    ("verify_total", "ok"): 0,
    ("verify_total", "fail"): 0,
}
REASON_KEYS = {}


def metric_inc_ok():
    METRICS[("verify_total", "ok")] += 1


def metric_inc_fail(reason: str):
    METRICS[("verify_total", "fail")] += 1
    REASON_KEYS[reason] = REASON_KEYS.get(reason, 0) + 1


class MetricsHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/metrics":
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4")
        self.end_headers()
        lines = []
        lines.append("# HELP aican_bridge_verify_total Total envelopes verified")
        lines.append("# TYPE aican_bridge_verify_total counter")
        for (name, label), val in METRICS.items():
            lines.append(f'aican_bridge_{name}{{result="{label}"}} {val}')
        lines.append("# HELP aican_bridge_verify_reason_total Failures by reason")
        lines.append("# TYPE aican_bridge_verify_reason_total counter")
        for reason, count in REASON_KEYS.items():
            lines.append(f'aican_bridge_verify_reason_total{{reason="{reason}"}} {count}')
        self.wfile.write(("\n".join(lines) + "\n").encode("utf-8"))


def serve_metrics():
    HTTPServer(("0.0.0.0", METRICS_PORT), MetricsHandler).serve_forever()


# --- sqlite backend ---
CREATE_SQL = """
CREATE TABLE IF NOT EXISTS seen (id INTEGER PRIMARY KEY AUTOINCREMENT, correlation_id TEXT, signature_hash TEXT, created_at INTEGER);
CREATE INDEX IF NOT EXISTS idx_seen_corr_sig ON seen(correlation_id, signature_hash);
"""


def db_connect(path: str = DB_PATH) -> sqlite3.Connection:
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p), isolation_level=None, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.executescript(CREATE_SQL)
    return conn


# --- utils ---
def canonical(obj: Dict[str, Any]) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_hmac_from_payload(payload: str, secret: str) -> bytes:
    return hmac.new(secret.encode(), payload.encode("utf-8"), hashlib.sha256).digest()


def normalize_signature_field(sig_obj: Dict[str, Any]) -> Tuple[str, str]:
    if not isinstance(sig_obj, dict):
        raise ValueError("signature must be object")
    alg = sig_obj.get("alg", "")
    if "HMAC" not in alg.upper():
        raise ValueError(f"Unsupported alg: {alg}")
    fmt = sig_obj.get("format") or ("hex" if "hmac_hex" in sig_obj else "hex")
    if "hmac" in sig_obj:
        val = sig_obj["hmac"]
    elif "hmac_hex" in sig_obj:
        val = sig_obj["hmac_hex"]
    else:
        raise ValueError("signature missing hmac")
    return fmt, str(val)


def verify_timestamp(envelope: Dict[str, Any]) -> bool:
    ts = envelope.get("ts") or envelope.get("timestamp")
    if not ts:
        return False
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return False
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    delta = abs((now - dt).total_seconds())
    if delta > (TIMESTAMP_TOLERANCE_S + ALLOW_CLOCK_SKEW_S):
        return False
    if (dt - now).total_seconds() > ALLOW_CLOCK_SKEW_S:
        return False
    return True


def verify_hmac(envelope: Dict[str, Any], secret: str) -> Tuple[bool, str, str]:
    if "signature" not in envelope:
        return False, "missing-signature", "hex"
    fmt, got = normalize_signature_field(envelope["signature"])
    clone = dict(envelope)
    clone.pop("signature", None)
    payload = canonical(clone)
    expected_raw = compute_hmac_from_payload(payload, secret)
    expected = (
        base64.b64encode(expected_raw).decode("ascii") if fmt == "b64" else expected_raw.hex()
    )
    ok = hmac.compare_digest(expected, got)
    return ok, ("signature-mismatch" if not ok else ""), fmt


def replay_seen_sqlite(
    conn: sqlite3.Connection, correlation_id: Optional[str], sig_hex: str
) -> bool:
    row = conn.execute(
        "SELECT created_at FROM seen WHERE correlation_id IS ? AND signature_hash = ? ORDER BY created_at DESC LIMIT 1",
        (correlation_id, sig_hex),
    ).fetchone()
    if not row:
        return False
    return (int(time.time()) - row[0]) <= REPLAY_TTL_S


def replay_record_sqlite(
    conn: sqlite3.Connection, correlation_id: Optional[str], sig_hex: str
) -> None:
    conn.execute(
        "INSERT INTO seen (correlation_id, signature_hash, created_at) VALUES (?, ?, ?)",
        (correlation_id, sig_hex, int(time.time())),
    )


def verify_envelope(
    envelope: Dict[str, Any], conn: Optional[sqlite3.Connection], secret: str
) -> Tuple[bool, Optional[str]]:
    if not verify_timestamp(envelope):
        metric_inc_fail("timestamp-freshness-failed")
        return False, "timestamp-freshness-failed"
    ok, reason, fmt = verify_hmac(envelope, secret)
    if not ok:
        metric_inc_fail(reason)
        return False, reason
    sig_val = envelope["signature"].get("hmac") or envelope["signature"].get("hmac_hex")
    if REPLAY_BACKEND == "redis":
        from DevAge.bus.replay_store_redis import record as r_record
        from DevAge.bus.replay_store_redis import seen as r_seen

        sig_hex = base64.b64decode(sig_val).hex() if fmt == "b64" else sig_val.lower()
        if r_seen(envelope.get("correlation_id"), sig_val, fmt):
            metric_inc_fail("replay-detected")
            return False, "replay-detected"
        r_record(envelope.get("correlation_id"), sig_val, fmt)
    else:
        sig_hex = base64.b64decode(sig_val).hex() if fmt == "b64" else sig_val.lower()
        if conn and replay_seen_sqlite(conn, envelope.get("correlation_id"), sig_hex):
            metric_inc_fail("replay-detected")
            return False, "replay-detected"
        if conn:
            replay_record_sqlite(conn, envelope.get("correlation_id"), sig_hex)
    metric_inc_ok()
    return True, None


# --- CLI ---
def verify_file(path: str, conn: Optional[sqlite3.Connection], secret: str) -> int:
    p = pathlib.Path(path)
    if not p.exists():
        print(f"File not found: {path}", file=sys.stderr)
        return 5
    rc = 0
    ok_any = True
    try:
        data = p.read_text(encoding="utf-8")
        try:
            items = [json.loads(line) for line in data.splitlines() if line.strip()]
        except Exception:
            items = [json.loads(data)]
    except Exception:
        print("Invalid JSON", file=sys.stderr)
        return 5
    for obj in items:
        ok, reason = verify_envelope(obj, conn, HMAC_SECRET)
        if not ok:
            print(json.dumps({"ok": False, "reason": reason, "envelope": obj}, ensure_ascii=False))
            ok_any = False
            rc = (
                2
                if reason and reason.startswith("signature")
                else 3 if reason == "replay-detected" else 4
            )
        else:
            print(
                json.dumps(
                    {"ok": True, "envelope_id": obj.get("correlation_id")}, ensure_ascii=False
                )
            )
    return 0 if ok_any else rc


def verify_stdin(conn: Optional[sqlite3.Connection], secret: str) -> int:
    data = sys.stdin.read().strip()
    if not data:
        print("No input", file=sys.stderr)
        return 5
    try:
        obj = json.loads(data)
    except Exception:
        print("Invalid JSON", file=sys.stderr)
        return 5
    ok, reason = verify_envelope(obj, conn, secret)
    if not ok:
        print(json.dumps({"ok": False, "reason": reason, "envelope": obj}, ensure_ascii=False))
        return (
            2
            if reason and reason.startswith("signature")
            else 3 if reason == "replay-detected" else 4
        )
    print(json.dumps({"ok": True, "envelope_id": obj.get("correlation_id")}, ensure_ascii=False))
    return 0


def verify_bus(path: str, lines: int, conn: Optional[sqlite3.Connection], secret: str) -> int:
    p = pathlib.Path(path)
    if not p.exists():
        print(f"Bus file not found: {path}", file=sys.stderr)
        return 5
    buf = p.read_text(encoding="utf-8").splitlines()[-lines:]
    rc = 0
    for line in buf:
        s = line.strip()
        if not s:
            continue
        try:
            obj = json.loads(s)
        except Exception:
            print("Skipping invalid JSON line in bus")
            continue
        ok, reason = verify_envelope(obj, conn, secret)
        if not ok:
            print(json.dumps({"ok": False, "reason": reason, "envelope": obj}, ensure_ascii=False))
            rc = (
                2
                if reason and reason.startswith("signature")
                else 3 if reason == "replay-detected" else 4
            )
        else:
            print(
                json.dumps(
                    {"ok": True, "envelope_id": obj.get("correlation_id")}, ensure_ascii=False
                )
            )
    return rc


def main_cli() -> int:
    ap = argparse.ArgumentParser(description="Bridge verifier (HMAC, freshness, replay, metrics)")
    sub = ap.add_subparsers(dest="cmd")
    sf = sub.add_parser("verify-file")
    sf.add_argument("path")
    sb = sub.add_parser("verify-bus")
    sb.add_argument("path")
    sb.add_argument("--lines", type=int, default=200)
    ss = sub.add_parser("verify-stdin")
    sm = sub.add_parser("serve-metrics")
    args = ap.parse_args()

    if args.cmd == "serve-metrics":
        serve_metrics()
        return 0

    if not HMAC_SECRET:
        print("BRIDGE_HMAC_SECRET is not set", file=sys.stderr)
        return 1

    conn = None
    try:
        if REPLAY_BACKEND == "sqlite":
            conn = db_connect(DB_PATH)
    except Exception as e:
        print(f"DB open failed: {e}", file=sys.stderr)
        return 5

    if args.cmd == "verify-file":
        return verify_file(args.path, conn, HMAC_SECRET)
    if args.cmd == "verify-bus":
        return verify_bus(args.path, args.lines, conn, HMAC_SECRET)
    if args.cmd == "verify-stdin":
        return verify_stdin(conn, HMAC_SECRET)
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main_cli())
