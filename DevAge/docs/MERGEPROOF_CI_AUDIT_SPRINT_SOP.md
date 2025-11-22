# MergeProof CI Audit Sprint - Internal SOP

**Version:** 1.0  
**Date:** 2025-11-21  
**Authority:** CG Directive (Issue #2398)  
**Status:** ACTIVE  
**Scope:** Pilot CI audit service (human-delivered)

---

## Overview

**What we sell:**
- 1-2 week CI/test-health audit sprint on one repo
- Human-delivered pilot service (not automated bot)
- Before/after metrics + recommendations

**What we don't sell (yet):**
- Autonomous CI bot
- Auto-merge guarantees
- Compliance guarantees

---

## Sprint Definition of Done

A sprint is complete when ALL are true:

1. ✅ Baseline harness JSON exists (pre-sprint state)
2. ✅ Post-sprint harness JSON exists (post-intervention state)
3. ✅ Delta summary generated (scripted, not hand-typed)
4. ✅ Narrative report derived from JSON artifacts
5. ✅ All artifacts committed to git with git SHA binding
6. ✅ Client has received all deliverables

---

## Step-by-Step Execution Protocol

### Phase 1: Pre-Sprint Setup (CU2)

**Duration:** 30 minutes

1. **Receive client repo access**
   - Clone or access client repository
   - Verify repository structure
   - Note: Current test baseline state

2. **Run baseline harness**

```bash
cd /path/to/client/repo
python3 /Users/nguythe/DevAge/scripts/mergeproof_test_harness.py \
  --output /Users/nguythe/DevAge/mergeproof_evals/client_<ID>_baseline.json \
  --summary
```

3. **Commit baseline artifact**

```bash
cd /Users/nguythe/DevAge
git add mergeproof_evals/client_<ID>_baseline.json
git commit -m "feat(mergeproof): Baseline harness for client <ID>"
git push
```

4. **Log event to bus**

```bash
/Users/nguythe/DevAge/bus/cc_bus_append.sh '{
  "from":"CU2",
  "to":"Team Bus",
  "priority":"P0",
  "sop":"v25.2",
  "type":"STATUS",
  "ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
  "correlation_id":"mergeproof-baseline-client-<ID>",
  "stream":"execution",
  "payload":{
    "task":"MergeProof baseline harness completed",
    "client_id":"<ID>",
    "baseline_artifact":"mergeproof_evals/client_<ID>_baseline.json",
    "status":"READY_FOR_SPRINT"
  }
}'
```

---

### Phase 2: Sprint Execution (CU2 + CU1 coordination)

**Duration:** 1-2 weeks (as contracted)

1. **Test health improvements**
   - Fix failing tests
   - Resolve import errors
   - Improve test coverage
   - Document changes

2. **Track time spent**

```bash
# Log time to monetization log
python3 << 'PYTHON'
import csv
import datetime
from pathlib import Path

log_path = Path("monetization/monetization_log_202511.csv")
headers = ["ts","experiment_id","lead_id","channel","stage","revenue","time_spent_hours","notes"]

row = {
    "ts": datetime.datetime.utcnow().isoformat() + "Z",
    "experiment_id": "mergeproof_audit_client_<ID>",
    "lead_id": "client_<ID>",
    "channel": "audit_service",
    "stage": "sprint_in_progress",
    "revenue": "0",  # Will update on completion
    "time_spent_hours": "<actual_hours>",
    "notes": "Sprint execution work"
}

# Append to log (atomic write per SOP §5)
with log_path.open("a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=headers)
    w.writerow(row)
PYTHON
```

---

### Phase 3: Post-Sprint Artifacts (CU2)

**Duration:** 1 hour

1. **Run post-sprint harness**

```bash
cd /path/to/client/repo
python3 /Users/nguythe/DevAge/scripts/mergeproof_test_harness.py \
  --output /Users/nguythe/DevAge/mergeproof_evals/client_<ID>_post_sprint.json \
  --summary
```

2. **Compute delta**

```bash
cd /Users/nguythe/DevAge
python3 mergeproof_evals/compute_delta.py \
  --baseline mergeproof_evals/client_<ID>_baseline.json \
  --post mergeproof_evals/client_<ID>_post_sprint.json \
  --output mergeproof_evals/client_<ID>_delta_summary.json \
  --summary
```

3. **Generate narrative report** (CC1 or manual)

```bash
# Use delta summary JSON to generate report
python3 scripts/generate_audit_report.py \
  --delta mergeproof_evals/client_<ID>_delta_summary.json \
  --output docs/client_<ID>_audit_report.md
```

4. **Commit all artifacts**

```bash
git add mergeproof_evals/client_<ID>_*.json
git add docs/client_<ID>_audit_report.md
git commit -m "feat(mergeproof): Post-sprint artifacts for client <ID>

- Post-sprint harness JSON
- Delta summary (scripted)
- Narrative report (derived from JSON)
- Git SHA: $(git rev-parse HEAD)"
git push
```

5. **Log completion event**

```bash
/Users/nguythe/DevAge/bus/cc_bus_append.sh '{
  "from":"CU2",
  "to":"Team Bus",
  "priority":"P0",
  "sop":"v25.2",
  "type":"STATUS",
  "ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
  "correlation_id":"mergeproof-post-sprint-client-<ID>",
  "stream":"execution",
  "payload":{
    "task":"MergeProof post-sprint artifacts completed",
    "client_id":"<ID>",
    "artifacts":[
      "mergeproof_evals/client_<ID>_post_sprint.json",
      "mergeproof_evals/client_<ID>_delta_summary.json",
      "docs/client_<ID>_audit_report.md"
    ],
    "status":"READY_FOR_DELIVERY"
  }
}'
```

---

### Phase 4: Client Delivery (CU1)

**Duration:** 15 minutes

1. **Package deliverables**
   - Baseline JSON
   - Post-sprint JSON
   - Delta summary JSON
   - Narrative report (Markdown/PDF)

2. **Update monetization log**

```bash
# Log final revenue/time
python3 << 'PYTHON'
import csv
import datetime
from pathlib import Path

log_path = Path("monetization/monetization_log_202511.csv")
headers = ["ts","experiment_id","lead_id","channel","stage","revenue","time_spent_hours","notes"]

row = {
    "ts": datetime.datetime.utcnow().isoformat() + "Z",
    "experiment_id": "mergeproof_audit_client_<ID>",
    "lead_id": "client_<ID>",
    "channel": "audit_service",
    "stage": "closed_won",
    "revenue": "<actual_revenue>",
    "time_spent_hours": "<total_hours>",
    "notes": "Audit sprint completed, deliverables sent"
}

with log_path.open("a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=headers)
    w.writerow(row)
PYTHON
```

3. **Update experiment config**

```yaml
# In EXPERIMENTS_MERGEPROOF.yaml
mergeproof_audit_client_<ID>:
  status: completed
  n: 1
  revenue_total: <amount>
  time_total_hours: <hours>
  revenue_per_hour: <calc>
```

4. **Deliver to client**
   - Email artifacts + report
   - Schedule follow-up call (optional)

---

## Validation & Quality Gates

### Before Delivery (CU3)

1. **Claims hygiene check**

```bash
python3 scripts/verify_claim.py --strict
```

2. **Verify all artifacts exist**

```bash
test -f mergeproof_evals/client_<ID>_baseline.json || exit 1
test -f mergeproof_evals/client_<ID>_post_sprint.json || exit 1
test -f mergeproof_evals/client_<ID>_delta_summary.json || exit 1
test -f docs/client_<ID>_audit_report.md || exit 1
```

3. **Verify delta is scripted (not hand-typed)**

```bash
# Delta summary must be JSON (scripted output)
python3 -c "import json; json.load(open('mergeproof_evals/client_<ID>_delta_summary.json'))"
```

### After Delivery

1. **Update sprint metrics in EXPERIMENTS_MERGEPROOF.yaml**
2. **Re-run monetization sprint planner** (if new data)

```bash
python3 scripts/monetization_sprint.py
```

3. **Post completion event to bus**

---

## Role Assignments

### CU1 (Revenue/Outbound)
- ✅ Client communication
- ✅ Monetization log entries
- ✅ Revenue tracking
- ✅ Final delivery

### CU2 (Infra/Harness)
- ✅ Harness execution (baseline + post-sprint)
- ✅ Delta computation
- ✅ Artifact management
- ✅ Git commits

### CU3 (Claims/Safety)
- ✅ Claims hygiene validation
- ✅ Report review (ensures no overclaims)
- ✅ Deliverable verification

### CC1 (Delivery Automation)
- ✅ JSON → Markdown/PDF report generation
- ✅ Template maintenance
- ✅ Report formatting

### CC2 (MLOps/Statistical)
- ✅ Experiment status gating (n≥30, EV thresholds)
- ✅ Statistical validation
- ✅ Integration with scientific_pruner.py

---

## Example Artifact Structure

```
mergeproof_evals/
├── client_ACME_baseline.json          # Pre-sprint harness output
├── client_ACME_post_sprint.json       # Post-sprint harness output
├── client_ACME_delta_summary.json     # Computed delta (scripted)
└── compute_delta.py                   # Delta computation script

docs/
└── client_ACME_audit_report.md        # Narrative report (derived from JSON)

monetization/
├── monetization_log_202511.csv        # All monetization events
└── validation_reports/
    └── VALIDATION_REPORT_mergeproof_audit_client_ACME_2025-11-21.json
```

---

## Anti-Patterns (What NOT to Do)

❌ **Hand-type metrics** in reports (must use script output)  
❌ **Skip baseline** harness (cannot compute delta)  
❌ **Skip git commits** (artifacts must be versioned)  
❌ **Skip monetization log** (no revenue attribution)  
❌ **Overclaim capabilities** (must stay "pilot audit service")  
❌ **Skip claims hygiene check** (legal/compliance risk)

---

## Success Metrics

**Per Sprint:**
- ✅ All 4 deliverables exist (baseline, post, delta, report)
- ✅ Delta is scripted (not hand-typed)
- ✅ Revenue logged correctly
- ✅ Client receives deliverables
- ✅ Artifacts committed to git

**Per Quarter:**
- n ≥ 30 completed sprints
- Statistical validation of outcomes
- EV thresholds met for promotion

---

**Status:** ✅ SOP ACTIVE  
**Authority:** CG Directive + SOP v25.2  
**Next Review:** When n ≥ 30 or after 10 completed sprints

