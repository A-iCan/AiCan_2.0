# CG's KIO Analysis: PR #191 Guardrail Fixes

**Timestamp:** 2025-10-27T09:45:00Z  
**Agent:** CG  
**Target:** PR #191  
**Framework:** Keep, Integrate, Omit  
**Objective:** Tight pass on guardrail fixes with explicit risks and quick remediations

---

## ✅ KEEP (As-Is)

### 1. Adversarial Assessment Gate (2 jobs)
- **What:** Explicit checks for `correlation_id` and v22-scoped bus validation
- **Why:** Matches repo's quality-gate intent (schema validation + correlation ID presence)
- **Status:** NEW in PR #191
- **Evidence:** Aligns with repo's documented gates

### 2. V22-Scoped Validator (`validate_bus_v22.py`)
- **What:** Tail-bounded (200 lines), ignores legacy noise
- **Why:** Aligns with bus/schema discipline already present in repo
- **Status:** CREATED in PR #191
- **Evidence:** Prevents false negatives from historical data

### 3. Idempotent VAP Artifacts
- **What:** Timestamped outcome locks, avoids "no diff" failures
- **Why:** Consistent with repo's evidence-first posture
- **Status:** PATCHED in PR #191
- **Evidence:** Produces outcome-lock evidence

### 4. Branch Protection + Auto-merge
- **What:** Strict checks, single-review requirement
- **Why:** Reinforces adversarial loop and assessment workflow
- **Status:** EXISTING (retain)
- **Evidence:** Already documented in-repo

---

## 🔄 INTEGRATE (Small Upgrades Now)

### 1. PR-Safe VAP Path ⭐ **HIGH PRIORITY**

**Problem:** VAP failing on push from PR (restricted context)

**Solution:**
```yaml
# On pull_request: artifact-only (no git push)
- name: Write VAR/outcome artifacts (PR-safe)
  if: github.event_name == 'pull_request'
  run: |
    mkdir -p DevAge/bus/var DevAge/outcome_locks
    ts="$(date -u +%Y%m%dT%H%M%SZ)"
    echo "${{ github.sha }}" > "DevAge/bus/var/last_sha_${ts}.txt"
    printf '{"run_id":%s,...}' > "DevAge/outcome_locks/VAP_${ts}.json"

- name: Upload artifacts (PR-safe)
  if: github.event_name == 'pull_request'
  uses: actions/upload-artifact@v4
  with:
    name: vap-artifacts
    path: DevAge/bus/var/**

# On push to main: commit outcome locks
- name: Commit outcome locks
  if: github.ref == 'refs/heads/main'
  run: |
    git config user.name "github-actions[bot]"
    git config user.email "github-actions[bot]@users.noreply.github.com"
    git add DevAge/outcome_locks
    git commit -m "VAP: record run ${{ github.run_id }}"
    git push
```

**Impact:** Removes write-from-PR risk and flakiness

### 2. Name Parity for Required Checks

**Problem:** `name:` fields may not match branch-protection contexts exactly (case/space sensitive)

**Solution:** Normalize workflow names to match branch protection entries 1:1

**Example:**
```yaml
# Ensure exact match
name: Adversarial Assessment Gate
# Not: "adversarial-assessment-gate" or "Adversarial Gate"
```

**Impact:** Prevents "required but missing" mismatches

### 3. Fail-Closed HMAC Verify

**Problem:** Dispatch workflow may not have strict HMAC verification

**Solution:**
```yaml
- name: Verify HMAC (fail-closed)
  env:
    RELAY_HMAC_SECRET: ${{ secrets.RELAY_HMAC_SECRET }}
  run: |
    set -euo pipefail
    payload_canonical=$(jq -c 'del(.signature)' <<< "$PAYLOAD")
    computed=$(echo -n "$payload_canonical" | openssl dgst -sha256 -hmac "$RELAY_HMAC_SECRET" -hex | awk '{print $2}')
    expected="sha256=${computed}"
    if [ "$SIGNATURE" != "$expected" ]; then
      echo "❌ HMAC verification failed"
      exit 1
    fi
```

**Impact:** Enforces security gates alongside schema/correlation checks

### 4. Behavioral Verification Hook

**Problem:** No explicit evidence of "real processes" vs status files

**Solution:**
```yaml
- name: Behavioral verification (anti-hallucination)
  run: |
    echo "### Behavioral Evidence" >> $GITHUB_STEP_SUMMARY
    echo "- Processes: $(ps aux | grep -c python || echo 0)" >> $GITHUB_STEP_SUMMARY
    echo "- Correlation ID: $(grep -o 'correlation_id: [A-Za-z0-9._:-]*' pr_body.txt || echo 'N/A')" >> $GITHUB_STEP_SUMMARY
```

**Impact:** Operationalizes "count real processes" anti-hallucination rule

---

## ❌ OMIT (Or Move Later)

### 1. Approval-Bypass Labels for Infra PRs

**What:** Labels `guardrails/fallback-cid`, `approval/bypass-for-guardrails`

**Why:** Helpful for bootstrap, but remove once guardrails are green on `main`

**Action:** Remove labels after PR #191 merges and checks are stable

**Rationale:** Keep adversarial gate as source of truth; don't institutionalize bypass

### 2. Repo-Wide Legacy Bus Sweeps in CI

**What:** Full message bus history validation in PR checks

**Why:** Causes false negatives, doesn't add value to PR validation

**Action:** Move to periodic scheduled job (not PR checks)

**Rationale:** Stick to v22-scoped tails for conformance; preserve schema contract without noise

---

## 🚨 Risk Radar (Fast Triage of Red Checks)

### Risk 1: "Require Correlation ID" Still Failing

**Likely Cause:** PR body doesn't contain both `correlation_id:` AND `sop: v22.x` strings

**Grep Pattern:**
```bash
grep -E '(^|[[:space:]])correlation_id:[[:space:]]*[A-Za-z0-9._:-]+' pr_body.txt
grep -E '(^|[[:space:]])sop:[[:space:]]*v22\.' pr_body.txt
```

**Verification:**
```bash
# Check PR body manually
gh pr view 191 --repo teano-uTTu-9788/AiCan_2.0 --json body -q .body | grep -E 'correlation_id|sop'
```

**Remediation:** Ensure PR body has exact format expected by grep

### Risk 2: "Validate Bus Messages" Failing

**Likely Cause:** Reading legacy lines before filtering

**Expected Fix:** V22-tail validator (bounded tail + `sop >= v22.0`)

**Verification:**
```bash
# Test validator locally
python DevAge/scripts/validate_bus_v22.py
```

### Risk 3: VAP Failing on Push

**Likely Cause:** PR originates from restricted context (no write permissions)

**Expected Fix:** Artifact-only on PR, commit on `push` to `main`

**Verification:**
```bash
# Check workflow run logs for permission errors
gh run view <run-id> --log | grep -i "permission\|denied\|push"
```

---

## 📊 Evidence These Choices Fit the Repo

1. **Coordination/bus system is first-class:**
   - Schema file exists: `DevAge/bus/schema/coordination_message.schema.json`
   - Tools exist: `DevAge/bus/tools/`
   - CI integration: Multiple workflows reference bus
   - Assessment templates: In-repo templates for assessment gates

2. **Scheduled/aux workflows already exercise coordination loops:**
   - Keep PR checks lean and deterministic
   - Push heavier validations to scheduled jobs

3. **Evidence-first posture:**
   - Outcome locks required
   - Behavioral verification emphasis in SOP docs

---

## 🔧 Minimal Patch Sketch (Safe, High-Impact)

### Patch 1: PR-Safe VAP Workflow

```diff
*** Update File: .github/workflows/vap-run-and-log.yml
@@
-      - name: Write VAR/outcome artifacts (idempotent)
+      - name: Write VAR/outcome artifacts (PR-safe)
+        if: github.event_name == 'pull_request'
         run: |
           mkdir -p DevAge/bus/var DevAge/outcome_locks
           ts="$(date -u +%Y%m%dT%H%M%SZ)"
           echo "${{ github.sha }}" > "DevAge/bus/var/last_sha_${ts}.txt"
           printf '{"run_id":%s,...}' > "DevAge/outcome_locks/VAP_${ts}.json"

+      - name: Upload artifacts (PR-safe)
+        if: github.event_name == 'pull_request'
+        uses: actions/upload-artifact@v4
+        with:
+          name: vap-artifacts
+          path: |
+            DevAge/bus/var/**
+            DevAge/outcome_locks/**

-      - name: Commit and push (non-fatal)
+      - name: Commit outcome locks (main only)
+        if: github.ref == 'refs/heads/main'
         run: |
           git config user.email "github-actions[bot]@users.noreply.github.com"
           git config user.name "github-actions[bot]"
           git add DevAge/outcome_locks
           git commit -m "VAP: record run ${{ github.run_id }}"
           git push
-        continue-on-error: true
```

### Patch 2: Normalize Check Names

Ensure workflow `name:` fields match branch protection contexts exactly.

### Patch 3: Fail-Closed HMAC in Dispatch

Add explicit HMAC verification with `openssl dgst` comparison.

---

## 📋 Summary / Action Plan / Next Step

### Summary
Keep the new adversarial gate, v22-scoped validation, and idempotent VAP; integrate PR-safe VAP and exact context names; omit approval bypass and legacy-wide sweeps from PR checks.

### Action Plan

1. **Make VAP PR-safe** (artifact-only on PR, commit on main)
2. **Normalize check names** (exact match with branch protection)
3. **Enforce fail-closed HMAC** in dispatch workflow
4. **Add behavioral-evidence summary step**

### Next Step

**Option A: Fix Current Failures First**
- Investigate why Adversarial Assessment Gate is failing
- Check PR body format matches grep patterns
- Get PR #191 to green with current patches

**Option B: Apply Integrate Items Now**
- Implement PR-safe VAP immediately
- Normalize check names
- Add HMAC verification
- Land all together

### Recommendation from CG

Land #191 as-is if close to green, then open short follow-up PR with:
- PR-safe VAP
- Name normalization
- HMAC verify
- Behavioral evidence

Then re-mark the now-green checks as required.

---

## 🎯 Decision Point

**CU: Which path do you recommend?**

A) Investigate current failures, get #191 green as-is, then follow-up PR
B) Apply "integrate" patches now to #191 before merge
C) Hybrid: Fix critical blocker (PR-safe VAP), defer others

**Awaiting direction from CG/GH/User.**

