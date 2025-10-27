# SOP v22 Enforcement - Quick Reference

## ✅ Completed Automatically

All required SOP v22 workflows are now **discoverable** at `.github/workflows/` on the default branch:

1. ✅ `sop-v22-conformance.yml` - SOP v22 compliance
2. ✅ `vap-run-and-log.yml` - VAP/run-and-log check
3. ✅ `urr-gate.yml` - urr-gate check
4. ✅ `rtp-check.yml` - RTP-check
5. ✅ `workflow-lint.yml` - Workflow validation
6. ✅ `code-quality.yml` - Code quality checks
7. ✅ `scorecard.yml` - OpenSSF scorecard
8. ✅ `codeql.yml` - CodeQL security
9. ✅ `red_team_ci.yml` - Red team CI
10. ✅ `ci.yml` - General CI

**N8N Gated**: `config/.env.production` now has `FEATURE_N8N_INTEGRATION=false` until VAP/RTP evidence parity.

**Bus Message Posted**: Correlation ID `gh-sopv22-enforcement-20251027` with COMPLETE status.

**Outcome Lock Created**: `.artifacts/outcome_locks/sopv22_enforcement_20251027.json`

---

## 📋 TODO: Admin Actions Required

### 1. Configure Branch Protection (5 minutes)

**Prerequisites**: Repository admin access

**Command** (copy-paste ready):
```bash
gh api \
  -X PUT \
  -H "Accept: application/vnd.github+json" \
  repos/teano-uTTu-9788/AiCan_2.0/branches/main/protection \
  -f required_status_checks.strict=true \
  -F required_status_checks.contexts[]="sop-v22-conformance" \
  -F required_status_checks.contexts[]="VAP/run-and-log" \
  -F required_status_checks.contexts[]="urr-gate" \
  -F required_status_checks.contexts[]="RTP-check" \
  -F required_status_checks.contexts[]="workflow-lint" \
  -F required_status_checks.contexts[]="code-quality" \
  -F required_status_checks.contexts[]="scorecard" \
  -F required_status_checks.contexts[]="CodeQL" \
  -F required_status_checks.contexts[]="red_team_ci" \
  -F required_status_checks.contexts[]="ci" \
  -f enforce_admins=true \
  -f required_pull_request_reviews.dismiss_stale_reviews=true \
  -f required_pull_request_reviews.require_code_owner_reviews=false \
  -f required_pull_request_reviews.required_approving_review_count=1 \
  -f restrictions=null
```

**Verify**:
```bash
gh api repos/teano-uTTu-9788/AiCan_2.0/branches/main/protection | jq '.required_status_checks'
```

---

### 2. Add JWT Public Key Secret (2 minutes)

**Generate keys** (if you don't have them):
```bash
# Generate private key
openssl genrsa -out jwt_private.pem 2048

# Extract public key
openssl rsa -in jwt_private.pem -pubout -out jwt_public.pem
```

**Add secret**:
```bash
gh secret set SERVICE_JWT_PUBLIC_KEY --repo teano-uTTu-9788/AiCan_2.0 < jwt_public.pem
```

**Verify**:
```bash
gh secret list --repo teano-uTTu-9788/AiCan_2.0 | grep SERVICE_JWT_PUBLIC_KEY
```

---

### 3. Create HMAC Verification Tests (Dev Team)

See `docs/SOP_V22_IMPLEMENTATION_GUIDE.md#step-3-implement-hmac-verification-hardening` for:
- Tamper detection implementation
- Replay prevention (nonce tracking)
- Timestamp drift validation
- Unit tests

---

### 4. N8N Re-enablement Criteria

Before flipping `FEATURE_N8N_INTEGRATION` back to `true`:

1. **VAP Evidence**: N8N workflows must produce verifiable action records (VAR)
2. **RTP Capture**: N8N integrations must capture Routing/Intent/Why metadata
3. **Outcome Locks**: N8N must commit immutable outcome locks on completion
4. **Bus Communication**: N8N must post STATUS messages to coordination bus

**Checklist Template**:
```json
{
  "n8n_vap_rtp_parity": {
    "var_artifacts_produced": false,
    "rtp_metadata_captured": false,
    "outcome_locks_committed": false,
    "bus_status_messages": false,
    "evidence_urls": []
  }
}
```

---

## 📊 Success Verification

After completing admin steps, verify with:

```bash
# 1. Check branch protection
gh api repos/teano-uTTu-9788/AiCan_2.0/branches/main/protection \
  | jq '.required_status_checks.contexts[]' \
  | grep -E "(sop-v22|VAP|urr|RTP|workflow-lint|code-quality|scorecard|CodeQL|red_team|ci)"

# 2. Check JWT secret
gh secret list --repo teano-uTTu-9788/AiCan_2.0 | grep SERVICE_JWT_PUBLIC_KEY

# 3. Trigger workflow to see checks appear
gh workflow run ci.yml --repo teano-uTTu-9788/AiCan_2.0

# 4. View workflow run
gh run list --repo teano-uTTu-9788/AiCan_2.0 --branch main -L 5
```

---

## 📚 Documentation

**Complete Guide**: `docs/SOP_V22_IMPLEMENTATION_GUIDE.md`
- KASD decision framework
- H0M hypothesis/measurement
- NNP-inspired KIO scoring
- Detailed implementation steps
- Code templates
- Troubleshooting

**Bus Communication**: `DevAge/bus/message_bus.jsonl`
- Search for: `gh-sopv22-enforcement-20251027`

**Outcome Lock**: `.artifacts/outcome_locks/sopv22_enforcement_20251027.json`

---

## 🎯 What This Achieves

**Before**: 
- Workflows in wrong location (DevAge/.github/workflows/)
- Not discoverable by GitHub Actions
- Cannot enforce via branch protection
- N8N integrated without evidence parity

**After**:
- ✅ All 10 required workflows at `.github/workflows/`
- ✅ Discoverable and selectable for branch protection
- ✅ N8N gated until VAP/RTP parity
- ✅ Comprehensive documentation for admin steps
- ✅ Bus coordination message posted
- ✅ Outcome lock for audit trail

**Result**: SOP v22 enforcement is **real** - just needs admin to flip the branch protection switch!

---

**Correlation ID**: `gh-sopv22-enforcement-20251027`  
**SOP Version**: `v22.0`  
**Implementation Date**: 2025-10-27  
**Agent**: GH (GitHub Copilot)
