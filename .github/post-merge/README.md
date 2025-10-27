# Post-Merge Cost Optimization & Monitoring

**Correlation ID:** `cg-guardrails-20251027T110921Z`  
**Related PR:** #189  
**SOP Version:** v22  

This directory contains documentation and workflows for post-merge cost optimization monitoring and early-exit pattern implementation.

---

## 1. Early-Exit Pattern Implementation

### Problem
Previous implementation used `exit 0` within workflow steps, which only exits the current step—not the entire job. This caused expensive operations (linting, testing, analysis) to run even when no relevant files changed.

### Solution: Two-Step Pattern

#### Step 1: Lightweight Check (computes has_changes)
```yaml
- name: Check for relevant file changes
  id: check_changes
  run: |
    # Robust detection for single-commit and merge-commit contexts
    CHANGED_FILES=$(git fetch --depth=1 origin ${{ github.ref }} >/dev/null 2>&1 || true; \
                    git diff --name-only HEAD~5..HEAD || \
                    git diff --name-only HEAD^..HEAD || \
                    true)
    
    # Check if any relevant files changed (adjust pattern as needed)
    if echo "$CHANGED_FILES" | grep -E '\.(py|sh|yml)|^DevAge/|^docs/SOP_V22_' >/dev/null; then
      echo "has_changes=true" >> $GITHUB_OUTPUT
      echo "✅ Relevant files changed - proceeding with workflow"
    else
      echo "has_changes=false" >> $GITHUB_OUTPUT
      echo "⏭️  No relevant files changed - skipping expensive steps"
    fi
```

#### Step 2: Conditional Execution
```yaml
- name: Run expensive operation (linting, tests, etc.)
  if: steps.check_changes.outputs.has_changes == 'true'
  run: |
    # Expensive operations here
    npm run test
    npm run lint
```

### Applied To
- ✅ `publish-bus.yml` - Pages deployment and build steps
- ✅ `sop-v22-conformance.yml` - SOP conformance checks (where applicable)
- ✅ Other v22 workflows (as identified)

### File Pattern Customization
Adjust the `grep -E` pattern based on workflow purpose:
- **Python workflows:** `'\.(py|txt)$|^tests/|^src/'`
- **Documentation:** `'\.(md|rst)$|^docs/'`
- **Infrastructure:** `'\.(yml|yaml|sh)$|^\.github/'`
- **Bus/Coordination:** `'^DevAge/(bus|coordination)/'`

---

## 2. publish-bus.yml Hardening

### Status: Legacy but Active

`publish-bus.yml` remains in active use for publishing bus artifacts and coordination files to GitHub Pages. While considered legacy, it's critical for transparency and agent coordination.

### Applied Fixes (P1 Priority)
1. **Timeout Control:** `timeout-minutes: 10` added to all jobs
2. **Concurrency Management:** Cancel-in-progress for Pages deployment
3. **Early-Exit Check:** Skip build when no relevant files changed
4. **Documentation:** Marked as `allowed_legacy: true` with clear purpose

### Concurrency Configuration
```yaml
concurrency:
  group: "pages-${{ github.ref }}"
  cancel-in-progress: true
```

This prevents parallel runs from clobbering each other during Pages deployment.

---

## 3. Measurement Plan (Baseline Collection)

### Objective
Capture baseline metrics **before** and **after** early-exit fixes to validate cost savings using H0M (Hypothesis-Outcome-Measurement).

### Hypothesis (H0M)
- **H0:** Early-exit logic reduces workflow minutes by ≥20% for PRs with no relevant file changes
- **Measurement Window:** 14 days (7 days baseline, 7 days post-implementation)
- **Success Criteria:** p < 0.05, effect size ≥ 20%, n ≥ 30 workflow runs

### Baseline Collection Steps

#### Phase 1: Pre-Implementation Baseline (Already Captured)
```bash
# Collect workflow run data for last 7 days BEFORE fixes
gh api /repos/teano-uTTu-9788/AiCan_2.0/actions/runs \
  --jq '.workflow_runs[] | select(.created_at > "2025-10-20T00:00:00Z") | {id, name, status, conclusion, created_at, updated_at, run_started_at}' \
  > /tmp/baseline_pre_v22_fixes.jsonl
```

#### Phase 2: Post-Implementation Monitoring (In Progress)
The `post-merge-monitor.yml` workflow automatically collects:
- Workflow run durations
- Early-exit skip counts
- Cost per minute (using `COST_PER_MIN_USD`)
- File change patterns

**Default Mode:** `DRY_RUN=true` (no commits to protected branches during baseline collection)

#### Phase 3: Manual Verification
Run monitor manually to produce sample output:
```bash
# Trigger manual workflow run
gh workflow run post-merge-monitor.yml \
  --ref main \
  -f dry_run=true \
  -f correlation_id=cg-guardrails-20251027T110921Z

# Download artifacts after run completes
gh run download $(gh run list --workflow=post-merge-monitor.yml --limit 1 --json databaseId --jq '.[0].databaseId')
```

Expected output: `cost_metrics_YYYYMMDD.jsonl`

#### Phase 4: Analysis Commands
```bash
# Count total workflow runs in baseline
jq -s 'length' baseline_pre_v22_fixes.jsonl

# Calculate average duration (minutes)
jq -s '[.[] | (.updated_at | fromdateiso8601) - (.run_started_at | fromdateiso8601)] | add / length / 60' baseline_pre_v22_fixes.jsonl

# Compare pre/post metrics
python3 << 'EOF'
import json
import statistics

# Load pre-baseline
with open('baseline_pre_v22_fixes.jsonl') as f:
    pre = [json.loads(line) for line in f]

# Load post-baseline (from monitor artifact)
with open('cost_metrics_YYYYMMDD.jsonl') as f:
    post = [json.loads(line) for line in f]

# Calculate stats (example: duration)
pre_durations = [r['duration_minutes'] for r in pre if 'duration_minutes' in r]
post_durations = [r['duration_minutes'] for r in post if 'duration_minutes' in r]

print(f"Pre-fix:  mean={statistics.mean(pre_durations):.2f}m, n={len(pre_durations)}")
print(f"Post-fix: mean={statistics.mean(post_durations):.2f}m, n={len(post_durations)}")
print(f"Reduction: {(1 - statistics.mean(post_durations)/statistics.mean(pre_durations)) * 100:.1f}%")
EOF
```

---

## 4. Post-Merge Monitor Configuration

### Environment Variables
- `COST_PER_MIN_USD`: Cost per workflow minute (default: `$0.008` for ubuntu-latest)
- `DRY_RUN`: Safety flag to prevent commits during baseline collection

### Modes
| Trigger | DRY_RUN | Behavior |
|---------|---------|----------|
| `schedule` | `true` (default) | Collect metrics, no commits |
| `push` (main) | `false` | Collect + commit metrics to `DevAge/telemetry/` |
| `workflow_dispatch` | User-defined | Manual control for testing |

### Integration Test
Each PR run produces a sample JSONL artifact (`dry_run_sample.jsonl`) attached to the workflow run for validation.

---

## 5. Verification Commands

### Verify Early-Exit Logic Works
```bash
# Create a PR with no relevant file changes (e.g., README-only change)
git checkout -b test/early-exit-verify
echo "Test early exit" >> README.md
git add README.md
git commit -m "test: verify early exit skips expensive steps"
git push origin test/early-exit-verify

# Create PR and check workflow logs
gh pr create --title "Test: Early Exit Verification" --body "Testing early-exit logic"
gh pr checks --watch

# Expected: Steps after check_changes should show "Skipped" status
```

### Verify publish-bus.yml Timeout
```bash
# Check workflow file has timeout
grep -A3 "^jobs:" .github/workflows/publish-bus.yml | grep "timeout-minutes: 10"

# Verify concurrency group
grep -A2 "^concurrency:" .github/workflows/publish-bus.yml
```

### Verify Monitor Produces Valid JSONL
```bash
# Download artifact from latest monitor run
gh run download $(gh run list --workflow=post-merge-monitor.yml --limit 1 --json databaseId --jq '.[0].databaseId')

# Validate JSONL format
jq empty cost_metrics_*.jsonl && echo "✅ Valid JSONL" || echo "❌ Invalid JSONL"
```

---

## 6. Rollback Procedure

If early-exit logic causes unintended skips:

1. **Immediate:** Add `sop-v22-exempt` label to bypass conformance
2. **Temporary Fix:** Set `if: always()` on affected steps
3. **Root Cause:** Review `check_changes` file pattern (too restrictive?)
4. **Permanent Fix:** Adjust grep pattern or revert to `paths:` filter

---

## 7. Success Metrics (KIO Evaluation)

Rate fixes on NNP score (0.0-1.0):

| Metric | Target | Actual | Status |
|--------|--------|--------|--------|
| Workflow minutes saved | ≥20% | TBD (measuring) | 🟡 In Progress |
| False skip rate | <2% | TBD | 🟡 In Progress |
| Cost per workflow run | -15% | TBD | 🟡 In Progress |
| Developer friction | 0 new issues | TBD | 🟡 In Progress |

**KIO Decision:**
- **≥0.70:** KEEP (deploy, strengthen, scale)
- **0.40-0.69:** INTEGRATE (adapt, test, merge)
- **<0.40:** OMIT (prune, document)

---

## 8. Related Documentation

- **SOP v22:** `docs/SOP_V22_UNIFIED_AGENTOPS_PROTOCOL.md`
- **Workflow Guide:** `.github/workflows/README.md` (if exists)
- **H0M Framework:** `DevAge/SOP_v13.md` (section on hypothesis testing)
- **Cost Telemetry:** `DevAge/telemetry/cost_metrics_*.jsonl` (generated by monitor)

---

**Last Updated:** 2025-10-27  
**Maintained By:** GitHub Copilot (GH agent), supervised by CU (code review)  
**Review Cycle:** Every v22 rollout (≈monthly)
