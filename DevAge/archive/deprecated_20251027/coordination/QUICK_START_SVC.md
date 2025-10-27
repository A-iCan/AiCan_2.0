# ⚡ QUICK START: SVC Validation (3-4 Hours to GG Approval)

**Goal:** Compute SVC ≥ 0.90 with Wilson 95% CI lower bound ≥ 0.85 for GG governance approval

---

## Step 1: Debug Workflow (30-60 min)

```bash
cd /Users/nguythe/DevAge
bash scripts/debug_auto_merge_workflow.sh
```

**Expected output:**
- ✅ 8 diagnostic checks
- ⚠️ Identification of failure causes
- 💡 Recommended fixes

**Common issues:**
1. Missing dependencies (requests module)
2. Incorrect script path in workflow
3. Missing permissions (pull-requests: read)
4. GitHub API rate limiting

---

## Step 2: Fix Identified Issues

**If dependencies missing:**
```yaml
# Add to workflow before script execution:
- name: Install dependencies
  run: pip install requests PyJWT
```

**If permissions missing:**
```yaml
# Add to workflow:
permissions:
  contents: read
  pull-requests: read
```

**If script path wrong:**
```yaml
# Update in workflow:
- run: python3 scripts/auto_merge_dry_run.py
```

---

## Step 3: Run Automated SVC Test (20-30 min)

```bash
cd /Users/nguythe/DevAge
bash scripts/svc_automated_test.sh 10 60
# Triggers 10 runs with 60-second intervals
# Total runtime: ~15-20 minutes
```

**What it does:**
1. Triggers 10 workflow runs
2. Waits for completion (120s)
3. Downloads all artifacts
4. Computes SVC with confidence intervals
5. Generates pass/fail report

**Results location:**
```bash
ls /tmp/svc_results_*/
# Files:
#   - runs_metadata.json (workflow run details)
#   - [run_id]/auto_merge_results.json (per-run artifacts)
#   - svc_final_result.json (statistical analysis)
#   - svc_summary.txt (human-readable summary)
```

---

## Step 4: Review Results

```bash
cat /tmp/svc_results_*/svc_summary.txt
```

**Expected format:**
```json
{
  "passed": 85,
  "evaluated": 92,
  "svc": 0.9239,
  "wilson_95_lower": 0.8621,
  "wilson_95_upper": 0.9642,
  "acceptance_svc": true,
  "acceptance_wilson": true,
  "overall_pass": true
}
```

**Pass criteria:**
- ✅ `svc >= 0.90`
- ✅ `wilson_95_lower >= 0.85`
- ✅ `overall_pass == true`

---

## Step 5: Present to GG (Post to Bus)

**If PASS:**
```bash
/Users/nguythe/DevAge/bus/cc_bus_append.sh '{
  "from":"CU1",
  "to":"GG,ALL",
  "priority":"P0",
  "sop":"v17.2",
  "type":"COORDINATION",
  "ts":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
  "correlation_id":"cu1-svc-pass-'$(date +%s)'",
  "payload":{
    "summary":"✅ SVC PASSED: 0.92 (Wilson 0.86-0.96). Requesting GG approval for targeted auto-merge.",
    "svc_results":"'$(cat /tmp/svc_results_*/svc_summary.txt)'"
  }
}'
```

**If FAIL:**
```bash
# Analyze failures, iterate on policy, re-run
# Do NOT enable auto-merge until SVC passes
```

---

## Step 6: Wait for GG Approval

**GG will review:**
1. SVC score (≥0.90)
2. Confidence interval (Wilson lower ≥0.85)
3. Sample size (N≥10)
4. Policy logic correctness

**If approved:**
- Enable auto-merge for whitelisted paths only
- Monitor first 10 live merges closely
- Expand scope gradually based on stability

**If rejected:**
- Refine policy rules
- Collect more data (N=50)
- Re-compute SVC
- Re-submit

---

## Troubleshooting

**Workflow still failing after fixes:**
```bash
# Check latest run logs
gh run view $(gh run list --workflow=auto_merge_dry_run.yml --limit 1 --json databaseId -q '.[0].databaseId') --log --repo teano-uTTu-9788/AiCan_2.0
```

**Python dependencies missing:**
```bash
# Add to workflow:
- run: pip install requests scipy
```

**API rate limit:**
```bash
# Increase interval to 120s
bash scripts/svc_automated_test.sh 10 120
```

---

**🔬 READY? Run the debugger first, then the automated test!**

