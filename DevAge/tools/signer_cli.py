#!/usr/bin/env python3
import argparse
import datetime
import hashlib
import hmac
import json
import sys

# Deterministic canonical JSON: sort keys, no spaces


def canonical(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True, ensure_ascii=False)


parser = argparse.ArgumentParser(description="Sign a SOPv17 directive using HMAC-SHA256")
parser.add_argument("--secret", required=True, help="HMAC shared secret")
parser.add_argument("--in", dest="inp", required=True, help="Input JSON (unsigned)")
parser.add_argument("--out", dest="out", required=True, help="Output JSON (signed)")
parser.add_argument("--nonce", default=None, help="Optional unique nonce")
args = parser.parse_args()

with open(args.inp, "r", encoding="utf-8") as f:
    data = json.load(f)

# remove any pre-existing signature
if "signature" in data:
    del data["signature"]

sig_payload = canonical(data).encode("utf-8")
h = hmac.new(args.secret.encode("utf-8"), sig_payload, hashlib.sha256).hexdigest()

data["signature"] = {
    "alg": "HMAC-SHA256",
    "hmac_hex": h,
    "signed_at": datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z",
}
if args.nonce:
    data["signature"]["nonce"] = args.nonce

with open(args.out, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"Signed → {args.out}")
