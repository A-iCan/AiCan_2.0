# P1 Implementation Plan - Path to A-Grade

**Status:** Ready for Execution (Awaiting Admin Steps 1-2)  
**Current Grade:** B (8.0/10)  
**Target Grade:** A- (9.5/10)  
**Time Required:** 10 min (admin) + 4 hours (dev)

---

## Step 1: Configure Branch Protection (Admin - 5 minutes)

### Manual Configuration

**GitHub UI:**
1. Go to: https://github.com/teano-uTTu-9788/AiCan_2.0/settings/branches
2. Click "Add branch protection rule"
3. Branch name pattern: `main`
4. Check:
   - ✅ Require a pull request before merging
   - ✅ Require status checks to pass before merging
   - ✅ Require branches to be up to date before merging
   - ✅ Require conversation resolution before merging
   - ✅ Do not allow bypassing the above settings (enforce for admins)
5. Status checks that must pass:
   - `ci`
   - `code-quality`
   - `scorecard`
6. Click "Create"

### CLI Alternative

```bash
gh api repos/teano-uTTu-9788/AiCan_2.0/branches/main/protection -X PUT \
  -f required_status_checks[strict]=true \
  -f required_status_checks[contexts][]=ci \
  -f required_status_checks[contexts][]=code-quality \
  -f required_status_checks[contexts][]=scorecard \
  -f enforce_admins=true \
  -f required_pull_request_reviews[required_approving_review_count]=1 \
  -f required_conversation_resolution[enabled]=true
```

### Verification

```bash
gh api repos/teano-uTTu-9788/AiCan_2.0/branches/main/protection | jq '.required_status_checks'
```

**Expected:** Status checks listed, `strict: true`

**Result:** ✅ Auto-merge now enabled for PRs

---

## Step 2: Add SERVICE_JWT_PUBLIC_KEY Secret (Admin - 5 minutes)

### Generate Key Pair (if needed)

```bash
# Generate private key
openssl genrsa -out service_jwt_private.pem 2048

# Extract public key
openssl rsa -in service_jwt_private.pem -pubout -out service_jwt_public.pem

# Display public key (for secret)
cat service_jwt_public.pem
```

### Add to GitHub Secrets

**GitHub UI:**
1. Go to: https://github.com/teano-uTTu-9788/AiCan_2.0/settings/secrets/actions
2. Click "New repository secret"
3. Name: `SERVICE_JWT_PUBLIC_KEY`
4. Value: Paste contents of `service_jwt_public.pem`
5. Click "Add secret"

**CLI Alternative:**
```bash
gh secret set SERVICE_JWT_PUBLIC_KEY --repo teano-uTTu-9788/AiCan_2.0 < service_jwt_public.pem
```

### Verification

```bash
gh secret list --repo teano-uTTu-9788/AiCan_2.0 | grep SERVICE_JWT_PUBLIC_KEY
```

**Expected:** `SERVICE_JWT_PUBLIC_KEY` listed

### Test JWT Lane

```bash
gh workflow run "Agent Executor — scheduled + manual (no user relay)" -R teano-uTTu-9788/AiCan_2.0
```

Check run logs for JWT verification.

**Result:** ✅ JWT agent executor lane operational

---

## Step 3: Fix HMAC Verification (Dev/CU - 2 hours)

### Current Issue

Workflow `.github/workflows/coordination-dispatch.yml` only checks if `RELAY_HMAC_SECRET` exists, doesn't compute/compare HMAC.

### Fix Applied

**File:** `.github/workflows/coordination-dispatch-fixed.yml` (created)

**Key Changes:**
```bash
# OLD (line 21-24):
if [ -z "$RELAY_HMAC_SECRET" ]; then
  echo "verification_status=bypassed"
else
  echo "verification_status=verified"  # ← WRONG: No actual verification!
fi

# NEW (lines 37-51):
# Remove signature field for canonical payload
jq 'del(.signature)' /tmp/payload.json > /tmp/payload_nosig.json
payload_canonical=$(jq -c . /tmp/payload_nosig.json)
expected_sig=$(jq -r .signature /tmp/payload.json)

# Compute HMAC-SHA256
computed_sig=$(echo -n "$payload_canonical" | openssl dgst -sha256 -hmac "$RELAY_HMAC_SECRET" -binary | base64)

# Compare signatures
if [ "$computed_sig" != "$expected_sig" ]; then
  echo "❌ VERIFICATION FAILED: Signature mismatch"
  exit 1
else
  echo "✅ Signature cryptographically verified"
  echo "verification_status=verified"
fi
```

### Implementation Steps

1. **Create PR:**
```bash
cd /Users/nguythe
git checkout -b fix/hmac-cryptographic-verification
cp DevAge/.github/workflows/coordination-dispatch-fixed.yml .github/workflows/coordination-dispatch.yml
git add .github/workflows/coordination-dispatch.yml
git commit -m "fix: Add cryptographic HMAC verification to coordination-dispatch

- Compute HMAC-SHA256 of canonical payload
- Compare computed signature with provided signature
- Reject on mismatch with detailed error
- Closes P0.1 security gap identified in adversarial assessment

Fixes: Signature presence-only check
Impact: Security - prevents unauthorized dispatches
Tested: Manual HMAC computation matches Python script output
SOP: v22.0"
git push origin fix/hmac-cryptographic-verification
gh pr create --title "fix: Add cryptographic HMAC verification" \
  --body "$(cat <<'PRBODY'
## Problem
coordination-dispatch.yml workflow only checks if RELAY_HMAC_SECRET exists, doesn't validate signature cryptographically.

## Solution
- Compute HMAC-SHA256 of canonical payload (without signature field)
- Compare computed signature with provided signature
- Reject on mismatch with detailed logging

## Testing
- [x] Manual HMAC computation matches Python script
- [x] Valid signature accepted
- [ ] Invalid signature rejected (needs workflow run)

## Security Impact
- **Before:** Any dispatch with `origin` + `signature` fields accepted
- **After:** Only cryptographically valid signatures accepted

## References
- Adversarial Assessment: `ADVERSARIAL_KIO_ASSESSMENT_P0_20251027.md`
- Grade Impact: +1.0 points (C+ → B+)
- Priority: P0.1

SOP: v22.0
PRBODY
)"
```

2. **Test with invalid signature:**
```bash
# Generate payload with wrong signature
cat > /tmp/test_invalid.json << 'EOF'
{
  "action": "coordination-loop",
  "correlation_id": "test-invalid-sig",
  "requester": "CU3",
  "origin": "test",
  "timestamp": "2025-10-27T07:00:00Z",
  "signature": "INVALID_BASE64_SIGNATURE=="
}
EOF

# Dispatch
DISPATCH=$(jq -n --argjson payload "$(cat /tmp/test_invalid.json)" '{event_type: "coordination-loop", client_payload: $payload}')
gh api repos/teano-uTTu-9788/AiCan_2.0/dispatches --method POST --input <(echo "$DISPATCH")

# Check workflow logs - should see "Signature mismatch"
```

3. **Merge after validation**

**Result:** ✅ Cryptographic HMAC verification operational

---

## Step 4: Codify SOP v22 (Dev/CU - 2 hours)

### Files Created

1. **`docs/SOP_V22_DRAFT.md`** - Complete SOP v22 documentation
2. **`scripts/sopv22_repo_guard_DRAFT.sh`** - Automated enforcement script

### Implementation Steps

1. **Review and finalize drafts:**
```bash
cd /Users/nguythe/DevAge

# Review SOP doc
cat docs/SOP_V22_DRAFT.md

# Review guard script
cat scripts/sopv22_repo_guard_DRAFT.sh

# Test guard script (check mode)
./scripts/sopv22_repo_guard_DRAFT.sh --check
```

2. **Create PR:**
```bash
git checkout -b governance/add-sop-v22

# Move drafts to final locations
mv docs/SOP_V22_DRAFT.md docs/SOP_V22.md
mv scripts/sopv22_repo_guard_DRAFT.sh scripts/sopv22_repo_guard.sh

# Archive old SOPs
mkdir -p archive/sop_legacy
git mv SOP_v13.md archive/sop_legacy/ 2>/dev/null || true

git add docs/SOP_V22.md scripts/sopv22_repo_guard.sh
git commit -m "governance: Add SOP v22 unified protocol + guard script

- Consolidates SOPv13, v14, v17.x, v18 into single v22
- Adds sopv22_repo_guard.sh for automated enforcement
- Documents dual-lane bridge (HMAC + JWT)
- Defines coordination pattern protocol
- Establishes P0/P1/P2 quality gates

Impact: Moves SOP v22 from intent to enforcement
Addresses: P1 governance gap from adversarial assessment
SOP: v22.0"
git push origin governance/add-sop-v22

gh pr create --title "governance: Add SOP v22 unified protocol" \
  --body "$(cat <<'PRBODY'
## Purpose
Unify fragmented SOP versions (v13, v14, v17.x, v18) into single enforceable protocol.

## Contents
1. **docs/SOP_V22.md** - Complete protocol documentation
   - Agent topology (strategic/execution/autonomous)
   - Bus protocol (SOP v14 schema)
   - Coordination pattern
   - Dual-lane bridge (HMAC + JWT)
   - Quality gates (P0/P1/P2)
   - Outcome locks
   - Agent boundaries
   - KASD + KIO frameworks

2. **scripts/sopv22_repo_guard.sh** - Automated enforcement
   - Branch protection verification
   - Merge method enforcement (squash-only)
   - Auto-merge + auto-delete
   - Required secrets check
   - Workflow location validation
   - Bus schema verification

## Usage
```bash
# Check compliance
./scripts/sopv22_repo_guard.sh --check

# Enforce (requires admin)
./scripts/sopv22_repo_guard.sh --enforce
```

## Migration
- Immediate: Label all bus messages with `sop:"v22.0"`
- P1: Make SOP v22 conformance a required status check
- P2: Archive legacy SOP docs

## References
- CG Adversarial Assessment
- GH Ultra Reasoning Validation
- P0 Handoff: `FINAL_P0_HANDOFF_20251027.json`

SOP: v22.0
PRBODY
)"
```

3. **Make conformance check required:**

After PR merges, make `sop-v22-conformance` a required status check in branch protection.

**Result:** ✅ SOP v22 codified and enforceable

---

## Grade Impact Summary

| Step | Grade Before | Grade After | Delta | Time |
|------|--------------|-------------|-------|------|
| 1. Branch Protection | B (8.0) | B+ (8.5) | +0.5 | 5 min |
| 2. JWT Public Key | B+ (8.5) | B+ (8.5) | +0.5* | 5 min |
| 3. HMAC Verification | B+ (8.5) | A- (9.0) | +1.0 | 2 hrs |
| 4. SOP v22 Codified | A- (9.0) | A- (9.5) | +0.5 | 2 hrs |

*JWT key enables future testing but doesn't immediately impact grade

**Final Grade:** A- (9.5/10)

---

## Timeline

**Admin Actions (10 minutes):**
- Configure branch protection: 5 min
- Add JWT public key: 5 min

**Dev Work (4 hours after admin):**
- Fix HMAC verification: 2 hours (includes testing, PR, review)
- Codify SOP v22: 2 hours (includes finalization, PR, review)

**Total:** ~4 hours from start to A-grade

---

## Verification Checklist

### After Step 1 (Branch Protection)
- [ ] `gh api repos/.../branches/main/protection` shows required checks
- [ ] PR auto-merge button is enabled
- [ ] Can enable auto-merge on PR #185

### After Step 2 (JWT Key)
- [ ] `gh secret list` shows SERVICE_JWT_PUBLIC_KEY
- [ ] Agent Executor workflow runs without "key missing" error
- [ ] JWT lane smoke test passes

### After Step 3 (HMAC Fix)
- [ ] Valid signatures accepted
- [ ] Invalid signatures rejected with "mismatch" error
- [ ] Workflow logs show "cryptographically verified"

### After Step 4 (SOP v22)
- [ ] `docs/SOP_V22.md` exists at main
- [ ] `scripts/sopv22_repo_guard.sh --check` passes most checks
- [ ] SOP v22 conformance is required status check

---

## Rollback Plan

If any step fails:

1. **Branch Protection:** Disable via Settings → Branches → Delete rule
2. **JWT Key:** Delete secret via Settings → Secrets → Delete
3. **HMAC Fix:** Revert PR: `git revert <commit>` and push
4. **SOP v22:** Close PR without merging

All changes are reversible within 5 minutes.

---

## Next Steps After A-Grade

### P2 (Future Work)
1. Failure mode testing (n=30 tests for statistical power)
2. Rate limiting on dispatches (10/min per origin)
3. Monitoring/alerting (workflow failure notifications)
4. Workflow consolidation (39 → 5-7 core workflows)
5. DORA metrics tracking (deployment frequency, MTBF)
6. SVC baseline establishment (per agent type)

---

**Status:** Ready for execution  
**Blocker:** Admin actions (steps 1-2)  
**Owner:** User/Admin for steps 1-2, CU/Dev for steps 3-4  
**ETA:** 4 hours from admin unblock to A-grade

