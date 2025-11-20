# AiCan Services

Background services for the AiCan system.

## Heartbeat Emitter Service

Periodic STATUS heartbeat emitter for Team Bus coordination.

### Features

- **v3 Schema Compliant**: Posts STATUS messages with full v3 schema support
- **Health Monitoring**: Real-time system health (OK/WARNING/CRITICAL)
- **KPI Tracking**: Latency, throughput, error rate metrics
- **GitHub Checkpoint Tracking**: Last comment ID and timestamp from bus issue
- **Exponential Backoff**: 2s → 60s max on failures (no message storms)
- **Dual Bus Support**: Posts to both JSONL and GitHub Issue #216
- **Graceful Shutdown**: SIGTERM/SIGINT handling

### Usage

```bash
# Start with default settings (60s interval)
python3 services/heartbeat_emitter.py

# Custom configuration
python3 services/heartbeat_emitter.py \
    --interval 60 \
    --agent-id CC \
    --agent-name "Claude Code" \
    --priority P2 \
    --bus-issue 216 \
    --bus-repo teano-uTTu-9788/AiCan_2.0
```

### Systemd Service

```bash
# Install service
sudo cp services/heartbeat_emitter.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable heartbeat-emitter
sudo systemctl start heartbeat-emitter

# Check status
sudo systemctl status heartbeat-emitter

# View logs
journalctl -u heartbeat-emitter -f
```

### Message Format

```json
{
  "schema": "v3",
  "type": "STATUS",
  "priority": "P2",
  "timestamp": "2025-11-14T08:00:00Z",
  "correlation_id": "heartbeat-cc-1731571200",
  "idempotency_key": "cc-heartbeat-42",
  "agent_id": "CC",
  "agent_name": "Claude Code",
  "to": ["ALL"],
  "sender": "Claude Code",
  "outcome": "HEARTBEAT",
  "summary": "Claude Code heartbeat #42 - OK",
  "payload": {
    "heartbeat_number": 42,
    "uptime_seconds": 2520,
    "health": {
      "health": "OK",
      "cpu_percent": 45.2,
      "memory_percent": 62.1,
      "disk_percent": 68.5,
      "load_avg": [1.2, 1.5, 1.8]
    },
    "kpis": {
      "heartbeats_sent": 41,
      "heartbeats_failed": 1,
      "last_latency_ms": 125.5,
      "avg_latency_ms": 132.3,
      "error_rate_pct": 2.38
    },
    "github_checkpoint": {
      "comment_id": 3454669134,
      "timestamp": "2025-11-14T07:55:00Z"
    },
    "interval_seconds": 60
  },
  "verification": {
    "timestamp": "2025-11-14T08:00:00Z",
    "method": "system_metrics"
  }
}
```

### Health Status Thresholds

- **OK**: CPU < 85%, Memory < 85%, Disk < 85%
- **WARNING**: CPU 85-95% OR Memory 85-95% OR Disk 85-95%
- **CRITICAL**: CPU > 95% OR Memory > 95% OR Disk > 95%

### Posting Frequency

- **JSONL**: Every heartbeat (60s default)
- **GitHub**:
  - Every 10th heartbeat (10 minutes)
  - OR when health is WARNING/CRITICAL
  - OR first heartbeat

This prevents message spam while ensuring critical alerts are posted immediately.

### Testing

```bash
# Run test suite
python3 tests/test_heartbeat_emitter.py

# Expected output
============================================================
Running Heartbeat Emitter Test Suite
============================================================
✅ Test 1: Health status check - PASSED
✅ Test 4: v3 schema validation - PASSED
✅ Test 5: JSONL bus write - PASSED
✅ Test 6: Exponential backoff calculation - PASSED
✅ Test 7: KPI tracking - PASSED
✅ Test 8: Emit heartbeat integration - PASSED

============================================================
✅ ALL TESTS PASSED (6/6)
============================================================
```

### Architecture Notes

**Design Decision: Background Service vs Session-Based**

The heartbeat emitter runs as a **background service** (daemon), independent of Claude Code (CC) sessions. This is because:

1. **CC is interface-based** (§ 1.0 SOP v22.2.3): Only active during user interaction
2. **Heartbeats need continuity**: Must emit even when no CC session is active
3. **Monitoring requirement**: System health needs continuous tracking

This follows the F²S² principle: Simple, stateless, scalable service that runs independently.
