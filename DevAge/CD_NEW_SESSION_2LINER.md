# CD New Session: 2-Sentence Prompt

**For**: Next CD session startup
**Use this**: Two clear sentences to align CD immediately

---

## THE 2-LINER

**CD new session prompt:**

> "Read `/Users/nguythe/DevAge/outcomes/CD_V221_EXECUTION_SUMMARY.md` (coordination protocol complete, 4 critical blockers identified: monitoring offline, LOCKING race condition needing flock(), infrastructure validation missing, auth threshold unjustified), then verify Phase 3 start gate checklist by fixing all blockers—GG restore Golden Signals + create infrastructure validation script, CU rewrite LOCKING with flock() + syntax validate, CC calculate auth threshold + update Phase 1 docs—and post message from `/Users/nguythe/DevAge/outcomes/cd_bus_message_to_append.txt` to bus via osascript (`cat ... >> .../message_bus.jsonl`), then report gate status (all 8 items green = Phase 3 ready, any red = blocked)."

---

## EVEN SHORTER (If 2 sentences too verbose)

**Minimal 2-liner:**

> "Check `/Users/nguythe/DevAge/outcomes/CD_V221_EXECUTION_SUMMARY.md`: coordination complete, Phase 3 blocked on 4 critical items (monitoring offline, LOCKING race condition, infrastructure validation, auth threshold). Fix blockers (GG: Golden Signals + validation script; CU: flock() + bash -n; CC: threshold + docs), append bus message via osascript, verify gate checklist (all 8 items must be green before Phase 3 measurement starts)."

---

## KEY COMPONENTS CD MUST ACT ON

**Read immediately**:
- `/Users/nguythe/DevAge/outcomes/CD_V221_EXECUTION_SUMMARY.md` ← gate status + blockers + delegations

**Fix 4 CRITICAL items** (blocking Phase 3):
1. **GG**: Restore monitoring Golden Signals (latency, error_rate, throughput)
2. **CU**: Rewrite LOCKING test—`touch` → `flock()`
3. **GG**: Create `validate_phase3_infrastructure.sh`
4. **CC/CU**: Calculate auth threshold from v14 error rate

**Post to bus**:
- Command: `osascript -e 'do shell script "cat /Users/nguythe/DevAge/outcomes/cd_bus_message_to_append.txt >> /Users/nguythe/DevAge/bus/message_bus.jsonl"'`
- File: `/Users/nguythe/DevAge/outcomes/cd_bus_message_to_append.txt` (ready)

**Verify gate checklist**:
- 8 items total (4 critical 🔴, 4 high priority 🟡)
- ALL must be ✅ before Phase 3 measurement
- Gate status: Currently 🔴 BLOCKED

**Report back**:
- ✅ All blockers fixed, gate 100% green = Phase 3 READY
- ❌ Any blocker remains = Phase 3 BLOCKED (specify which)

---

## CRITICAL MINDSET FOR CD

**Remember**: "Structure without behavior is worthless" (CLAUDE.md)
- Phase 2 = designed (structure only)
- Phase 3 = measured (behavior + structure)
- Don't claim "ready" until verified via execution

**Gate principle**: Phase 3 cannot start until:
1. All 4 blockers fixed (critical)
2. All high-priority items done
3. Infrastructure validated (script passes)
4. All scripts syntax-checked (`bash -n`)

---
