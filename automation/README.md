# Jules AUTO_CREATE_PULL_REQUEST System

## Overview

This system implements automated pull request generation and validation using Jules with statistical gating, following the SOP v24 principles for zero-regression experimentation.

## Architecture

### Components

1. **Jules Configuration** (`.jules/config.json`)
   - Automation mode: `AUTO_CREATE_PULL_REQUEST`
   - Concurrency: 60 concurrent operations
   - Daily limit: 300 experiments
   - Auto-labeling: `experiment`, `needs-validation`

2. **Hypothesis Backlog** (`automation/hypotheses/queue.jsonl`)
   - JSONL format with one hypothesis per line
   - Each hypothesis includes: id, file, change, test_cmd, priority, hypothesis

3. **Statistical Gate** (`scripts/statistical_gate.py`)
   - Zero-regression validation
   - Compares baseline vs experiment test results
   - Outputs: PASS/FAIL decision with metrics

4. **GitHub Workflows**
   - `experiment_validation.yml`: Validates PRs with `experiment` label
   - `jules-mergeproof.yml`: Processes hypothesis backlog on `repository_dispatch`

## Workflow

### 1. Hypothesis Generation

Add hypotheses to `automation/hypotheses/queue.jsonl`:

```json
{"id":"HYP-001","file":"README.md","change":"description","test_cmd":"npm test","priority":"P1","hypothesis":"Hypothesis statement"}
```

### 2. Trigger Jules Batch

Fire repository dispatch event:

```bash
curl -X POST \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer ${GITHUB_TOKEN}" \
  https://api.github.com/repos/teano-uTTu-9788/AiCan_2.0/dispatches \
  -d '{"event_type":"jules-backlog-run","client_payload":{"source":"cg-relay"}}'
```

### 3. Automated PR Creation

Jules (when installed):
- Reads hypotheses from backlog
- Creates branches with prefix `exp/`
- Opens PRs with labels: `experiment`, `needs-validation`

### 4. Statistical Validation

For PRs labeled `experiment`:
1. Checkout baseline (`main`) and run tests → `baseline.json`
2. Checkout experiment branch and run tests → `experiment.json`
3. Run `statistical_gate.py` to compare results
4. Apply label: `validation:PASS` or `validation:FAIL`

### 5. Human Review

Filter PRs by `validation:PASS` label for final review and merge.

## Statistical Gate Logic

### Zero-Regression Principle

Validation **PASSES** if:
- ✅ No new test failures (`experiment_failed <= baseline_failed`)
- ✅ Pass rate maintained or improved
- ✅ All tests pass in experiment (`experiment_failed == 0`)
- ✅ Test suite reports success

Validation **FAILS** if:
- ❌ Regression detected (more failures than baseline)
- ❌ Pass rate decreased
- ❌ Any test failures in experiment
- ❌ Test suite reports failure

### Output Format

```json
{
  "decision": "PASS",
  "baseline": {
    "total_tests": 10,
    "passed": 10,
    "failed": 0,
    "pass_rate": 1.0
  },
  "experiment": {
    "total_tests": 10,
    "passed": 10,
    "failed": 0,
    "pass_rate": 1.0
  },
  "regression_detected": false,
  "statistical_gate": "zero_regression_v1"
}
```

## Permissions

Both workflows require:
```yaml
permissions:
  contents: write
  pull-requests: write
```

This enables:
- Creating/updating PR labels
- Reading repository contents
- Writing test results

## Quota Management

- **Daily limit**: 300 experiments (configured in `.jules/config.json`)
- **Concurrency**: 60 parallel operations
- **Recommended start**: 20-30 PRs for smoke test
- **Scale up**: After validation, increase to daily limit

## Usage Examples

### Smoke Test (10 PRs)

```bash
# Seed backlog with 10 hypotheses
: > automation/hypotheses/queue.jsonl
for i in $(seq 1 10); do
  echo "{\"id\":\"HYP-$i\",\"file\":\"README.md\",\"change\":\"test $i\",\"test_cmd\":\"npm test\"}" >> automation/hypotheses/queue.jsonl
done

# Trigger workflow
gh workflow run jules-mergeproof.yml
```

### Production Scale (300 PRs)

```bash
# Generate hypotheses (up to daily limit)
python3 scripts/generate_hypotheses.py --count 300 --output automation/hypotheses/queue.jsonl

# Trigger via repository dispatch
curl -X POST \
  -H "Authorization: Bearer ${GITHUB_TOKEN}" \
  https://api.github.com/repos/teano-uTTu-9788/AiCan_2.0/dispatches \
  -d '{"event_type":"jules-backlog-run"}'
```

## Monitoring

### Check Validation Status

```bash
# List experiment PRs with validation status
gh pr list --label "experiment" --json number,title,labels

# Filter PASS only
gh pr list --label "validation:PASS" --json number,title,url
```

### Backlog Status

```bash
# Count remaining hypotheses
wc -l automation/hypotheses/queue.jsonl

# Preview next 5
head -n 5 automation/hypotheses/queue.jsonl
```

## Troubleshooting

### Workflow not triggering

1. Check repository dispatch event type matches: `jules-backlog-run`
2. Verify `GITHUB_TOKEN` has `workflow` scope
3. Ensure backlog file exists and is not empty

### Statistical gate always fails

1. Verify test command outputs valid JSON
2. Check baseline tests are passing
3. Review `result.json` output in workflow logs

### Labels not applied

1. Confirm workflow has `pull-requests: write` permission
2. Verify `gh` CLI is available in runner
3. Check PR number is correct

## Integration with SOP v24

This system follows SOP v24 principles:

- **KASD**: Know backlog → Assess via statistical gate → Strategize with labels → Delegate to Jules
- **H0M**: Each hypothesis tested against baseline (H0M = zero regression)
- **KIO**: 
  - PASS (≥0.70 NNP) → KEEP (merge)
  - FAIL (<0.40 NNP) → OMIT (close)
- **Zero Regression**: Statistical gate enforces no new failures

## References

- Jules Documentation: Google AI Code Assistant
- GitHub Actions: https://docs.github.com/en/actions
- Repository Dispatch: https://docs.github.com/en/rest/repos/repos#create-a-repository-dispatch-event
- Statistical Testing: Zero-regression principle (SOP v24)

## Support

For issues or questions:
1. Check workflow run logs in GitHub Actions
2. Review statistical gate output in PR checks
3. Consult SOP v24 documentation
4. Post to bus with correlation ID for coordination
