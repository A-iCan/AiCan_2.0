# Blackjack Live Operations Guide

**Framework:** AiCan Dev Scientific Method
**Authority:** Standard Operating Procedure v24.1
**Status:** Production Ready
**Last Updated:** 2025-11-05

---

## Quick Reference

### Start Application
```bash
cd /Users/nguythe/AiCan_2.0
./blackjack/startup_blackjack.sh --hands 1000
```

### Health Check
```bash
cd /Users/nguythe/AiCan_2.0
./blackjack/health_check.sh
```

### Emergency Rollback
```bash
cd /Users/nguythe/AiCan_2.0
python3 -c "
from phase1a_mvp_deployment import Phase1aMVPDeployment
deployment = Phase1aMVPDeployment()
deployment.disable_mvp(reason='emergency_rollback', approved_by='operator')
print('✅ Rolled back to BasicStrategy')
"
```

---

## 1. Starting the Application

### Basic Launch (BasicStrategy)
Starts Blackjack with standard basic strategy (default, safe):

```bash
cd /Users/nguythe/AiCan_2.0
./blackjack/startup_blackjack.sh --hands 1000
```

**What happens:**
- Plays 1000 hands of blackjack
- Uses BasicStrategy (industry standard)
- Records metrics every 10 hands
- Expected win rate: ~45%

### MVP Launch (hyp_hit_14 Strategy)
Starts Blackjack with experimental hyp_hit_14 strategy:

```bash
cd /Users/nguythe/AiCan_2.0
./blackjack/startup_blackjack.sh --hands 1000 --enable-mvp --rollout 1
```

**What happens:**
- Plays 1000 hands with optimized strategy
- Uses hit_14_vs_10 modification
- Monitors for regressions in real-time
- Expected win rate: ~49% (+9.94% improvement)
- Auto-rollback if win rate drops below 40%

### Command Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--hands N` | Number of hands to play | 1000 |
| `--enable-mvp` | Enable hyp_hit_14 strategy | disabled |
| `--rollout PCT` | Rollout percentage (1-100) | 1 |
| `--seed N` | Random seed for reproducibility | random |
| `--help` | Show help message | - |

### Examples

**Reproducible test run:**
```bash
./blackjack/startup_blackjack.sh --hands 100 --seed 42
```

**Staged rollout (10% of traffic):**
```bash
./blackjack/startup_blackjack.sh --hands 5000 --enable-mvp --rollout 10
```

**Full production launch:**
```bash
./blackjack/startup_blackjack.sh --hands 10000 --enable-mvp --rollout 100
```

---

## 2. Monitoring the Application

### Real-Time Monitoring

While the application runs, it logs:
- Win/loss/push counts every 10 hands
- Regression detection warnings
- Feature flag status changes
- Rollback events

**Watch logs:**
```bash
# Logs are printed to stdout during execution
# Redirect to file if needed:
./blackjack/startup_blackjack.sh --hands 1000 | tee blackjack.log
```

### Post-Run Metrics

**View latest monitoring metrics:**
```bash
sqlite3 automation/deployment/phase1a_state.db <<EOF
SELECT
    hands_played,
    wins,
    losses,
    pushes,
    ROUND(win_rate * 100, 2) || '%' as win_rate,
    ROUND(fp_rate * 100, 2) || '%' as fp_rate,
    timestamp
FROM monitoring_metrics
ORDER BY timestamp DESC
LIMIT 10;
EOF
```

**View all-time performance:**
```bash
sqlite3 automation/deployment/phase1a_state.db <<EOF
SELECT
    COUNT(*) as total_intervals,
    SUM(wins) as total_wins,
    SUM(losses) as total_losses,
    SUM(pushes) as total_pushes,
    ROUND(AVG(win_rate) * 100, 2) || '%' as avg_win_rate
FROM monitoring_metrics;
EOF
```

**Check feature flag status:**
```bash
sqlite3 automation/deployment/phase1a_state.db <<EOF
SELECT
    name,
    CASE WHEN enabled=1 THEN 'ENABLED' ELSE 'DISABLED' END as status,
    strategy_name,
    rollout_percentage || '%' as rollout,
    timestamp
FROM feature_flags
ORDER BY changed_at DESC
LIMIT 1;
EOF
```

**View rollback history:**
```bash
sqlite3 automation/deployment/phase1a_state.db <<EOF
SELECT
    trigger_reason,
    approved_by,
    executed_at
FROM rollback_events
ORDER BY executed_at DESC;
EOF
```

---

## 3. Toggling Strategies

### Enable MVP (hyp_hit_14)

**Method 1: Via startup script (recommended)**
```bash
./blackjack/startup_blackjack.sh --hands 1000 --enable-mvp
```

**Method 2: Programmatically**
```bash
python3 -c "
from phase1a_mvp_deployment import Phase1aMVPDeployment
deployment = Phase1aMVPDeployment()
deployment.enable_mvp(rollout_percentage=1, approved_by='$(whoami)')
state = deployment.get_current_state()
print(f'✅ MVP enabled: {state[\"feature_flag\"][\"strategy_name\"]}')
"
```

### Disable MVP (revert to BasicStrategy)

**Method 1: Via startup script (default)**
```bash
./blackjack/startup_blackjack.sh --hands 1000
# Omitting --enable-mvp uses BasicStrategy
```

**Method 2: Programmatically**
```bash
python3 -c "
from phase1a_mvp_deployment import Phase1aMVPDeployment
deployment = Phase1aMVPDeployment()
deployment.disable_mvp(reason='manual_disable', approved_by='$(whoami)')
state = deployment.get_current_state()
print(f'✅ Reverted to BasicStrategy')
"
```

### Verify Current Strategy

```bash
python3 -c "
from phase1a_mvp_deployment import Phase1aMVPDeployment
deployment = Phase1aMVPDeployment()
state = deployment.get_current_state()
flag = state['feature_flag']
print(f'Feature Flag: {flag[\"name\"]}')
print(f'Status: {\"ENABLED\" if flag[\"enabled\"] else \"DISABLED\"}')
print(f'Strategy: {flag[\"strategy_name\"]}')
print(f'Rollout: {flag[\"rollout_percentage\"]}%')
"
```

---

## 4. Reading Metrics

### Key Performance Indicators

| Metric | Baseline (BasicStrategy) | Target (hyp_hit_14) | Regression Threshold |
|--------|--------------------------|---------------------|----------------------|
| **Win Rate** | 45% | 49.4% | < 40% |
| **False Positive Rate** | 0% | < 10% | > 15% |
| **Effect Size (Cohen's d)** | 0.0 | 0.1989 | N/A |
| **P-Value** | N/A | 0.0044 | N/A |

### Check Current Win Rate

```bash
sqlite3 automation/deployment/phase1a_state.db <<EOF
SELECT
    hands_played,
    ROUND(win_rate * 100, 2) || '%' as win_rate,
    CASE
        WHEN win_rate >= 0.494 THEN '✅ EXCEEDS TARGET'
        WHEN win_rate >= 0.45 THEN '✅ ABOVE BASELINE'
        WHEN win_rate >= 0.40 THEN '⚠️  BELOW BASELINE'
        ELSE '❌ REGRESSION DETECTED'
    END as status
FROM monitoring_metrics
ORDER BY timestamp DESC
LIMIT 1;
EOF
```

### Detect Regressions

The system automatically detects regressions:

**Regression Gates:**
1. **FP Rate Spike:** `fp_rate > 15%` → Auto-rollback
2. **Win Rate Drop:** `win_rate < 40%` → Auto-rollback
3. **Over-Improvement Warning:** `win_rate > 60%` → Log warning (investigate bias)

**Check for regressions:**
```bash
sqlite3 automation/deployment/phase1a_state.db <<EOF
SELECT
    hands_played,
    ROUND(win_rate * 100, 2) || '%' as win_rate,
    ROUND(fp_rate * 100, 2) || '%' as fp_rate,
    CASE WHEN regression_detected=1 THEN '❌ YES' ELSE '✅ NO' END as regression,
    timestamp
FROM monitoring_metrics
WHERE regression_detected = 1
ORDER BY timestamp DESC;
EOF
```

### Export Metrics for Analysis

**Export to CSV:**
```bash
sqlite3 -header -csv automation/deployment/phase1a_state.db \
  "SELECT * FROM monitoring_metrics ORDER BY timestamp DESC;" \
  > blackjack_metrics.csv
```

**Export to JSON:**
```bash
sqlite3 automation/deployment/phase1a_state.db <<EOF
.mode json
SELECT * FROM monitoring_metrics ORDER BY timestamp DESC LIMIT 100;
EOF > blackjack_metrics.json
```

---

## 5. Emergency Rollback Procedures

### Automatic Rollback

The system **automatically rolls back** when:
- Win rate drops below 40%
- False positive rate exceeds 15%

No manual intervention required - rollback is atomic and instantaneous.

**Check rollback history:**
```bash
sqlite3 automation/deployment/phase1a_state.db <<EOF
SELECT
    trigger_reason,
    approved_by,
    executed_at,
    new_state
FROM rollback_events
ORDER BY executed_at DESC
LIMIT 5;
EOF
```

### Manual Rollback

If you need to manually trigger a rollback:

**Step 1: Disable MVP**
```bash
python3 -c "
from phase1a_mvp_deployment import Phase1aMVPDeployment
deployment = Phase1aMVPDeployment()
deployment.disable_mvp(
    reason='manual_rollback_$(date +%Y%m%d_%H%M%S)',
    approved_by='$(whoami)'
)
print('✅ Rollback complete')
"
```

**Step 2: Verify rollback**
```bash
./blackjack/health_check.sh
```

**Step 3: Restart with BasicStrategy**
```bash
./blackjack/startup_blackjack.sh --hands 100
```

### Emergency Stop

**Graceful shutdown (SIGINT):**
```bash
# Press Ctrl+C during execution
# Application will finish current hand and exit cleanly
```

**Force kill (SIGTERM):**
```bash
# Find process ID
ps aux | grep startup_blackjack

# Kill process
kill -TERM <PID>
```

---

## 6. Health Checks

### Quick Health Check

```bash
./blackjack/health_check.sh
```

**Exit codes:**
- `0` = Healthy (all checks passed)
- `1` = Critical (system not operational)
- `2` = Warning (degraded but functional)

**What it checks:**
1. Database exists
2. Database tables (feature_flags, monitoring_metrics, rollback_events)
3. Feature flag configuration
4. Python module imports
5. Functional test (10 hands)
6. Monitoring system status
7. Rollback event history

### Automated Health Monitoring

**Run health check every 5 minutes:**
```bash
watch -n 300 /Users/nguythe/AiCan_2.0/blackjack/health_check.sh
```

**Cron job (every hour):**
```bash
crontab -e
# Add line:
0 * * * * cd /Users/nguythe/AiCan_2.0 && ./blackjack/health_check.sh >> /tmp/blackjack_health.log 2>&1
```

---

## 7. Troubleshooting

### Issue: Application won't start

**Symptoms:**
- `ImportError` or `ModuleNotFoundError`
- Database errors

**Solution:**
```bash
# Verify Python environment
python3 --version  # Should be 3.8+

# Verify working directory
pwd  # Should be /Users/nguythe/AiCan_2.0

# Check Python path
python3 -c "import sys; print('\n'.join(sys.path))"

# Reinitialize database
rm automation/deployment/phase1a_state.db
python3 phase1a_mvp_deployment.py
```

### Issue: Win rate below expectations

**Symptoms:**
- Win rate < 45% for BasicStrategy
- Win rate < 49% for hyp_hit_14

**Solution:**
```bash
# Check sample size (need 100+ hands for confidence)
sqlite3 automation/deployment/phase1a_state.db \
  "SELECT SUM(wins+losses+pushes) FROM monitoring_metrics;"

# If < 100 hands, run more:
./blackjack/startup_blackjack.sh --hands 500

# Check for regressions:
sqlite3 automation/deployment/phase1a_state.db \
  "SELECT * FROM monitoring_metrics WHERE regression_detected=1;"
```

### Issue: Frequent rollbacks

**Symptoms:**
- Multiple rollback events
- System keeps reverting to BasicStrategy

**Solution:**
```bash
# Check rollback reasons:
sqlite3 automation/deployment/phase1a_state.db \
  "SELECT trigger_reason, COUNT(*) FROM rollback_events GROUP BY trigger_reason;"

# If FP_RATE_SPIKE:
#   - Review false positive detection logic
#   - Increase threshold (current: 15%)

# If WIN_RATE_DROP:
#   - Review strategy logic
#   - Check if sample size is too small
#   - Verify random seed consistency
```

### Issue: Monitoring metrics missing

**Symptoms:**
- No records in `monitoring_metrics` table
- Health check shows 0 metrics

**Solution:**
```bash
# Verify monitoring is enabled in code
grep "deployment=" blackjack/core/game_engine.py

# Run with explicit monitoring:
python3 -c "
from blackjack.core.game_engine import BlackjackGame
from phase1a_mvp_deployment import Phase1aMVPDeployment

deployment = Phase1aMVPDeployment()
game = BlackjackGame()
stats = game.play_session(
    num_hands=50,
    deployment=deployment,
    monitoring_interval=10
)
print(f'Metrics recorded: {stats}')
"
```

---

## 8. Production Deployment Checklist

Before deploying to production:

- [ ] Run health check: `./blackjack/health_check.sh` (exit code 0)
- [ ] Verify BasicStrategy baseline: `./blackjack/startup_blackjack.sh --hands 100 --seed 42`
- [ ] Verify win rate ~45%: Check metrics
- [ ] Test feature flag toggle: Enable → Disable → Verify
- [ ] Test monitoring: Verify 10 metrics for 100 hands
- [ ] Test rollback: Trigger manual rollback → Verify reversion
- [ ] Review rollback history: Ensure no unexpected events
- [ ] Backup database: `cp automation/deployment/phase1a_state.db automation/deployment/phase1a_state.db.backup`

**Deployment command (soft launch):**
```bash
./blackjack/startup_blackjack.sh --hands 1000 --enable-mvp --rollout 1
```

**Monitor for 24 hours, then scale:**
```bash
./blackjack/startup_blackjack.sh --hands 10000 --enable-mvp --rollout 10
```

---

## 9. Database Schema Reference

### `feature_flags` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER | Primary key |
| `name` | TEXT | Flag name (unique) |
| `enabled` | BOOLEAN | 1=enabled, 0=disabled |
| `hypothesis_id` | TEXT | Hypothesis ID (e.g., "hyp_hit_14") |
| `strategy_name` | TEXT | Strategy function name |
| `rollout_percentage` | INTEGER | 1-100 |
| `timestamp` | TEXT | ISO 8601 timestamp |
| `changed_at` | TEXT | Last change timestamp |

### `monitoring_metrics` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER | Primary key |
| `interval_id` | INTEGER | Unix timestamp |
| `hands_played` | INTEGER | Total hands played |
| `wins` | INTEGER | Interval wins |
| `losses` | INTEGER | Interval losses |
| `pushes` | INTEGER | Interval pushes |
| `win_rate` | REAL | Win rate (0.0-1.0) |
| `fp_rate` | REAL | False positive rate (0.0-1.0) |
| `effect_size` | REAL | Cohen's d effect size |
| `p_value` | REAL | Statistical significance |
| `regression_detected` | BOOLEAN | 1=yes, 0=no |
| `timestamp` | TEXT | ISO 8601 timestamp |

### `rollback_events` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER | Primary key |
| `trigger_reason` | TEXT | Reason for rollback |
| `previous_state` | TEXT | JSON of previous flag state |
| `new_state` | TEXT | JSON of new flag state |
| `metrics` | TEXT | JSON of metrics at rollback |
| `executed_at` | TEXT | ISO 8601 timestamp |
| `approved_by` | TEXT | User/system that approved |

---

## 10. Contact and Support

**Framework Documentation:**
- AiCan Dev Scientific Method: See `/Users/nguythe/AiCan_2.0/CLAUDE.md`
- SOP v24.1: Standard Operating Procedure

**Technical Support:**
- Check logs: `tail -f blackjack.log`
- Run health check: `./blackjack/health_check.sh`
- Review database: `sqlite3 automation/deployment/phase1a_state.db`

**Emergency Escalation:**
- Disable MVP immediately: See Section 5 (Emergency Rollback)
- Stop all execution: `Ctrl+C` or `kill -TERM <PID>`
- Restore from backup: `cp automation/deployment/phase1a_state.db.backup automation/deployment/phase1a_state.db`

---

**End of Live Operations Guide**
