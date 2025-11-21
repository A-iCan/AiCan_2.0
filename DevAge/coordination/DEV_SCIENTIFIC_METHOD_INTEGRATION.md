# Dev Scientific Method Integration Plan
**Date:** 2025-11-21  
**Status:** DROP-IN CODE READY - CU Integration Required  
**Authority:** CG (Integration Plan)

---

## Executive Summary

**Delivered:**
- ✅ `aican_dev/dev_scientific_method.py` - Core module (stdlib-only, drop-in)
- ✅ `scripts/devage_subagent_scheduler.py` - CLI wrapper for CU/workers
- ✅ `aican_dev/__init__.py` - Package init

**Integration Plan:**
1. **Step A**: Drop in files and commit (smoke test)
2. **Step B**: Use as monetization experiment bus
3. **Step C**: Hook metrics into registry
4. **Step D**: Wire Scientific Pruner / dashboards

**Risk Mitigation:**
- Pure stdlib → zero CI risk from dependencies
- No mutation of existing workflows → 0 regression until intentionally wired
- File-based registry → safe for low-concurrency, single-writer per machine

---

## 1. What This Provides

### 1.1 Core Components

**Experiment Model:**
- Hypothesis + EV score (0-10 scale)
- Stage lifecycle: draft → queued → running → ci_gate → market_test → completed/pruned
- Status: pending → in_progress → succeeded/failed/blocked
- Metrics: time-stamped snapshots (CI pass rate, revenue, conversion, etc.)

**Experiment Registry:**
- Append-only JSONL: `.aican/experiments/experiments.log`
- Human-greppable, git-friendly
- Replay history to reconstruct current state

**Loss Function:**
- Hard constraints: e.g., `ci_pass_rate >= 0.99` (infinite loss if violated)
- Weighted metrics: revenue (+), conversion (+), build duration (-), failures (-)
- Single scalar for comparison → feed into Scientific Gate / Pruner

**DevAge Subagent Scheduler:**
- Task queue with max-inflight limits per kind
- Prevents R&D from starving production agents
- CLI-friendly: JSON I/O for CU/workers

---

### 1.2 What It Does NOT Do (Intentionally)

**Omitted (for 0-regression):**
- ❌ Does NOT touch `.github/workflows/*` or Scientific Gate
- ❌ Does NOT auto-merge PRs / gate merges by itself
- ❌ Does NOT call external APIs (CRMs, email providers, etc.)
- ❌ Does NOT decide which outbound sequences to generate

**Rationale:** Wiring belongs in Cursor agents / dev workflow, so you can iterate locally and only promote patterns that move revenue without breaking CI.

---

## 2. Integration Steps (CU Execution Plan)

### Step A: Drop in Files and Commit

**From repo root, CU should:**

```bash
# 1) Verify files exist
cd /Users/nguythe/DevAge/worktrees/cu1-merge-deploy
ls -la aican_dev/dev_scientific_method.py
ls -la scripts/devage_subagent_scheduler.py

# 2) Quick smoke test
python3 scripts/devage_subagent_scheduler.py --help

# Expected output: Shows subcommands (submit, lease, complete, losses, list)
```

**If smoke test passes:**
- ✅ Files are syntactically correct
- ✅ Module imports work
- ✅ CLI is functional

**Commit:**
```bash
git add aican_dev/ scripts/devage_subagent_scheduler.py
git commit -m "feat(dev-method): Add Dev Scientific Method core module + CLI

Core Module:
- aican_dev/dev_scientific_method.py - Experiment registry, loss function, scheduler
- Pure stdlib implementation (no external dependencies)
- Append-only JSONL for experiments and tasks

CLI:
- scripts/devage_subagent_scheduler.py - Thin wrapper for CU/workers
- Commands: submit, lease, complete, losses, list

Status: Drop-in code ready for CU integration"
```

---

### Step B: Use as Monetization Experiment Bus

**Concrete flows CU should implement:**

#### B.1 When spinning up a new outbound test:

**Examples:**
- New ICP + pitch
- New email copy style
- New bundle / price structure

**CU should call:**

```bash
python3 scripts/devage_subagent_scheduler.py submit \
  --root .aican \
  --hypothesis "Offer X to ICP Y via cold email sequence Z" \
  --ev-score 8.0 \
  --kind monetization.email \
  --tag monetization --tag outbound --tag email \
  --payload '{"icp": "founders/CTOs of 15-50 engineer teams", "offer": "$300/month pilot", "channel": "cold_email"}'
```

**The `payload` JSON** is for the subagent (e.g., model name, ICP description, constraints).

**Expected output:**
```json
{
  "experiment": {
    "id": "<UUID>",
    "hypothesis": "...",
    "ev_score": 8.0,
    "stage": "queued",
    "status": "pending",
    ...
  },
  "task": {
    "id": "<UUID>",
    "experiment_id": "<UUID>",
    "kind": "monetization.email",
    "status": "queued",
    ...
  }
}
```

---

#### B.2 DevAge Worker Loop (Cursor background agent / cron):

**Pseudocode CU should implement:**

```bash
#!/bin/bash
# scripts/devage_worker_loop.sh

while true; do
  # Lease next task
  TASK_JSON=$(python3 scripts/devage_subagent_scheduler.py lease --root .aican)
  
  # Parse JSON (use jq or Python)
  TASK_ID=$(echo "$TASK_JSON" | python3 -c "import json, sys; data = json.load(sys.stdin); print(data['task']['id'] if data['task'] else '')")
  
  if [ -z "$TASK_ID" ]; then
    # No tasks available, sleep and retry
    sleep 60
    continue
  fi
  
  # Extract task details
  TASK_KIND=$(echo "$TASK_JSON" | python3 -c "import json, sys; data = json.load(sys.stdin); print(data['task']['kind'])")
  TASK_PAYLOAD=$(echo "$TASK_JSON" | python3 -c "import json, sys; data = json.load(sys.stdin); print(json.dumps(data['task']['payload']))")
  
  # Feed payload into your LLM / toolchain
  # Run outbound or CI refactor experiment
  # ... your execution logic here ...
  
  # Compute summary + metrics (e.g. demos_booked, emails_sent, revenue_usd)
  SUMMARY="Sent 50 emails; 5 replies; 2 demos booked."
  
  # Mark task as completed
  python3 scripts/devage_subagent_scheduler.py complete \
    --root .aican \
    --task-id "$TASK_ID" \
    --success \
    --summary "$SUMMARY"
  
  # Separately, update Experiment metrics via Python API (see Step C)
done
```

**Note:** This is pseudocode. CU should adapt to their actual execution environment (Cursor agents, Python workers, etc.).

---

### Step C: Hook Metrics into Registry

**Inside your monetization/analytics code (Python), CU should use:**

```python
from pathlib import Path
from aican_dev.dev_scientific_method import ExperimentRegistry

root = Path(".aican")
reg = ExperimentRegistry(root / "experiments")

# Update experiment with metrics after task completion
reg.update_experiment(
    experiment_id=exp_id,
    stage="market_test",
    status="in_progress",
    metrics={
        "revenue_usd": 123.45,
        "signup_conversion_rate": 0.08,
        "ci_pass_rate": 1.0,          # pulled from CI status
        "build_duration_s": 120.5,    # pulled from CI metrics
    },
)
```

**Where to call this:**
- After task completion in worker loop
- From monetization analytics scripts
- From CI post-build hooks (for CI metrics)
- From Stripe webhook handlers (for revenue metrics)

**Key principle:** Metrics should come from **verifiable systems** (CI API, Stripe, CRM), not agent self-reporting.

---

### Step D: Wire Scientific Pruner / Dashboards

**Scientific Pruner / reporting script can call:**

```bash
python3 scripts/devage_subagent_scheduler.py losses --root .aican > .aican/experiment_losses.json
```

**That JSON is rank-ordered by loss (best experiment first). You can:**

- Auto-promote low-loss experiments into "validated playbook"
- Auto-deprioritize or "prune" high-loss experiments (no more agent time)

**Example integration in Scientific Pruner:**

```python
# scripts/scientific_pruner.py (add to existing file)

from pathlib import Path
from aican_dev.dev_scientific_method import recompute_losses, LossFunction

def _compute_experiment_losses(root: Path) -> List[Tuple[str, float]]:
    """Compute losses for all experiments."""
    loss_fn = LossFunction()
    scored = recompute_losses(root, loss_fn=loss_fn)
    
    # Return (experiment_id, loss) pairs, sorted by loss (best first)
    return [(exp.id, loss) for exp, loss in scored]

# In PR review logic:
experiment_losses = _compute_experiment_losses(Path(".aican"))
for exp_id, loss in experiment_losses[:10]:  # Top 10 best
    if loss == float("inf"):
        # Hard constraint violated - block merge
        log(f"❌ Experiment {exp_id} violates hard constraint (infinite loss)")
        decision = KIODecision.OMIT
```

---

## 3. Adversarial Risk Analysis

### Risk 1: File-based Registry Under Concurrency

**Issue:** Safe for "low-concurrency DevAge," but not a fully locked DB.

**Mitigation:**
- Treat `.aican/` as a **single-writer** domain per machine (one CI job / one background worker writing)
- If you scale out, move the same API to a proper store (SQLite/Postgres) with the same datamodel
- Use file locks (`fcntl.flock()` on Linux, `msvcrt.locking()` on Windows) if multi-process

**Current state:** ✅ Safe for single-machine, single-writer use case

---

### Risk 2: Mis-tuned Loss Function = "Optimize for Wrong Thing"

**Issue:** Wrong weights → system might chase vanity metrics (opens, clicks) and ignore actual revenue or long-term customer value.

**Mitigation:**
- Start with **hard constraints** (CI pass rate, error budgets) before fiddling with weights
- Add guardrail metrics like "unsubscribe_rate" or "spam_complaint_rate" with *negative* weights
- Only after a few weeks of real data, tune weights based on retrospective analysis, not vibes

**Current state:** ✅ Conservative default weights + hard constraints

---

### Risk 3: Metric Gaming by Agents

**Issue:** If subagents can update metrics directly, they can "lie" to win in the loss function.

**Mitigation:**
- Restrict `metrics` updates to **trusted ingestion scripts** that pull from verifiable systems (CI API, Stripe, CRM)
- Keep the JSONL append-only; never "rewrite history" in automation
- Add validation in `ExperimentRegistry.update_experiment()` to reject suspicious metrics

**Current state:** ⚠️ No validation yet - CU should implement trusted ingestion layer

---

### Risk 4: Integration with Existing Scientific Gate / MergeProof

**Issue:** Deliberately did NOT wire this into current CI workflows or auto-merge flows to avoid remote 0-day regressions.

**Mitigation (CU should do):**
1. **First:** Use as **offline analytics + DevAge scheduler**
2. **Next:** Add CI job that:
   - Runs `losses`
   - Writes markdown summary as CI artifact / PR comment
3. **Later:** Optional "block merge if experiment behind this PR has infinite loss / CI below threshold"

**Current state:** ✅ Zero integration risk (not wired yet)

---

## 4. Terminal Commands for CU

**From repo root:**

```bash
# 1) Create dirs (already done if files exist)
mkdir -p aican_dev scripts

# 2) Smoke test
python3 scripts/devage_subagent_scheduler.py --help

# 3) Create .aican state root (optional; CLI will do it lazily)
mkdir -p .aican

# 4) Run toy experiment locally (sanity check)
python3 scripts/devage_subagent_scheduler.py submit \
  --root .aican \
  --hypothesis "TEST: dummy monetization experiment" \
  --ev-score 5 \
  --kind monetization.email \
  --payload '{"dummy": true}'

# 5) Lease the task
TASK_JSON=$(python3 scripts/devage_subagent_scheduler.py lease --root .aican)
echo "$TASK_JSON"

# 6) Extract task ID (replace <TASK_ID> with actual UUID)
TASK_ID=$(echo "$TASK_JSON" | python3 -c "import json, sys; data = json.load(sys.stdin); print(data['task']['id'] if data['task'] else '')")

# 7) Complete the task
python3 scripts/devage_subagent_scheduler.py complete \
  --root .aican \
  --task-id "$TASK_ID" \
  --success \
  --summary "Test run"

# 8) View losses
python3 scripts/devage_subagent_scheduler.py losses --root .aican

# 9) List experiments
python3 scripts/devage_subagent_scheduler.py list --root .aican
```

**Expected output:** All commands should succeed without errors.

---

## 5. Next Steps (After Integration)

**Phase 1: Offline Use (NOW)**
- ✅ Drop in files
- ✅ Smoke test
- ✅ Submit toy experiment
- ✅ Verify lease/complete workflow

**Phase 2: Monetization Bus (Week 1-2)**
- CU implements worker loop
- Hook metrics from CI/Stripe/CRM
- Start tracking real experiments

**Phase 3: Scientific Pruner Integration (Week 2-3)**
- Add `losses` call to Scientific Pruner
- Generate PR comments with experiment scores
- Optional: Block merges for infinite-loss experiments

**Phase 4: CI Integration (Week 3-4)**
- Add CI job to run `losses` and post summary
- Optional: Gate merges based on experiment loss

---

## 6. Success Criteria

**Phase 1 (Drop-in):**
- ✅ CLI smoke test passes
- ✅ Toy experiment can be submitted/leased/completed
- ✅ No errors or import failures

**Phase 2 (Monetization Bus):**
- ✅ Real experiments tracked in registry
- ✅ Metrics updated from verifiable sources
- ✅ Worker loop leases and completes tasks

**Phase 3 (Scientific Pruner):**
- ✅ Pruner can compute losses for all experiments
- ✅ PR comments include experiment scores
- ✅ Low-loss experiments promoted automatically

**Phase 4 (CI Integration):**
- ✅ CI job runs `losses` on every PR
- ✅ Infinite-loss experiments block merges (optional)
- ✅ Experiment dashboard shows live metrics

---

**Status:** ✅ Drop-in code ready  
**Next:** CU executes Step A (smoke test) and reports results

