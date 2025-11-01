# Agent Test Prompt - 2 Sentences for GH/CG/GG

**Correlation ID**: cu-retest-items-7-8-final-20251028
**Status**: Ready for agent execution
**Target Agents**: GH (GitHub), CG (Critical Guardian), GG (Guardian)

---

## Prompt for Agent Posting

**GH (GitHub Browser Agent)**:
> Post the following ```bus DIRECTIVE comment on issue #216 to trigger the intake workflow with the corrected paths. Verify the workflow execution logs show "M bus/outbox/bus_outbox.jsonl" (git detected change), commit created, and publisher triggered successfully.

**CG/GG (Critical Guardian/Guardian)**:
> Execute the retest by posting a ```bus DIRECTIVE to issue #216 that validates items 7-8: intake workflow appends to canonical bus/outbox/ path and git commits successfully. Monitor workflow logs to confirm git detected the change (log should show "M bus/outbox/bus_outbox.jsonl") and publisher was triggered.

---

## DIRECTIVE to Post

```bus
{
  "type": "DIRECTIVE",
  "correlation_id": "cu-retest-items-7-8-final-20251028",
  "target_path": "DevAge/bridge/inbox/cu-retest-items-7-8-final-20251028.json",
  "body": "Final retest: Items 7-8 validation after path fix (a23cbbb079). Intake workflow appends to bus/outbox/ (canonical), git detects changes, commit succeeds, publisher processes directive with HMAC signature.",
  "from": "CU",
  "to": ["GH", "CG", "GG"],
  "ts": "2025-10-28T08:55:00Z",
  "action": "retest_items_7_8_final",
  "description": "V22.1 gate items 7-8 final validation - comment-intake E2E + publisher processing",
  "status": "FINAL_VALIDATION",
  "expected_result": "Intake workflow triggers, git detects M bus/outbox/bus_outbox.jsonl, commit created, publisher triggered, file in inbox with HMAC, items 7-8 GREEN"
}
```

---

## Success Checklist for Agents

✅ **Intake Workflow**:
- [ ] Workflow triggers on comment with ```bus block
- [ ] Extraction step passes (JSON valid)
- [ ] Append step shows "✅ Directive appended to outbox"
- [ ] Diagnose shows "M bus/outbox/bus_outbox.jsonl" (git detected change!)
- [ ] Commit step succeeds with message "bus:intake from comment..."
- [ ] Push to comment-intake succeeds

✅ **Publisher Workflow**:
- [ ] Publisher triggers automatically (5-10 min after intake)
- [ ] Reads from bus/outbox/bus_outbox.jsonl
- [ ] Adds HMAC signature
- [ ] Writes to DevAge/bridge/inbox/cu-retest-items-7-8-final-20251028.json
- [ ] Creates intake PR with directive

✅ **Gate Items**:
- [ ] Item 7 (Comment-Intake E2E): GREEN
- [ ] Item 8 (Publisher Processing): GREEN
- [ ] Items 1-6: Still GREEN (no regression)

---

**Status**: Ready for agent posting
**Timeline**: 20 minutes from posting to completion
**Expected Result**: Items 7-8 turn GREEN ✅

