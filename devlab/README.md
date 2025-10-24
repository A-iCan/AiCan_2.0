# DevLab - Autonomous Agent Development Lab

This directory contains experimental and monitoring agents for the AiCan 2.0 Track B revenue recovery initiative.

## Quick Start

### Deploy All Monitoring Agents

```bash
cd devlab
./deploy_monetization_subagents.sh
```

### Verify Deployment

```bash
# Check running processes
ps aux | grep "CCs_" | grep -v grep

# Expected output: 3 running processes
# - CCs_revenue_aggregator.py
# - CCs_monetization_coordinator_01.py
# - CCs_golden_signals_monitor.py
```

### Monitor Status

Status files are written to `autonomous_agents/outcome_locks/`:

```bash
# View all status files
cat autonomous_agents/outcome_locks/*.json

# Monitor in real-time
watch -n 5 'cat autonomous_agents/outcome_locks/*.json'
```

### Check Logs

Logs are written to the repository `logs/` directory:

```bash
tail -f logs/revenue_aggregator.log
tail -f logs/monetization_coordinator.log
tail -f logs/golden_signals_monitor.log
```

## Agents

### 1. Revenue Aggregator (`CCs_revenue_aggregator.py`)

**Purpose:** Monitors and aggregates Chrome Extension revenue

**Interval:** 60 seconds

**Status File:** `outcome_locks/revenue_status.json`

**Metrics:**
- Current revenue vs $400 target
- Progress percentage
- Timestamp of last update

### 2. Monetization Coordinator (`CCs_monetization_coordinator_01.py`)

**Purpose:** Coordinates monetization strategies across different revenue streams

**Interval:** 90 seconds

**Status File:** `outcome_locks/monetization_status.json`

**Strategies:**
- Chrome Extension subscriptions
- Premium features
- Usage-based pricing

### 3. Golden Signals Monitor (`CCs_golden_signals_monitor.py`)

**Purpose:** Monitors SRE Golden Signals for infrastructure health

**Interval:** 30 seconds

**Status File:** `outcome_locks/golden_signals_status.json`

**Metrics:**
- **Latency:** Response times (p50, p95, p99)
- **Traffic:** Requests per second, active users
- **Errors:** Error rate and counts
- **Saturation:** Resource utilization (CPU, memory, network)

## Stopping Agents

```bash
# Stop all monitoring agents
pkill -f "CCs_"

# Verify stopped
ps aux | grep "CCs_" | grep -v grep
# Should return no results
```

## Integration Notes

- Agents write status to JSON files for easy parsing
- All agents handle SIGTERM and SIGINT gracefully
- Logs rotate automatically using Python's logging module
- Status files use UTC timestamps (ISO 8601 format)

## Troubleshooting

### Agents not starting

Check the logs in `logs/` directory for error messages:
```bash
tail -50 logs/revenue_aggregator.log
tail -50 logs/monetization_coordinator.log
tail -50 logs/golden_signals_monitor.log
```

### Status files not updating

Verify agents are still running:
```bash
ps aux | grep "CCs_" | grep -v grep
```

If no processes are running, check logs for crash information and redeploy.

### Permission issues

Ensure scripts are executable:
```bash
chmod +x deploy_monetization_subagents.sh
chmod +x autonomous_agents/CCs_*.py
```

## Architecture

```
devlab/
├── deploy_monetization_subagents.sh    # Main deployment script
└── autonomous_agents/
    ├── CCs_revenue_aggregator.py       # Revenue monitoring
    ├── CCs_monetization_coordinator_01.py  # Strategy coordination
    ├── CCs_golden_signals_monitor.py   # SRE monitoring
    └── outcome_locks/                  # Status file directory
        ├── revenue_status.json
        ├── monetization_status.json
        └── golden_signals_status.json
```

## Future Enhancements

- [ ] Integration with Chrome Extension API for real revenue data
- [ ] Alerting system for anomaly detection
- [ ] Dashboard for real-time monitoring
- [ ] Historical data persistence
- [ ] Automated scaling based on traffic patterns
