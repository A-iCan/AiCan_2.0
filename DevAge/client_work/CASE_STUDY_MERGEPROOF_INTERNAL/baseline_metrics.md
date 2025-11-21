# Baseline Metrics - Before Audit

**Measurement Period:** 2025-11-20 (Pre-audit baseline)  
**Purpose:** Establish "before" state for case study comparison

---

## Internal System Health Metrics

### Script Reliability (Week of 2025-11-20)

| Script | Status | Failure Mode | Frequency |
|--------|--------|--------------|-----------|
| `monetization_autopilot.py` | ❌ FAILS | CONFIG stage: schema mismatch | 100% (blocks entire pipeline) |
| `offline_scientific_gate.py` | ⚠️ PARTIAL | Pruner: git checkout failures | 100% (all PRs fail checkout) |
| `check_monetization_config.py` | ❌ FAILS | Expects `mergeproof.experiments`, YAML has `experiments` | 100% |
| `scientific_pruner_hardened.py` | ⚠️ PARTIAL | Can analyze PRs but cannot test (no local branches) | 100% (analysis only, no testing) |

**Days with script breakage this week:** 7/7 (100%)  
**Estimated time lost to debugging:** 45-90 minutes/day

### Daily Loop Execution Time

- **Current state**: Cannot complete full loop (autopilot fails on first stage)
- **Time to identify failure**: ~2-5 minutes (CONFIG stage fails immediately)
- **Time to fix and retry**: N/A (requires schema change, not quick fix)
- **Time to manual workaround**: ~30-60 minutes (run scripts individually, skip autopilot)

**Baseline**: Full daily loop **not achievable** without manual intervention

---

## External Monetization Behavior Metrics

### Outbound Execution (Week of 2025-11-20)

| Metric | Target (URGENT_RENT_PLAN) | Actual | Gap |
|--------|---------------------------|--------|-----|
| Emails sent/day | 30 | 0-5 | -25 to -30 |
| Replies received | TBD | 0 | - |
| Calls booked | TBD | 0 | - |
| Paid audits closed | TBD | 0 | - |

**Root cause hypothesis**: Internal friction (broken scripts) consumes time that should go to outreach

### Experiment Execution

- **Planned experiments** (from URGENT_RENT_PLAN): Multiple P0 experiments identified
- **Executed experiments**: 0 (autopilot cannot generate reliable PLAN)
- **Data collected**: Minimal (no autopilot-generated logs)

---

## Code/CI Health Metrics

### Test Suite Status

- **Status**: Not run in baseline (skipped for speed)
- **Note**: Tests exist but not verified as part of daily loop

### Scientific Gate Status

- **GitHub Access**: ✅ FULL connectivity
- **Tests**: ⚠️ SKIPPED (not run in baseline)
- **Pruner**: ⚠️ PARTIAL (analysis works, testing fails)

### Schema Consistency

- **Tools with schema expectations**: 3+ (validator, sprint engine, gate)
- **Consistent schema**: 0 (each tool expects different structure)
- **Impact**: High (blocks autopilot, causes confusion)

---

## Key Findings Summary

1. **Autopilot is blocked** by schema mismatch (CONFIG stage fails 100%)
2. **Pruner cannot test PRs** (git checkout failures, branches not local)
3. **No reliable daily entrypoint** (scripts fail, require manual fixes)
4. **Outbound execution is zero** (no emails sent, no experiments run)
5. **Time lost to debugging**: 45-90 minutes/day estimated

---

## Next Steps

1. Run full audit (code health, automation health, monetization behavior)
2. Identify 3-5 high-leverage fixes
3. Implement fixes
4. Re-measure after 1-2 weeks
5. Generate case study document

