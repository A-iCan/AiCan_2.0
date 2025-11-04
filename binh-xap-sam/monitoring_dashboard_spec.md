# YouTube Upload Pipeline - Monitoring Dashboard Specification

**Framework**: H0M + SOP v22.2.3  
**Priority**: P2 (enables production operations visibility)  
**Status**: SPECIFICATION (ready for CC2 or CD implementation)

---

## Overview

Real-time monitoring dashboard for YouTube monetization pipeline tracking upload success rates, quota consumption, and performance metrics.

---

## Key Metrics to Track

### 1. Upload Pipeline Health
```
- Total uploads (today/week/month)
- Success rate (percentage)
- Failed uploads (count + reasons)
- Average upload duration
- Queue depth (pending videos)
```

### 2. YouTube API Quota
```
- Daily quota limit: 10,000 units
- Quota consumed (units + percentage)
- Video upload cost: ~1,600 units each
- Estimated uploads remaining today
- Quota reset countdown
```

### 3. OAuth2 Token Health
```
- Token age (days since creation)
- Token expiration warning (>90 days old)
- Last successful auth
- Failed auth attempts
```

### 4. Processing Performance
```
- Video compilation time (avg/min/max)
- SRT validation time
- OAuth2 auth time
- End-to-end pipeline duration
```

### 5. Content Status
```
- Videos awaiting compilation
- Videos awaiting upload
- Videos uploaded successfully
- Upload failures requiring retry
```

---

## Technical Implementation Options

### Option A: Simple Bash + Text Dashboard
**Pros**: Fast to implement, low dependencies  
**Cons**: Limited interactivity, refresh required  
**Tools**: bash, tail, watch command  

```bash
#!/usr/bin/env bash
# /tmp/youtube_upload_dashboard.sh

watch -n 5 '
echo "════════════════════════════════════════════════════════════════"
echo "YouTube Upload Pipeline - Live Dashboard"
echo "════════════════════════════════════════════════════════════════"
echo ""

echo "Upload Statistics (Last 24h):"
grep "upload_complete" /var/log/youtube_uploads.log | wc -l | xargs echo "  ✅ Successful uploads:"
grep "upload_failed" /var/log/youtube_uploads.log | wc -l | xargs echo "  ❌ Failed uploads:"

echo ""
echo "API Quota Status:"
# Calculate quota from log
UPLOADS_TODAY=$(grep "upload_complete" /var/log/youtube_uploads.log | grep "$(date +%Y-%m-%d)" | wc -l)
QUOTA_USED=$((UPLOADS_TODAY * 1600))
echo "  Quota used: $QUOTA_USED / 10000 units ($((QUOTA_USED * 100 / 10000))%)"
echo "  Uploads remaining: $(( (10000 - QUOTA_USED) / 1600 ))"

echo ""
echo "Recent Activity:"
tail -5 /var/log/youtube_uploads.log
'
```

### Option B: Python + Rich TUI
**Pros**: Beautiful terminal UI, real-time updates  
**Cons**: Requires Rich library  
**Tools**: Python, Rich library  

```python
#!/usr/bin/env python3
# /tmp/youtube_dashboard_rich.py

from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.panel import Panel
from rich.layout import Layout
import time

def generate_dashboard():
    layout = Layout()
    
    # Upload stats table
    stats_table = Table(title="Upload Statistics")
    stats_table.add_column("Metric")
    stats_table.add_column("Value")
    stats_table.add_row("Total Uploads (24h)", "12")
    stats_table.add_row("Success Rate", "91.7%")
    stats_table.add_row("Failed Uploads", "1")
    stats_table.add_row("Avg Duration", "3m 24s")
    
    # Quota panel
    quota_text = """
    Daily Quota: 10,000 units
    Used: 6,400 units (64%)
    Remaining: 3,600 units
    Est. Uploads Left: 2
    """
    quota_panel = Panel(quota_text, title="API Quota Status")
    
    return Panel(f"{stats_table}\n\n{quota_panel}")

with Live(generate_dashboard(), refresh_per_second=0.2) as live:
    while True:
        live.update(generate_dashboard())
        time.sleep(5)
```

### Option C: Web Dashboard (Grafana + Prometheus)
**Pros**: Production-grade, persistent history, alerts  
**Cons**: Complex setup, requires running services  
**Tools**: Prometheus (metrics), Grafana (visualization)  

**Prometheus Exporter** (`/tmp/youtube_metrics_exporter.py`):
```python
#!/usr/bin/env python3
from prometheus_client import start_http_server, Gauge, Counter
import time

# Define metrics
upload_total = Counter('youtube_uploads_total', 'Total video uploads')
upload_success = Counter('youtube_uploads_success', 'Successful uploads')
upload_failed = Counter('youtube_uploads_failed', 'Failed uploads')
quota_used = Gauge('youtube_quota_used', 'API quota consumed')
upload_duration = Gauge('youtube_upload_duration_seconds', 'Upload duration')

# Start metrics server on port 9103
start_http_server(9103)

while True:
    # Update metrics from log files
    # (implementation depends on log format)
    time.sleep(30)
```

**Grafana Dashboard JSON**:
```json
{
  "title": "YouTube Upload Pipeline",
  "panels": [
    {
      "title": "Upload Success Rate",
      "targets": [{
        "expr": "rate(youtube_uploads_success[5m]) / rate(youtube_uploads_total[5m])"
      }]
    },
    {
      "title": "API Quota Usage",
      "targets": [{
        "expr": "youtube_quota_used"
      }]
    }
  ]
}
```

---

## Recommended Approach

**Phase 1 (Immediate)**: Option A (Bash dashboard)
- Fast to implement (~30 minutes)
- Provides immediate visibility
- Good for initial testing

**Phase 2 (Production)**: Option C (Grafana + Prometheus)
- Persistent metrics history
- Alerting capabilities
- Industry standard monitoring
- Integrates with existing DevAge monitoring

---

## Data Sources

### Log Files
```
/var/log/youtube_uploads.log         # Upload events
/var/log/youtube_pipeline.log        # Pipeline stages
~/.aican/credentials/youtube_token.pickle  # OAuth2 status
```

### Metrics Format
```
[2025-11-03T00:15:23Z] upload_start video_id=abc123 size=24.5MB
[2025-11-03T00:18:47Z] upload_complete video_id=abc123 duration=204s quota_cost=1600
[2025-11-03T00:18:47Z] upload_failed video_id=def456 error="quota_exceeded"
```

---

## Success Criteria

- [ ] Real-time upload success rate visible
- [ ] API quota consumption tracked
- [ ] Upload failures logged with reasons
- [ ] Performance metrics (duration) tracked
- [ ] Dashboard refreshes automatically

---

## Implementation Notes

**For CC2 or CD**: This is a specification document. Actual implementation requires:
1. Log file structure design
2. Metrics collection integration into upload scripts
3. Dashboard UI implementation (choose Option A, B, or C)
4. Testing with mock data
5. Integration with production pipeline

**Estimated Implementation Time**:
- Option A: 30-60 minutes
- Option B: 2-3 hours
- Option C: 4-6 hours (if Prometheus/Grafana already configured)

**Dependencies**:
- Logging infrastructure in place
- Access to upload pipeline logs
- For Option C: Prometheus + Grafana installed

---

🤖 Specification prepared by CC Orchestrator | K Flow State: ACTIVE
