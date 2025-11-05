# Jules AUTO_CREATE_PULL_REQUEST - Quick Start Guide

## 🎯 What This System Does

Automates experiment-driven development with:
1. **Hypothesis-driven PRs**: Generate pull requests from a backlog of experiments
2. **Statistical validation**: Automatically validate against zero-regression principle
3. **Label-based routing**: PRs auto-labeled for filtering and review
4. **Subscription-aware**: Respects daily limits (300 experiments/day)

## ✅ Pre-flight Checklist

Run the validation script to ensure everything is set up:

```bash
python3 scripts/validate_jules_setup.py
```

Expected output: "✅ All checks passed (8/8)"

## 🚀 Quick Start (3 Steps)

### Step 1: Verify Setup

```bash
# Check backlog has hypotheses
wc -l automation/hypotheses/queue.jsonl
# Should show: 10 automation/hypotheses/queue.jsonl

# Verify Jules config
cat .jules/config.json | jq .automationMode
# Should show: "AUTO_CREATE_PULL_REQUEST"
```

### Step 2: Trigger Jules Batch (Manual)

**Option A: Using GitHub CLI**

```bash
# Trigger the workflow manually
gh workflow run jules-mergeproof.yml
```

**Option B: Using Repository Dispatch**

```bash
# Set your GitHub token
export GITHUB_TOKEN="your_github_token_here"

# Run the trigger script
./scripts/trigger_jules_batch.sh
```

**Option C: Using curl directly**

```bash
curl -X POST \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer ${GITHUB_TOKEN}" \
  https://api.github.com/repos/teano-uTTu-9788/AiCan_2.0/dispatches \
  -d '{"event_type":"jules-backlog-run","client_payload":{"source":"manual"}}'
```

### Step 3: Monitor Results

```bash
# Watch workflow execution
gh workflow view jules-mergeproof.yml

# List experiment PRs
gh pr list --label experiment

# Check validation results
gh pr list --label "validation:PASS"
gh pr list --label "validation:FAIL"
```

## 📊 Expected Behavior

### When Jules is Installed

1. Workflow reads hypotheses from `automation/hypotheses/queue.jsonl`
2. Creates branches with prefix `exp/HYP-001`, `exp/HYP-002`, etc.
3. Opens PRs with labels: `experiment`, `needs-validation`
4. Statistical validation workflow runs automatically
5. Labels applied: `validation:PASS` or `validation:FAIL`

### In This Environment (Jules Not Installed)

The workflow will:
1. ✅ Verify backlog exists
2. ✅ Display configuration
3. ✅ Show placeholder message
4. ℹ️ Note: Actual PR creation requires Jules CLI

## 🧪 Test Statistical Gate

Test the validation logic without creating PRs:

```bash
# Create test data
cat > /tmp/baseline.json <<EOF
{"numTotalTests":10,"numPassedTests":10,"numFailedTests":0,"success":true}
EOF

cat > /tmp/experiment.json <<EOF
{"numTotalTests":10,"numPassedTests":10,"numFailedTests":0,"success":true}
EOF

# Run statistical gate
python3 scripts/statistical_gate.py /tmp/baseline.json /tmp/experiment.json

# Expected: {"decision": "PASS", ...}
```

## 📝 Adding New Hypotheses

### Format

Each line in `automation/hypotheses/queue.jsonl` is a JSON object:

```json
{
  "id": "HYP-011",
  "file": "path/to/file.js",
  "change": "description of change",
  "test_cmd": "npm test",
  "priority": "P1",
  "hypothesis": "This change will improve performance by 20%"
}
```

### Example: Add 5 New Hypotheses

```bash
cat >> automation/hypotheses/queue.jsonl <<'EOF'
{"id":"HYP-011","file":"README.md","change":"add usage examples","test_cmd":"npm test","priority":"P1","hypothesis":"Better docs improve developer velocity"}
{"id":"HYP-012","file":"package.json","change":"update dependencies","test_cmd":"npm test","priority":"P2","hypothesis":"Latest deps reduce vulnerabilities"}
{"id":"HYP-013","file":"scripts/deploy.sh","change":"add error handling","test_cmd":"npm test","priority":"P1","hypothesis":"Error handling reduces deployment failures"}
{"id":"HYP-014","file":"tests/unit.test.js","change":"add edge cases","test_cmd":"npm test","priority":"P1","hypothesis":"More tests catch regressions earlier"}
{"id":"HYP-015","file":".github/workflows","change":"optimize caching","test_cmd":"npm test","priority":"P2","hypothesis":"Better caching reduces CI time by 30%"}
EOF
```

## 🎨 Workflow Diagram

```
┌─────────────────────────────────────────────────────────────┐
│ 1. ADD HYPOTHESES                                           │
│    automation/hypotheses/queue.jsonl                        │
└───────────────────┬─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. TRIGGER JULES                                            │
│    repository_dispatch → jules-mergeproof.yml               │
└───────────────────┬─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. JULES CREATES PRs                                        │
│    • Branch: exp/HYP-XXX                                    │
│    • Labels: experiment, needs-validation                   │
└───────────────────┬─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. STATISTICAL VALIDATION                                   │
│    experiment_validation.yml triggers on "experiment" label │
│    • Run baseline tests (main branch)                       │
│    • Run experiment tests (PR branch)                       │
│    • Compare via statistical_gate.py                        │
└───────────────────┬─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. AUTO-LABEL                                               │
│    gh pr edit --add-label "validation:PASS|FAIL"            │
└───────────────────┬─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────────┐
│ 6. HUMAN REVIEW                                             │
│    Filter: validation:PASS → Merge                          │
│    Filter: validation:FAIL → Close or Fix                   │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 Customization

### Adjust Daily Limit

Edit `.jules/config.json`:

```json
{
  "dailyLimit": 500,  // Change from 300 to 500
  "concurrency": 100   // Increase parallelism
}
```

### Custom Labels

Edit `.jules/config.json`:

```json
{
  "experiments": {
    "autoLabel": ["experiment", "automated", "ai-generated"]
  }
}
```

### Different Test Command

Update hypotheses with different test commands:

```json
{"id":"HYP-016","file":"src/api.py","change":"add caching","test_cmd":"pytest tests/","priority":"P1"}
```

## 📈 Scaling Up

### Phase 1: Smoke Test (10-30 PRs)

```bash
# Start small to verify the system
# Use existing backlog (10 hypotheses)
./scripts/trigger_jules_batch.sh smoke-test
```

### Phase 2: Production Scale (300 PRs/day)

```bash
# Generate hypotheses for full daily limit
python3 scripts/generate_hypotheses.py --count 300

# Trigger batch
./scripts/trigger_jules_batch.sh production
```

## 🐛 Troubleshooting

### Issue: Workflow not running

**Check:**
```bash
gh workflow list | grep jules-mergeproof
gh workflow view jules-mergeproof.yml
```

**Fix:**
- Ensure workflow file is in `.github/workflows/`
- Verify YAML syntax: `yamllint .github/workflows/jules-mergeproof.yml`

### Issue: Labels not applied

**Check:**
```bash
# View workflow permissions
cat .github/workflows/experiment_validation.yml | grep -A5 permissions
```

**Fix:**
- Ensure `pull-requests: write` permission is set
- Verify `GITHUB_TOKEN` has proper scopes

### Issue: Statistical gate always fails

**Debug:**
```bash
# Check test output format
npm test --json > test.json
cat test.json

# Manually run statistical gate
python3 scripts/statistical_gate.py test.json test.json
```

## 📚 Next Steps

1. ✅ Verify setup with validation script
2. ✅ Test trigger mechanism
3. ✅ Review first batch of PRs
4. ✅ Adjust hypothesis quality based on results
5. ✅ Scale to full daily limit
6. ✅ Post STATUS message to bus with metrics

## 🔗 Related Documentation

- Full documentation: `automation/README.md`
- SOP v24: `SOP_V24.md`
- Statistical gate: `scripts/statistical_gate.py`
- Jules config: `.jules/config.json`

---

**Ready to launch?** Run `python3 scripts/validate_jules_setup.py` then trigger your first batch! 🚀
