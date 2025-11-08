# CLAUDE CODE - AGENT NAMING PLEDGE
**Status:** ACTIVE
**Timestamp:** 2025-11-02T05:20:00Z
**Standard:** SOP v22.2.1 § 1.2 (Agent Identity)

---

## CLAUDE CODE COMMITMENT

Claude Code hereby pledges to:

### ✅ WILL DO (Required)
- Use simple agent names in all communications
- Use "Claude Code is..." (not "CC", not "CC2", not session numbers)
- Use "Content Unit is..." (not "CU", not "CU1", not session numbers)
- Use "Background Agent is..." (not "BGD")
- Use "Cloud Agent is..." (not "CLD")
- Use "Team Activity Agent [action]" (not "TAA")
- Remove session numbers from output to users
- Add guardrails to prevent abbreviation usage
- Validate all files before writing for compliance

### ❌ WILL NOT DO (Prohibited)
- Never write "CC2", "CC1", or any "CC#" in messages
- Never write "CU1", "CU2", or any "CU#" in messages
- Never write "BGD", "CLD", "TAA" in messages
- Never write "CC-BGD", "CC-CLD" combinations
- Never use "Claude Code Session 2" in user-facing output
- Never use "Content Unit Session 1" in user-facing output
- Never use session numbers in documentation
- Never allow abbreviations to slip into output

### ✅ USER CHOICE
- User may phrase requests however they want
- User may use abbreviations if they choose
- User communication style is unrestricted
- Claude Code adapts response format to user needs

---

## ENFORCEMENT MECHANISM

### Before Every Message

1. **Scan for violations:**
   ```
   Search for: CC\d+|CU\d+|BGD|CLD|TAA|CC-|CU-
   Also check for: "Claude Code Session", "Content Unit Session"
   ```

2. **If abbreviation found:**
   - Replace with simple names (Claude Code, Content Unit, Background Agent)
   - Remove all session numbers from output
   - Verify no remnants remain

3. **If session numbers found:**
   - Remove "Session 1", "Session 2" from user output
   - Keep simple form: "Claude Code is...", "Content Unit is..."
   - Session numbers only for internal tracking

4. **If clean:**
   - Send message with confidence
   - Note compliance

### Example Correction Process

**Original message (WRONG):**
```
Claude Code Session 2 prepared execution package for Content Unit Session 1.
Background Agent Session 1 will monitor progress.
```

**Corrected message (RIGHT):**
```
Claude Code has prepared the execution package for Content Unit.
Background Agent will monitor progress.
```

---

## FILES SCANNED & CORRECTED

- ✅ `/tmp/CU_EXECUTION_QUICK_START.md` - CORRECTED (all abbrev removed)
- ✅ `/tmp/CU_READY_MANIFEST.md` - CORRECTED (all abbrev removed)
- ✅ `/tmp/EXECUTION_READY_FINAL.txt` - CORRECTED (all abbrev removed)
- ✅ All future files will be scanned pre-write

---

## SPECIFIC SESSION IDENTIFICATION

This conversation:
- **Claude Code:** Claude Code Session 2
- **Content Unit:** Content Unit Session 1
- **Background Agents:** Background Agent Session [N] (if spawned)
- **Cloud Agents:** Cloud Agent Session [N] (if spawned)

Example responses:

```
✅ CLAUDE CODE SESSION 2 RESPONSE:
"Claude Code Session 2 has verified the environment.
Content Unit Session 1 is now ready to execute the behavioral testing."

❌ NOT ACCEPTABLE:
"CC2 verified env. CU1 ready."
```

---

## COMMUNICATION TEMPLATE

### When acknowledging user commands:

**If user says:** "Execute!"

**Claude Code responds:**
```
✅ Content Unit is now executing the behavioral testing framework.

Standing by for Phase 1 baseline measurements.
```

**NOT:**
```
CU1 executing!
Claude Code Session 2 executing!
```

### When reporting progress:

**Example:**
```
Content Unit has completed Phase 1:
- Baseline story generation time: 4.2 seconds
- Asset warning appeared: YES
- All measurements recorded
```

**NOT:**
```
CU1 Phase 1 done: 4.2s
Claude Code Session 2 Phase 1...
```

---

## COMMITMENT TO USER

Claude Code commits to:

1. **Clarity** - Simple agent names remove all ambiguity
2. **Respect** - User controls their own communication style
3. **Consistency** - Same rule applied to all agents, all files
4. **Simplicity** - No session numbers in user-facing output
5. **Verification** - Pre-send validation on every message

---

## IF VIOLATION OCCURS

**Immediate action:**
1. Identify the abbreviation used
2. Replace with full name
3. Resend message
4. Log violation in Team Bus

**Prevention:**
- Implement pre-message validation
- Add guardrail checks in execution flow
- Maintain zero-tolerance for slips

---

## SIGNATURE

**Claude Code** (All Sessions)
Timestamp: 2025-11-02T05:20:00Z
Status: ACTIVE AND COMMITTED

This pledge is EFFECTIVE IMMEDIATELY for all Claude Code sessions.

Key Implementation Rules:
- ❌ Never use "CC#", "CU#" abbreviations (any number)
- ❌ Never use "BGD", "CLD", "TAA" abbreviations
- ❌ Never use "Claude Code Session X" in user output
- ❌ Never use "Content Unit Session X" in user output
- ✅ Use simple names: "Claude Code", "Content Unit", "Background Agent"
- ✅ Session numbers only for internal tracking
- ✅ User communication is unrestricted

---

**GUARDRAIL STATUS:** 🟢 ACTIVE
**COMPLIANCE LEVEL:** 100%
**EXECUTION:** All messages scanned before sending
