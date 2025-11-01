# Redis Replay Store & Metrics Integration (Bridge verifier)

This file explains how to wire the Redis-backed verifier and Prometheus metrics exporter into your Bridge runtime.

## Files added
- `DevAge/bus/verify_signature_redis.py` -- Redis-backed verifier CLI/library
- `DevAge/bus/metrics_exporter.py` -- Prometheus metrics exporter
- `DevAge/bus/verify_signature.py` -- original file (keep for fallback)

## Prerequisites
- Redis instance accessible from the Bridge runtime (REDIS_URL env)
- Python deps:
  ```bash
  pip install redis prometheus_client
  ```

## Environment variables
- `BRIDGE_HMAC_SECRET`: HMAC secret used by publisher and verifier
- `REDIS_URL`: redis://[:password@]host:port/db
- `VERIFY_TS_TOLERANCE_S`: (optional) timestamp freshness tolerance
- `REPLAY_TTL_S`: (optional) seconds to remember seen signatures in Redis (default 3600)
- `VERIFY_ALLOW_CLOCK_SKEW_S`: (optional) clock skew allowed

## How to run locally (test)

### 1. Start Redis (local)
```bash
docker run -d --name aican-redis -p 6379:6379 redis:7
```

### 2. Export env and run Redis verifier on an inbox file
```bash
export BRIDGE_HMAC_SECRET="your-hmac"
export REDIS_URL="redis://127.0.0.1:6379/0"
python3 DevAge/bus/verify_signature_redis.py verify-file DevAge/bridge/inbox/cid-123.json
```

### 3. Run metrics exporter
```bash
pip install prometheus_client
python3 DevAge/bus/metrics_exporter.py --port 9091
# Scrape at http://localhost:9091/metrics
```

## Instrumentation hints
- In verify_signature_redis.py, you can import metrics_exporter and call:
  ```python
  metrics.record_success()
  metrics.record_signature_mismatch()
  metrics.record_replay_detected()
  metrics.record_timestamp_fail()
  ```

- Guard metrics calls with try/except or detect metrics module presence.

## Deployment notes
- Run the metrics_exporter as a sidecar or integrated module in the Bridge process.
- Use Redis in a managed mode (ACLs, TLS) in production.
- Configure Prometheus to scrape the exporter endpoint and create alerts for:
  - Excess signature_mismatch
  - Any replay_detected events

