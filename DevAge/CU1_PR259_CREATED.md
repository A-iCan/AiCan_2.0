# CU1 PR #259 Created - Outbox Path Unification

**Date**: 2025-10-30  
**PR Number**: #259  
**Branch**: `fix/unify-outbox-path`  
**Status**: ✅ READY FOR REVIEW

---

## ✅ PR Details

**URL**: https://github.com/teano-uTTu-9788/AiCan_2.0/pull/259

**Title**: `fix(ci): unify outbox path and align publisher push trigger`

**Summary**:
- Aligns publisher push trigger to watch canonical path `bus/outbox/bus_outbox.jsonl`
- Fixes path mismatch that broke zero-relay capability
- Restores GitHub App direct write functionality

---

## 🔧 Changes Made

### **File Modified**
- `projects/AiCan_2.0/.github/workflows/bridge_outbox_publisher.yml`

### **Change Applied**
```yaml
# BEFORE:
  push:
    paths:
      - "DevAge/bus/outbox/github_directives.jsonl"  # WRONG
      - "DevAge/scripts/outbox_to_inbox.py"

# AFTER:
  push:
    paths:
      - "bus/outbox/bus_outbox.jsonl"  # CORRECT (canonical)
      - "DevAge/scripts/outbox_to_inbox.py"
```

---

## 📊 Path Alignment

### **Before Fix**
- **Intake writes**: `bus/outbox/bus_outbox.jsonl` ✅
- **Publisher watches**: `DevAge/bus/outbox/github_directives.jsonl` ❌ (mismatch)
- **Publisher reads**: `bus/outbox/bus_outbox.jsonl` ✅

### **After Fix**
- **Intake writes**: `bus/outbox/bus_outbox.jsonl` ✅
- **Publisher watches**: `bus/outbox/bus_outbox.jsonl` ✅ (aligned)
- **Publisher reads**: `bus/outbox/bus_outbox.jsonl` ✅

---

## 🎯 Expected Impact

**Zero-Relay Restoration**:
- Intake workflow writes to canonical path ✅
- Publisher workflow watches canonical path ✅
- Publisher workflow reads canonical path ✅
- Path alignment enables zero-relay E2E flow ✅

**GitHub App Direct Write**:
- After merge, GitHub App can post via Issues with ```bus blocks
- No user relay needed for directive ingestion
- Automatic intake → publisher → bridge-inbox flow

---

## 📋 Verification Steps (After Merge)

1. **Post test directive** on any issue:
   ```bus
   {
     "type": "DIRECTIVE",
     "from": "CG",
     "to": ["CU"],
     "action": "test_zero_relay",
     "correlation_id": "test-zero-relay-001"
   }
   ```

2. **Verify intake runs**:
   - Check GitHub Actions: "Comment Intake → Outbox" workflow
   - Verify: Comment confirmation posted

3. **Verify publisher runs**:
   - Check GitHub Actions: "Bridge Outbox Publisher" workflow
   - Verify: Triggered within 5 min or on push

4. **Verify bridge-inbox commit**:
   - Check `bridge-inbox` branch for new commit
   - Verify: Files appear in `DevAge/bridge/inbox/`

---

## ✅ Acceptance Criteria

- [x] Publisher push path aligned to canonical `bus/outbox/bus_outbox.jsonl`
- [x] PR created and ready for review
- [ ] PR merged (pending)
- [ ] E2E test passed (pending merge)
- [ ] Zero-relay verified (pending merge)

---

**Status**: ✅ PR #259 CREATED - Ready for review and merge  
**Next**: Review PR, merge, then test zero-relay with ```bus directive

CU1 PR #259 creation complete. Outbox path unification fix ready for review.

