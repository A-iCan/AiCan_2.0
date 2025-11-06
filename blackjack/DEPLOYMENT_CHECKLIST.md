# Blackjack Production Deployment Checklist

**Framework:** AiCan Dev Scientific Method
**Authority:** Standard Operating Procedure v24.1
**Status:** Production Ready
**Last Updated:** 2025-11-05

---

## Pre-Deployment Verification

### 1. System Health Check
Run health check and verify all systems operational:

```bash
cd /Users/nguythe/AiCan_2.0
./blackjack/health_check.sh
```

**Expected:**
- Exit code: `0` (healthy)
- All 7 checks pass
- Database tables exist
- Feature flag configured
- Python imports work
- Functional test passes

**Status:** [ ]

---

### 2. Game Engine Verification
Test game engine with BasicStrategy baseline:

```bash
cd /Users/nguythe/AiCan_2.0
./blackjack/startup_blackjack.sh --hands 100 --seed 42
```

**Expected:**
- 100 hands played successfully
- Win rate: 40-50% (typical for BasicStrategy)
- No crashes or exceptions
- Clean shutdown

**Actual Results:**
- Hands played: ______
- Win rate: ______%
- Crashes: ______
- Status: [ ]

---

### 3. Feature Flag Toggle Test
Verify feature flag system works correctly:

```bash
cd /Users/nguythe/AiCan_2.0
python3 -c "
from phase1a_mvp_deployment import Phase1aMVPDeployment
import sqlite3

deployment = Phase1aMVPDeployment()

# Test: Enable → Verify → Disable → Verify
deployment.enable_mvp(rollout_percentage=1, approved_by='pre_deploy_test')
with sqlite3.connect('automation/deployment/phase1a_state.db') as conn:
    cursor = conn.cursor()
    cursor.execute('SELECT enabled FROM feature_flags ORDER BY changed_at DESC LIMIT 1')
    enabled = cursor.fetchone()[0]
    print(f'Enabled state: {enabled}')
    assert enabled == 1, 'Feature flag not enabled'

deployment.disable_mvp(reason='pre_deploy_test', approved_by='pre_deploy_test')
with sqlite3.connect('automation/deployment/phase1a_state.db') as conn:
    cursor = conn.cursor()
    cursor.execute('SELECT enabled FROM feature_flags ORDER BY changed_at DESC LIMIT 1')
    disabled = cursor.fetchone()[0]
    print(f'Disabled state: {disabled}')
    assert disabled == 0, 'Feature flag not disabled'

print('✅ Feature flag toggle test PASSED')
"
```

**Expected:**
- Enable succeeds
- Database reflects enabled=1
- Disable succeeds
- Database reflects enabled=0

**Status:** [ ]

---

### 4. Monitoring System Test
Verify monitoring captures metrics every 10 hands:

```bash
cd /Users/nguythe/AiCan_2.0
python3 -c "
import sqlite3
from blackjack.core.game_engine import BlackjackGame
from phase1a_mvp_deployment import Phase1aMVPDeployment

# Clear previous test data
with sqlite3.connect('automation/deployment/phase1a_state.db') as conn:
    conn.execute('DELETE FROM monitoring_metrics WHERE hands_played <= 50')
    conn.commit()

deployment = Phase1aMVPDeployment()
game = BlackjackGame()
stats = game.play_session(num_hands=50, seed=42, deployment=deployment, monitoring_interval=10)

with sqlite3.connect('automation/deployment/phase1a_state.db') as conn:
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM monitoring_metrics WHERE hands_played <= 50')
    count = cursor.fetchone()[0]
    print(f'Monitoring records: {count}')
    assert count == 5, f'Expected 5 records, got {count}'

print('✅ Monitoring system test PASSED')
"
```

**Expected:**
- 5 monitoring records created (50 hands / 10 interval)
- Records have valid win_rate, fp_rate, effect_size, p_value

**Status:** [ ]

---

### 5. Rollback System Test
Verify automatic rollback triggers on regression:

```bash
cd /Users/nguythe/AiCan_2.0
python3 -c "
from phase1a_mvp_deployment import Phase1aMVPDeployment
import sqlite3

deployment = Phase1aMVPDeployment()

# Enable MVP first
deployment.enable_mvp(rollout_percentage=1, approved_by='rollback_test')

# Trigger regression (simulate low win rate)
regression, reason = deployment.record_interval_metrics(
    hands_played=100,
    wins=3,
    losses=7,
    pushes=0,
    fp_rate=0.0,
    effect_size=0.1989,
    p_value=0.0044
)

print(f'Regression detected: {regression}')
print(f'Reason: {reason}')

# Verify rollback occurred
with sqlite3.connect('automation/deployment/phase1a_state.db') as conn:
    cursor = conn.cursor()
    cursor.execute('SELECT enabled FROM feature_flags ORDER BY changed_at DESC LIMIT 1')
    enabled = cursor.fetchone()[0]
    print(f'Feature flag after rollback: {\"enabled\" if enabled else \"disabled\"}')

    cursor.execute('SELECT COUNT(*) FROM rollback_events')
    rollback_count = cursor.fetchone()[0]
    print(f'Rollback events recorded: {rollback_count}')

    assert enabled == 0, 'Feature flag should be disabled after rollback'
    assert rollback_count > 0, 'No rollback events recorded'

print('✅ Rollback system test PASSED')
"
```

**Expected:**
- Regression detected (win rate < 40%)
- Automatic rollback triggered
- Feature flag disabled
- Rollback event recorded in database

**Status:** [ ]

---

### 6. End-to-End Integration Test
Run complete session with MVP enabled:

```bash
cd /Users/nguythe/AiCan_2.0
./blackjack/startup_blackjack.sh --hands 100 --enable-mvp --rollout 1 --seed 42
```

**Expected:**
- 100 hands played with hyp_hit_14 strategy
- Win rate: 45-55% (expected ~49.4%)
- Monitoring records created
- No unexpected rollbacks
- Clean shutdown

**Actual Results:**
- Hands played: ______
- Win rate: ______%
- Strategy used: ______
- Rollbacks: ______
- Status: [ ]

---

### 7. Database Backup
Create backup before deployment:

```bash
cd /Users/nguythe/AiCan_2.0
cp automation/deployment/phase1a_state.db automation/deployment/phase1a_state.db.backup_$(date +%Y%m%d_%H%M%S)
ls -lh automation/deployment/phase1a_state.db*
```

**Expected:**
- Backup file created
- File size > 0 bytes

**Status:** [ ]

---

## Deployment Steps

### Step 1: Soft Launch (1% Rollout)
Deploy to 1% of traffic for validation:

```bash
cd /Users/nguythe/AiCan_2.0
./blackjack/startup_blackjack.sh --hands 1000 --enable-mvp --rollout 1
```

**Monitor for:**
- Win rate ≥ 45% (baseline)
- No regressions detected
- Monitoring system active
- No unexpected rollbacks

**Duration:** Run for 1,000 hands or 24 hours (whichever comes first)

**Status:** [ ]

---

### Step 2: Staged Rollout (10% Rollout)
Scale to 10% of traffic:

```bash
cd /Users/nguythe/AiCan_2.0
./blackjack/startup_blackjack.sh --hands 5000 --enable-mvp --rollout 10
```

**Monitor for:**
- Win rate ≥ 47% (approaching target)
- Effect size > 0.15 (Cohen's d)
- No sustained regressions
- Rollback rate < 5%

**Duration:** Run for 5,000 hands or 48 hours

**Status:** [ ]

---

### Step 3: Full Rollout (100% Rollout)
Scale to all traffic:

```bash
cd /Users/nguythe/AiCan_2.0
./blackjack/startup_blackjack.sh --hands 10000 --enable-mvp --rollout 100
```

**Monitor for:**
- Win rate ≥ 49% (target achieved)
- Consistent performance across sessions
- No degradation over time
- Learning signals to Phase 2

**Duration:** Continuous operation

**Status:** [ ]

---

## Post-Deployment Validation

### 1. Performance Metrics
Verify target metrics achieved:

```bash
cd /Users/nguythe/AiCan_2.0
sqlite3 automation/deployment/phase1a_state.db <<EOF
SELECT
    SUM(wins+losses+pushes) as total_hands,
    ROUND(AVG(win_rate) * 100, 2) || '%' as avg_win_rate,
    ROUND(AVG(fp_rate) * 100, 2) || '%' as avg_fp_rate,
    COUNT(*) as intervals
FROM monitoring_metrics;
EOF
```

**Expected:**
- Total hands: ≥ 1,000
- Avg win rate: ≥ 49%
- Avg FP rate: < 10%
- Intervals: ≥ 100

**Actual Results:**
- Total hands: ______
- Avg win rate: ______%
- Avg FP rate: ______%
- Status: [ ]

---

### 2. Rollback History
Review rollback events:

```bash
cd /Users/nguythe/AiCan_2.0
sqlite3 automation/deployment/phase1a_state.db <<EOF
SELECT
    COUNT(*) as total_rollbacks,
    COUNT(CASE WHEN trigger_reason LIKE '%FP_RATE%' THEN 1 END) as fp_rollbacks,
    COUNT(CASE WHEN trigger_reason LIKE '%WIN_RATE%' THEN 1 END) as winrate_rollbacks
FROM rollback_events
WHERE executed_at >= datetime('now', '-7 days');
EOF
```

**Expected:**
- Total rollbacks: < 5 (in last 7 days)
- No consistent patterns
- All rollbacks justified

**Actual Results:**
- Total rollbacks: ______
- FP rollbacks: ______
- Win rate rollbacks: ______
- Status: [ ]

---

### 3. Learning Signals
Verify Phase 2 feedback loop:

```bash
cd /Users/nguythe/AiCan_2.0
cat automation/results/phase1a_signals.json | python3 -m json.tool
```

**Expected:**
- File exists and is valid JSON
- Contains `validation_result`, `measured_win_rate`, `confidence`
- Recommendations for Phase 2

**Status:** [ ]

---

## Rollback Plan

### If Deployment Fails

**Immediate Rollback:**
```bash
cd /Users/nguythe/AiCan_2.0
python3 -c "
from phase1a_mvp_deployment import Phase1aMVPDeployment
deployment = Phase1aMVPDeployment()
deployment.disable_mvp(reason='deployment_failure', approved_by='$(whoami)')
print('✅ Rolled back to BasicStrategy')
"
```

**Restore from Backup:**
```bash
cd /Users/nguythe/AiCan_2.0
cp automation/deployment/phase1a_state.db.backup_* automation/deployment/phase1a_state.db
./blackjack/health_check.sh
```

**Verify Rollback:**
```bash
./blackjack/startup_blackjack.sh --hands 100 --seed 42
# Should use BasicStrategy (win rate ~45%)
```

---

## Final Sign-Off

### Deployment Approval

- [ ] All pre-deployment tests passed
- [ ] Health check returns exit code 0
- [ ] Game engine verified (win rate ~45%)
- [ ] Feature flag toggle works
- [ ] Monitoring captures metrics
- [ ] Rollback system functional
- [ ] Database backup created
- [ ] Deployment plan reviewed
- [ ] Rollback plan reviewed
- [ ] Operations guide accessible

**Approved by:** __________________
**Date:** __________________
**Deployment Start Time:** __________________

---

## Monitoring Schedule

**During Deployment:**
- Check metrics every 10 hands (automatic)
- Review dashboard every 100 hands
- Run health check every 1,000 hands

**Post-Deployment:**
- Daily health checks (first week)
- Weekly performance reviews
- Monthly rollback analysis

---

**End of Deployment Checklist**
