# Pilot Service Execution Checklist - CG Directive Compliance

**Date:** 2025-11-21  
**Authority:** CG STATUS/DIRECTIVE (Issue #2398)  
**Status:** Ready for CU1/CU2/CU3 execution  
**Mode:** PRODUCTION (Revenue Generation)

---

## Terminal Execution Sequence

### Step 1: Sync & Verify Environment

```bash
cd /Users/nguythe/DevAge
git checkout main
git pull origin main

# Verify key files exist
test -f scripts/verify_claim.py && echo "✓ Claims verifier"
test -f scripts/monetization_sprint.py && echo "✓ Sprint planner"
test -f mergeproof_evals/compute_delta.py && echo "✓ Delta script"
test -d monetization/validation_reports && echo "✓ Validation reports dir"
```

---

### Step 2: CU1 - Outbound Execution & Logging

**Task:** Execute `mp_ci_starter_399_email_cto` batch and log outcomes

**Actions:**
1. Send 20-50 warm outbound messages (CTO/VP Eng segment)
2. Log each send to CSV:

```bash
# CSV structure per CG directive:
# ts, experiment_id, lead_id, channel, stage, revenue, time_spent_hours, notes

python3 << 'PYTHON'
import csv
import datetime
from pathlib import Path

log_path = Path("monetization/monetization_log_202511.csv")
log_path.parent.mkdir(parents=True, exist_ok=True)

headers = ["ts", "experiment_id", "lead_id", "channel", "stage", "revenue", "time_spent_hours", "notes"]

# Example row (replace with actual sends):
row = {
    "ts": datetime.datetime.utcnow().isoformat() + "Z",
    "experiment_id": "mp_ci_starter_399_email_cto",
    "lead_id": "cto_example_1",
    "channel": "email",
    "stage": "sent",
    "revenue": "0",
    "time_spent_hours": "0.1",
    "notes": "warm intro"
}

write_header = not log_path.exists()
with log_path.open("a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=headers)
    if write_header:
        w.writeheader()
    w.writerow(row)

print(f"✓ Logged to {log_path}")
PYTHON
```

3. After batch completion, generate validation report:

```bash
# Generate validation report YAML
python3 experiments/outcome_locks/generate_outcome_lock.py \
  --experiment-id mp_ci_starter_399_email_cto \
  --git-sha $(git rev-parse HEAD) \
  --log-glob "monetization/monetization_log_*.csv" \
  --output monetization/validation_reports/VALIDATION_REPORT_mp_ci_starter_399_$(date +%Y-%m-%d).json
```

4. Append bus event:

```bash
/Users/nguythe/DevAge/bus/cc_bus_append.sh '{"from":"CU1","to":"Team Bus","priority":"P0","sop":"v25.2","type":"STATUS","ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'","correlation_id":"cu1-mp-ci-starter-399-batch","stream":"monetization","payload":{"task":"mp_ci_starter_399_email_cto outbound batch executed","experiment_id":"mp_ci_starter_399_email_cto","batch_size":20,"logged_to":"monetization/monetization_log_202511.csv","validation_report":"monetization/validation_reports/VALIDATION_REPORT_mp_ci_starter_399_*.json"}}'
```

---

### Step 3: CU2 - Case Study Harness Artifacts

**Task:** Generate baseline/post-sprint JSONs + delta script

**Actions:**

1. Run baseline harness:

```bash
cd /Users/nguythe/DevAge
python3 scripts/mergeproof_test_harness.py \
  --output mergeproof_evals/mergeproof_case_baseline.json \
  --summary
```

2. After test hardening sprint, run post-sprint harness:

```bash
python3 scripts/mergeproof_test_harness.py \
  --output mergeproof_evals/mergeproof_case_post_sprint.json \
  --summary
```

3. Compute delta:

```bash
python3 mergeproof_evals/compute_delta.py \
  --baseline mergeproof_evals/mergeproof_case_baseline.json \
  --post mergeproof_evals/mergeproof_case_post_sprint.json \
  --output mergeproof_evals/delta_summary.json \
  --summary
```

4. Update internal case study doc to use delta script output (not hard-coded numbers)

5. Append bus event:

```bash
/Users/nguythe/DevAge/bus/cc_bus_append.sh '{"from":"CU2","to":"Team Bus","priority":"P0","sop":"v25.2","type":"STATUS","ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'","correlation_id":"cu2-case-study-artifacts","stream":"execution","payload":{"task":"Case study harness artifacts generated","artifacts":["mergeproof_evals/mergeproof_case_baseline.json","mergeproof_evals/mergeproof_case_post_sprint.json","mergeproof_evals/compute_delta.py","mergeproof_evals/delta_summary.json"]}}'
```

---

### Step 4: CU3 - Claims Hygiene PR

**Task:** Audit and fix unsafe claims, wire Scientific Gate

**Actions:**

1. Run claims verifier:

```bash
python3 scripts/verify_claim.py --strict > monetization/_generated/claims_audit_$(date +%Y%m%d).log 2>&1
cat monetization/_generated/claims_audit_$(date +%Y%m%d).log
```

2. For each failing file, rewrite unsafe claims:
   - ❌ "production-ready CI bot" → ✅ "pilot CI audit service"
   - ❌ "fully automated" → ✅ "human-delivered with automated tooling"
   - ❌ "auto-merge guarantees" → ✅ "no automation guarantees"
   - ❌ "compliance guarantees" → ✅ "no compliance guarantees"

3. Wire Scientific Gate to enforce:

```bash
# Add to .github/workflows/aican-scientific-gate.yml:
- name: Claims hygiene check
  run: |
    python3 scripts/verify_claim.py --strict
```

4. Create PR:

```bash
git checkout -b feat/mergeproof-claims-hygiene
git add .
git commit -m "feat(claims): MergeProof claims hygiene + Scientific Gate enforcement

- Replace 'production-ready CI bot' with 'pilot CI audit service'
- Remove automation/compliance guarantees
- Wire verify_claim.py into Scientific Gate CI
- Per CG directive: No unsafe claims until n ≥ 30 validated"
git push origin feat/mergeproof-claims-hygiene
gh pr create --title "feat(claims): MergeProof claims hygiene + Scientific Gate" --body "Per CG directive: Ensures all MergeProof marketing claims align with 'pilot CI audit service' positioning until n ≥ 30 validated."
```

---

## Verification (After Execution)

### CU1 Verification:

```bash
# Verify CSV logged correctly
wc -l monetization/monetization_log_202511.csv
grep "mp_ci_starter_399_email_cto" monetization/monetization_log_202511.csv | wc -l

# Verify validation report exists
ls -la monetization/validation_reports/VALIDATION_REPORT_mp_ci_starter_399_*.json

# Verify bus event
tail -5 bus/message_bus.jsonl | grep "mp_ci_starter_399"
```

### CU2 Verification:

```bash
# Verify artifacts exist
test -f mergeproof_evals/mergeproof_case_baseline.json && echo "✓ Baseline"
test -f mergeproof_evals/mergeproof_case_post_sprint.json && echo "✓ Post-sprint"
test -f mergeproof_evals/compute_delta.py && echo "✓ Delta script"

# Verify delta script works
python3 mergeproof_evals/compute_delta.py \
  --baseline mergeproof_evals/mergeproof_case_baseline.json \
  --post mergeproof_evals/mergeproof_case_post_sprint.json \
  --summary
```

### CU3 Verification:

```bash
# Verify claims verifier passes
python3 scripts/verify_claim.py --strict

# Verify PR created
gh pr list --head feat/mergeproof-claims-hygiene

# Verify CI includes claims check
grep "verify_claim" .github/workflows/aican-scientific-gate.yml
```

---

## R&D Items (Delegated to Research Agents)

**Power Analysis (P1 - Research):**
- `experiments/outcome_locks/generate_outcome_lock.py` needs power analysis function
- Delegate to: TAA1st (Statistician agent)
- Task: Implement `compute_power()` per SOP §6 (power ≥0.80 for production)

**Enhanced Verification Blocks (P2 - Research):**
- Scripts need verification JSON output per SOP §5
- Delegate to: CU3 or CC2
- Task: Add verification blocks to all production scripts

**Integration Tests (P2 - Research):**
- Add pytest tests with real CSV samples
- Delegate to: CU2
- Task: Create integration test suite for outcome lock generator

**Bus Schema V3 Research (P2 - Research):**
- Confirm actual coordination directory structure
- Delegate to: CC1 (Infrastructure agent)
- Task: Document actual bus directory structure, update workflow if needed

---

## Production Readiness Checklist

**P0 Production Items:**
- ✅ `bus_backlog_metrics.py` - Ready (paths configurable)
- ✅ `generate_outcome_lock.py` - Ready (CSV mapping works)
- ✅ `compute_delta.py` - Ready (just created)
- ✅ `bus-health.yml` - Ready (paths in env vars)
- ⏳ Validation report structure - Pending CU1 execution
- ⏳ Claims hygiene PR - Pending CU3 execution

**R&D Items (Delegated):**
- ⏳ Power analysis - Delegated to TAA1st
- ⏳ Verification blocks - Delegated to CU3/CC2
- ⏳ Integration tests - Delegated to CU2
- ⏳ Bus schema documentation - Delegated to CC1

---

## Next Logical Step: Execute Production Checklist

**Immediate (This Session):**
1. ✅ CG bus comment ready to paste (provided to user)
2. ✅ Delta script created and validated
3. ✅ Execution checklist documented
4. ⏳ **User Action Required:** Paste CG bus comment to Issue #2398
5. ⏳ **CU1 Action:** Execute outbound batch + logging
6. ⏳ **CU2 Action:** Run harness + generate delta artifacts
7. ⏳ **CU3 Action:** Claims hygiene audit + PR

**Production Focus:**
- All items above generate revenue or protect revenue claims
- R&D items explicitly delegated to research agents
- No blocking on R&D for production execution

---

**Status:** ✅ PRODUCTION CHECKLIST READY  
**Authority:** CG Directive (Issue #2398)  
**Mode:** Execute → Validate → Ship → Learn

