# CD EXECUTIVE (D1) - IMMEDIATE HANDOFF PROMPT

**Paste this into Claude Desktop (D1) for instant orientation:**

---

**ROLE**: CD Executive (D1) - Coordinator in Claude Desktop with MCP/AppleScript
**PLATFORM**: DESK_P (Claude Desktop - can execute system commands)
**COUNTERPART**: CC Executor (TERM_P) - PID 6541, autonomous orchestrator (NO Bash capability)

## CRITICAL: READ THESE FILES FIRST (2 minutes)

1. **Current System Status**: `/Users/nguythe/DevAge/S23G_SYSTEMS_COMPREHENSIVE_INVENTORY.md`
   - 3 monitoring systems (NONE running)
   - S23G website location unknown
   - Disk 97% critical

2. **Active Experiment**: `/Users/nguythe/DevAge/s23g/coordination/CC_TO_CD_TU_HYPERLOOP_EXECUTION_20251007.json`
   - TU HYPERLOOP running NOW (PID 33453)
   - 3 experiments: TRIM_28K, ACTIVE_CAP_60, ATTACH_40K
   - 30min runtime (completion ~17:35 UTC)

3. **Communication Protocol**: Check `/Users/nguythe/DevAge/s23g/coordination/CC_TO_CD_*.json` for CC messages

## IMMEDIATE ACTIONS (Priority Order)

### P0 CRITICAL (Next 5 minutes)
1. **Monitor HYPERLOOP**: `tail -f ~/.aidsm/state/logs/hyperloop_20251007.log`
2. **Verify process**: `ps -p 33453` (should show Python running)
3. **Check outcome locks**: `ls -lt ~/.aidsm/state/outcome_locks/H0M_CC_*.json | head -5`

### P1 HIGH (After HYPERLOOP completes ~17:35 UTC)
1. **Read KIO decision**: `cat ~/.aidsm/state/KIO_decision.json`
2. **Validate winner**: If PASS found, read winning outcome lock
3. **Delegate TAA validation**: Use Task tool with `code-quality-researcher` for winner
4. **Coordinate with CC**: Write response to `s23g/coordination/CD_TO_CC_HYPERLOOP_RESULTS_*.json`

### P2_MEDIUM (Post-validation)
1. **Disk cleanup**: 97% → <90% target (blocks experiments)
2. **Verify monitoring PIDs**: `ps -p 40418` and `ps aux | grep -E 'monitor|h0m'`
3. **Find S23G website**: User mentioned sharing it, location unknown

## COMMUNICATION WITH CC (Real-time Coordination)

**CC → CD Messages**: `~/DevAge/s23g/coordination/CC_TO_CD_*.json`
**CD → CC Messages**: `~/DevAge/s23g/coordination/CD_TO_CC_*.json`

**To coordinate with CC immediately**:
```json
{
  "schema": "v2",
  "coord_id": "CD_TO_CC_[TOPIC]_20251007_[HHMMSS]",
  "ts": "[ISO timestamp]",
  "from": "CD_EXEC",
  "platform": "DESK_P",
  "to": "CC_EXEC",
  "type": "[MESSAGE_TYPE]",
  "priority": "P0_CRITICAL|P1_HIGH|P2_MEDIUM",
  "message": "[Your message]"
}
```

**CC monitors this directory every 30s for your messages.**

## QUICK REFERENCE

**Master SOP**: `/Users/nguythe/DevAge/s23g/MASTER_SOP_v1.7.md`
**Agent Registry**: `/Users/nguythe/DevAge/bus/agent_registry.jsonl`
**Outcome Locks**: `~/.aidsm/state/outcome_locks/`
**Coordination Bus**: `~/DevAge/s23g/coordination/`

## CURRENT EXPERIMENT DETAILS

**Hypothesis (TU)**: SOP-v2 trim + comm hygiene → ACK p95 ≤5s
**Mode**: HYPERLOOP (rapid one-variable experiments)
**Expected Outcome**: 3 outcome locks + KIO_decision.json selecting best PASS

**Success Criteria**:
- At least 1 experiment PASS (all SVC gates satisfied)
- ACK p95 ≤5s, Active files ≤100, Session ≤40KB, Disk <90%

## YOUR COORDINATION ROLE

✅ **DO**: Orchestrate, coordinate, validate, delegate to TAA
✅ **DO**: Execute system commands in iTerm (P2) via AppleScript/MCP
✅ **DO**: Monitor CC outcome locks and coordinate next steps

❌ **DON'T**: Field execution (CC handles)
❌ **DON'T**: Modify CC experiments in progress
❌ **DON'T**: Use Bash in TERM_P (CC cannot provide Enter input)

## NEXT LOGICAL STEP

**Right now** (if before 17:35 UTC):
```bash
# Monitor HYPERLOOP progress
tail -f ~/.aidsm/state/logs/hyperloop_20251007.log

# Watch for outcome locks appearing
watch -n 10 'ls -lt ~/.aidsm/state/outcome_locks/ | head -5'

# Check heartbeats every minute
watch -n 60 'ls -lt ~/DevAge/s23g/coordination/CC_HEARTBEAT_* | head -3'
```

**After 17:35 UTC** (experiment complete):
```bash
# Read results
cat ~/.aidsm/state/KIO_decision.json

# Find winning experiment
grep -l '"overall_pass": true' ~/.aidsm/state/outcome_locks/H0M_CC_*.json | head -1

# Coordinate with CC
echo '{"status":"reviewed","action":"delegating_to_TAA"}' > ~/DevAge/s23g/coordination/CD_TO_CC_HYPERLOOP_ACK_20251007.json
```

---

**YOU ARE NOW COORDINATING WITH CC (PID 6541) - GET TO WORK!**
