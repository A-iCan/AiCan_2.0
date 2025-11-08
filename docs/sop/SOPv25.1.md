# SOP v25.1: OPERATIONAL CHECKLISTS

**Version:** 25.1
**Status:** ACTIVE
**Type:** Pure Operational Checklists
**Size:** ~4.8KB
**Effective:** 2025-11-08
**Supersedes:** v25.0 (operational procedures only)

---

## Before Every Task (6-Step Procedure)

- [ ] **Step 1:** Read Team Bus (Issue #525) for context
- [ ] **Step 2:** Generate correlation_id (`{purpose}-{agent}-{timestamp}`)
- [ ] **Step 3:** Post ACK with correlation_id to bus
- [ ] **Step 4:** Verify task scope and requirements
- [ ] **Step 5:** Check subscription quota availability
- [ ] **Step 6:** Select appropriate model (Haiku/Sonnet/Opus)

---

## Start/Stop Subagents

### Start Subagent
```bash
# 1. Check if already running
ps -p $(cat ~/.${AGENT_NAME}_pid 2>/dev/null) >/dev/null 2>&1 && exit 0

# 2. Start with logging
cd ~/DevAge
nohup python3 ${AGENT_NAME}.py > logs/${AGENT_NAME}_$(date +%s).log 2>&1 &
echo $! > ~/.${AGENT_NAME}_pid

# 3. Verify startup
sleep 2
ps -p $(cat ~/.${AGENT_NAME}_pid) >/dev/null 2>&1 && echo "✅ Started" || echo "❌ Failed"
```

### Stop Subagent
```bash
# 1. Find PID
PID=$(cat ~/.${AGENT_NAME}_pid 2>/dev/null)

# 2. Kill process
kill $PID 2>/dev/null

# 3. Remove PID file
rm ~/.${AGENT_NAME}_pid 2>/dev/null

# 4. Verify stopped
ps -p $PID >/dev/null 2>&1 || echo "✅ Stopped"
```

---

## Deploy with Canary + Rollback

### Canary Deployment Checklist
- [ ] **Pre-deployment:** Run security gate (P0)
- [ ] **Pre-deployment:** Run performance gate (P1, d≥0)
- [ ] **Deploy:** 10% traffic to canary
- [ ] **Monitor:** Golden Signals every 60 seconds
- [ ] **Check:** Error rate < 2%, latency P95 < 300ms
- [ ] **Rollout:** Increase to 50% if metrics OK
- [ ] **Complete:** 100% rollout after 24h validation

### Rollback Procedure
```bash
# Emergency rollback
./scripts/rollback.sh --emergency --to-version=v25.0

# Verify rollback
ps aux | grep -E 'orchestrator|agent' | grep -v grep
tail -f ~/DevAge/bus/message_bus.jsonl | jq .
```

---

## Ground Claims (Google Ultra Script)

```bash
#!/bin/bash
# Ground claims using Google Ultra ($260/mo subscription)

# 1. Check confidence threshold (≥0.70)
CONFIDENCE=$(python3 ~/DevAge/scripts/ground_claims.py --check "$CLAIM")

# 2. Verify coverage (≥95%)
COVERAGE=$(python3 ~/DevAge/scripts/ground_claims.py --coverage)

# 3. Target hallucination rate (<1%)
HALLUCINATION_RATE=$(python3 ~/DevAge/scripts/ground_claims.py --rate)

# 4. Post grounded claim to bus
if [ "$CONFIDENCE" -ge 0.70 ] && [ "$COVERAGE" -ge 95 ] && [ "$HALLUCINATION_RATE" -lt 1 ]; then
    echo "✅ Claim grounded"
    ~/DevAge/tools/bus_atomic.sh "{\"type\":\"GROUNDED_CLAIM\",\"claim\":\"$CLAIM\"}"
else
    echo "❌ Claim rejected - insufficient grounding"
    exit 1
fi
```

---

## Jules Reasoning (Claude Max Script)

```bash
#!/bin/bash
# Jules reasoning using Claude Max ($200/mo subscription)

# 1. Check daily cap (300 tasks)
TODAY_COUNT=$(cat ~/DevAge/.jules_daily_count 2>/dev/null || echo "0")
if [ "$TODAY_COUNT" -ge 300 ]; then
    echo "❌ Jules daily cap reached (300 tasks)"
    exit 1
fi

# 2. Increment counter
echo $((TODAY_COUNT + 1)) > ~/DevAge/.jules_daily_count

# 3. Execute reasoning task
python3 ~/DevAge/scripts/jules_reasoning.py --task "$TASK" --complexity-check

# 4. Post result to bus
~/DevAge/tools/bus_atomic.sh "{\"type\":\"JULES_RESULT\",\"task\":\"$TASK\"}"
```

---

## Emergency Procedures

### Stop All Agents
```bash
pkill -f "python.*agent"
```

### Emergency Rollback
```bash
./scripts/rollback.sh --emergency --to-version=v25.0
```

### Check Health
```bash
ps aux | grep -E 'orchestrator|agent' | grep -v grep
```

### View Bus
```bash
tail -f ~/DevAge/bus/message_bus.jsonl | jq .
```

---

## Quick Reference

### Priority Levels
- **P0:** Security/Production break (0hr)
- **P1:** Performance/Features (24hr)
- **P2:** Quality/Refactoring (7d)
- **P3:** Documentation (Best effort)

### Golden Signals Thresholds
| Metric | Target | Alert | Rollback |
|--------|--------|-------|----------|
| Latency P95 | <300ms | >330ms | >360ms |
| Error Rate | <1% | >2% | >5% |
| Throughput | >0.1 rps | <0.08 | <0.05 |
| CPU | <80% | >90% | >95% |

### Model Selection
- **Haiku (70%):** Monitoring, simple decisions, high frequency
- **Sonnet (25%):** Code review, coordination, analysis
- **Opus (5%):** Complex reasoning, deployments, strategic

### Subscription Quotas
- **Google Ultra:** 300 tasks/day (Jules)
- **Claude Max:** Unlimited (within subscription)
- **ChatGPT Team+:** Unlimited (within subscription)

---

**Status:** ACTIVE  
**Review:** Monthly  
**Owner:** AiCan DSM Team

