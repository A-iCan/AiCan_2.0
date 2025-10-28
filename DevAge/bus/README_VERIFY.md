# Bridge Verification: verify_signature.py (v22)

Adds:
- **Redis replay store** (set `VERIFY_REPLAY_BACKEND=redis` and `REDIS_URL=...`)
- **Prometheus /metrics** endpoint (run `python DevAge/bus/verify_signature.py serve-metrics`; default port `9108`)
- **Zero-relay publisher support** with enhanced envelope fields (ts, nonce, source, lane)
- **ACK writer integration** for directive processing acknowledgements

Env:
- `BRIDGE_HMAC_SECRET` (required)
- `VERIFY_REPLAY_BACKEND` = `sqlite` (default) or `redis`
- `REDIS_URL` (if using Redis)
- `VERIFY_TS_TOLERANCE_S`, `VERIFY_REPLAY_TTL_S`, `VERIFY_ALLOW_CLOCK_SKEW_S`
- `VERIFY_METRICS_PORT` (default 9108)
- `RELAY_HMAC_SECRET` (for relay verification)

Quick checks:
```bash
# Verify a file (v22 format with nonce, source, lane)
BRIDGE_HMAC_SECRET=shh python3 DevAge/bus/verify_signature.py verify-file bridge/inbox/cid-xxx.json

# Run metrics server
python3 DevAge/bus/verify_signature.py serve-metrics
# curl http://localhost:9108/metrics

# Write ACK after processing
python3 DevAge/bus/ack_writer.py --file bridge/inbox/cid-xxx.json --status success --message "Processed"
```

## Zero-Relay Publisher Workflow (v22)

1. **Publisher** (`outbox_to_inbox.py`):
   - Reads from `DevAge/bus/outbox/github_directives.jsonl`
   - Enriches with ts, nonce, source, lane
   - Signs with HMAC-SHA256
   - Materializes to `bridge/inbox/*.json`

2. **Verifier** (`verify_signature.py`):
   - Validates signature
   - Checks timestamp freshness
   - Prevents replay attacks (sqlite or redis)
   - Exposes metrics

3. **ACK Writer** (`ack_writer.py`):
   - Writes processing acknowledgements
   - Supports bus or outbox output
   - Includes directive reference


