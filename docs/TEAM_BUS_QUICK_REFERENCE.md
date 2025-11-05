# Team Bus Hypothesis Testing - Quick Reference

**Version:** 1.0
**Date:** 2025-11-04
**Protocol:** `/Users/nguythe/DevAge/docs/TEAM_BUS_HYPOTHESIS_TESTING_PROTOCOL.md`

---

## 🚀 Quick Start (For CC1)

### Step 1: Post DIRECTIVE (T+0)

```bash
# Use template
cat /Users/nguythe/DevAge/docs/bus_message_templates/DIRECTIVE_template.md

# Customize and post to Issue #216
gh issue comment 216 --repo nguythe/DevAge --body "$(cat directive.md)"
```

**Key Elements:**
- 3 parallel hypothesis slots (Cursor 1, Claude Code 2, ChatGPT 1)
- Timeline: 90 minutes to decision
- Success criteria: NNP ≥ 0.70
- Guardrails: Error rate, latency, P0 tests, security

---

### Step 2: Wait for ACKs (T+5 min)

**Expected:**
- All agents ACK within 5 minutes
- Each confirms: hypothesis understood, timeline feasible

**If timeout:**
- Ping agent directly
- Consider reducing hypothesis scope
- Extend timeline if needed

---

### Step 3: Monitor Execution (T+5 to T+48 min)

**Agents will:**
1. Create hypothesis branches
2. Implement changes
3. Deploy to Vercel canary (1%)
4. Run automation script (n=30 samples)
5. Post STATUS with NNP score

**CC1 monitors:**
```bash
# Check Team Bus for STATUS messages
gh issue view 216 --repo nguythe/DevAge --comments

# Check outcome locks
ls -lh /Users/nguythe/DevAge/outcome_locks/hypothesis-*.json
```

---

### Step 4: Post KIO_DECISION (T+60 min)

```bash
# Use template
cat /Users/nguythe/DevAge/docs/bus_message_templates/KIO_DECISION_template.md

# Rank hypotheses by NNP score (descending)
# Winner = highest NNP ≥ 0.70

# Post decision
gh issue comment 216 --repo nguythe/DevAge --body "$(cat decision.md)"
```

**Decision Rules:**
- NNP ≥ 0.70: KEEP (merge to main, deploy 100%)
- NNP 0.40-0.69: INTEGRATE (document for future)
- NNP < 0.40: OMIT (delete branch, archive learnings)

---

### Step 5: Merge Winner (T+60 to T+90 min)

```bash
# Merge winner branch
git checkout main
git merge --no-ff hypothesis/[winner-branch] -m "feat: [description] (KEEP, NNP=[score])"
git push origin main

# Deploy to production (progressive rollout)
# T+60: 1% canary (5 min observation)
# T+65: 5% canary (5 min observation)
# T+70: 25% canary (10 min observation)
# T+80: 100% production

# Archive OMIT branches
git branch -d hypothesis/[omit-branch]
git push origin --delete hypothesis/[omit-branch]
```

---

## 📋 Message Templates

**Location:** `/Users/nguythe/DevAge/docs/bus_message_templates/`

- `DIRECTIVE_template.md` - Initial assignment (CC1 → All)
- `ACK_template.md` - Acknowledgment (Agents → CC1)
- `STATUS_template.md` - Test results (Agents → CC1, ALL)
- `KIO_DECISION_template.md` - Winner selection (CC1 → ALL)

---

## 🤖 Automation Script

**Location:** `/Users/nguythe/DevAge/scripts/hypothesis_test_automation.sh`

**Usage:**
```bash
# Basic usage
./scripts/hypothesis_test_automation.sh \
  "hypothesis-id" \
  "hypothesis/branch-name"

# Full parameters
./scripts/hypothesis_test_automation.sh \
  "cu1-redis-cache" \
  "hypothesis/cu1-redis-cache" \
  "/Users/nguythe/DevAge/projects/AiCan_Read" \
  "/api/storybook-patterns" \
  450 \
  0.0
```

**What it does:**
1. Deploys to Vercel canary
2. Collects metrics (n=30 samples, ~15 min)
3. Calculates NNP score
4. Writes outcome lock
5. Posts STATUS to Team Bus

**Output:**
- Outcome lock: `/Users/nguythe/DevAge/outcome_locks/hypothesis-[id].json`
- STATUS message on Issue #216

---

## 📊 NNP Score Calculation

**Formula:**
```
NNP = (Stability × 0.2) + (Performance × 0.25) + (Quality × 0.2) + (Value × 0.25) + (Reliability × 0.1)
```

**Components:**
- **Stability (0.0-1.0):** No error rate increase
  - 1.0 if error_rate ≤ baseline
  - 0.0 if error_rate > baseline

- **Performance (0.0-1.0):** Latency improvement
  - 1.0 if ≥50% improvement
  - 0.75 if ≥20% improvement
  - 0.5 if ≥0% improvement
  - 0.0 if regression

- **Quality (0.0-1.0):** Test pass rate
  - 1.0 if all tests pass
  - 0.0 if any test fails

- **Value (0.0-1.0):** Business impact
  - 1.0 if ≥70% improvement
  - 0.8 if ≥40% improvement
  - 0.6 if ≥20% improvement
  - 0.3 if <20% improvement

- **Reliability (0.0-1.0):** Consistency
  - 0.95 if σ < 10% of mean
  - Lower if high variance

**Decision Thresholds:**
- ≥0.70: KEEP
- 0.40-0.69: INTEGRATE
- <0.40: OMIT

---

## 📈 Success Metrics

### Per Cycle (Target: ≤90 min)

**Timeline Checkpoints:**
- T+0: DIRECTIVE posted
- T+5 min: All agents ACKed ✅
- T+30 min: All canaries deployed ✅
- T+48 min: All results measured (n=30) ✅
- T+60 min: KIO_DECISION posted ✅
- T+90 min: Winner merged ✅

**Quality Gates:**
- Keep rate: 50-70% (neural network pruning)
- Zero regressions: 100% (guardrails enforce)
- Statistical significance: p < 0.05 for all tests
- Effect size: ≥20% for KEEP decisions

### Cumulative (30 days)

**Targets:**
- Total cycles: ≥10
- Average cycle time: ≤75 minutes
- Keep rate: 50-70%
- Zero P0 regressions
- 100% auditability (outcome locks)

---

## 🔍 Verification Commands

### Check Team Bus Activity
```bash
# View recent comments on Issue #216
gh issue view 216 --repo nguythe/DevAge --comments | tail -50

# Search for specific message type
gh issue view 216 --repo nguythe/DevAge --comments | grep -A 10 "\[DIRECTIVE\]"
gh issue view 216 --repo nguythe/DevAge --comments | grep -A 10 "\[STATUS\]"
gh issue view 216 --repo nguythe/DevAge --comments | grep -A 10 "\[KIO_DECISION\]"
```

### Check Outcome Locks
```bash
# List all hypothesis outcome locks
ls -lh /Users/nguythe/DevAge/outcome_locks/hypothesis-*.json

# Count total hypotheses tested
ls -1 /Users/nguythe/DevAge/outcome_locks/hypothesis-*.json | wc -l

# View specific outcome lock
cat /Users/nguythe/DevAge/outcome_locks/hypothesis-cu1-redis-cache.json | jq '.'

# Verify NNP score and decision
cat /Users/nguythe/DevAge/outcome_locks/hypothesis-cu1-redis-cache.json | jq '.experiment_id, .outcome, .score'
```

### Check Vercel Deployments
```bash
# List recent deployments
vercel ls --token="$VERCEL_TOKEN"

# Check specific deployment status
vercel inspect [deployment-url] --token="$VERCEL_TOKEN"
```

### Check Git Branches
```bash
# List hypothesis branches
git branch -a | grep hypothesis

# Check branch status
git log --oneline --graph hypothesis/cu1-redis-cache
```

---

## 🚨 Troubleshooting

### Issue: Agent doesn't ACK within 5 minutes

**Resolution:**
1. Check agent availability (is session active?)
2. Verify Team Bus accessible (gh issue view 216)
3. Ping agent directly in their interface
4. Consider extending timeline (+10 min)
5. If still blocked, reassign slot to available agent

### Issue: Canary deployment fails

**Resolution:**
1. Check Vercel token: `echo $VERCEL_TOKEN`
2. Verify project exists: `vercel ls`
3. Check branch builds: `npm run build` locally
4. Review error logs: `vercel logs [deployment-url]`
5. If unfixable, mark hypothesis as OMIT, move to next

### Issue: Metrics show regression

**Resolution:**
1. **Automatic:** Guardrails trigger rollback
2. Agent marks hypothesis as FAIL
3. NNP score calculated (likely <0.40 = OMIT)
4. Outcome lock documents regression
5. Post-mortem: Why did hypothesis fail?

### Issue: Multiple hypotheses have same NNP score

**Resolution:**
1. Use secondary criteria:
   - Lowest latency wins
   - Lowest complexity wins
   - Easiest to maintain wins
2. Document tie-breaker reason in KIO_DECISION
3. Consider KEEP both if room in timeline

### Issue: No hypothesis achieves NNP ≥ 0.70

**Resolution:**
1. Check if any INTEGRATE (0.40-0.69)
   - If yes: Document for future iteration
   - If no: All OMIT, blocker remains
2. Root cause analysis: Why did all fail?
3. New DIRECTIVE with revised hypotheses
4. Consider different approach or acceptance criteria

---

## 📚 References

**Full Protocol:**
- `/Users/nguythe/DevAge/docs/TEAM_BUS_HYPOTHESIS_TESTING_PROTOCOL.md` (37KB, 1,198 lines)

**Message Templates:**
- `/Users/nguythe/DevAge/docs/bus_message_templates/DIRECTIVE_template.md`
- `/Users/nguythe/DevAge/docs/bus_message_templates/ACK_template.md`
- `/Users/nguythe/DevAge/docs/bus_message_templates/STATUS_template.md`
- `/Users/nguythe/DevAge/docs/bus_message_templates/KIO_DECISION_template.md`

**Automation:**
- `/Users/nguythe/DevAge/scripts/hypothesis_test_automation.sh` (7.3KB, 280 lines)

**Related SOPs:**
- SOP v23.0: `/Users/nguythe/DevAge/CLAUDE.md`
- SOP v14 Bus Schema: `/Users/nguythe/DevAge/DevAge/SOP_v14_BUS_SCHEMA.md`
- ADSM Collaboration: `/Users/nguythe/DevAge/DevAge/docs/CU2_CC2_ADSM_COLLABORATION.md`
- ADSM Fail Fast: `/Users/nguythe/DevAge/DevAge/ADSM_FAIL_FAST_PROTOCOL.md`

**Team Bus:**
- Issue #216: `gh issue view 216 --repo nguythe/DevAge`
- Comment: `gh issue comment 216 --repo nguythe/DevAge --body "message"`

---

## 🎯 Decision Tree (Flowchart)

```
START: Blocker identified
    ↓
CC1: Post DIRECTIVE (T+0)
    ├→ 3 agents assigned
    ├→ 3 hypotheses defined
    ├→ Timeline: 90 minutes
    ↓
Agents: ACK (T+5 min)
    ├→ All ACK? YES → Continue
    └→ Timeout? → Troubleshoot (ping, reassign)
    ↓
Agents: Parallel execution (T+5 to T+48 min)
    ├→ Implement hypothesis
    ├→ Deploy to 1% canary
    ├→ Collect metrics (n=30)
    ├→ Calculate NNP
    ├→ Post STATUS
    ↓
CC1: Analyze results (T+48 to T+60 min)
    ├→ Rank by NNP (descending)
    ├→ Winner = highest NNP
    ├→ Check NNP ≥ 0.70
    ↓
Winner found (NNP ≥ 0.70)?
    ├→ YES → KEEP
    │   ├→ Post KIO_DECISION
    │   ├→ Merge to main
    │   ├→ Deploy 100%
    │   └→ Monitor 24 hours
    │
    └→ NO → Check INTEGRATE (0.40-0.69)
        ├→ YES → Document for future
        └→ NO → All OMIT
            ├→ RCA: Why did all fail?
            └→ New DIRECTIVE with revised hypotheses
    ↓
END: Blocker resolved OR new cycle needed
```

---

## ✅ Checklist (For CC1 Before Posting DIRECTIVE)

**Pre-flight:**
- [ ] Blocker clearly defined (Issue #, description, metrics)
- [ ] Baseline metrics measured (latency, error rate, etc.)
- [ ] 3 agents available (Cursor 1, Claude Code 2, ChatGPT 1)
- [ ] 3 hypotheses defined (feasible, measurable)
- [ ] Timeline realistic (90 minutes)
- [ ] Guardrails defined (error rate, latency thresholds)
- [ ] Outcome locks directory exists (`outcome_locks/`)
- [ ] Team Bus accessible (`gh issue view 216`)

**During execution:**
- [ ] All agents ACKed within 5 minutes
- [ ] Monitoring Team Bus for STATUS updates
- [ ] Outcome locks being written
- [ ] No guardrail violations

**Post-decision:**
- [ ] KIO_DECISION posted with ranking
- [ ] Winner merged to main (if KEEP)
- [ ] OMIT branches deleted
- [ ] INTEGRATE hypotheses documented
- [ ] 24-hour monitoring scheduled
- [ ] Post-mortem scheduled (learning)

---

**Last Updated:** 2025-11-04T12:07:52Z
**Status:** ✅ READY FOR PRODUCTION USE
