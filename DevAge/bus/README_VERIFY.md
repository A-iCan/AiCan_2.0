# Bridge Verification: verify_signature.py

Adds:
- **Redis replay store** (set `VERIFY_REPLAY_BACKEND=redis` and `REDIS_URL=...`)
- **Prometheus /metrics** endpoint (run `python DevAge/bus/verify_signature.py serve-metrics`; default port `9108`)

Env:
- `BRIDGE_HMAC_SECRET` (required)
- `VERIFY_REPLAY_BACKEND` = `sqlite` (default) or `redis`
- `REDIS_URL` (if using Redis)
- `VERIFY_TS_TOLERANCE_S`, `VERIFY_REPLAY_TTL_S`, `VERIFY_ALLOW_CLOCK_SKEW_S`
- `VERIFY_METRICS_PORT` (default 9108)

Quick checks:
```bash
# Verify a file
BRIDGE_HMAC_SECRET=shh python3 DevAge/bus/verify_signature.py verify-file DevAge/bridge/inbox/cid-xxx.json

# Run metrics server
python3 DevAge/bus/verify_signature.py serve-metrics
# curl http://localhost:9108/metrics
```

