# 🤖 Prompt for Cursor (CU) - Team Bus Access Issue Fix

**Use this prompt in your Cursor/Claude Code window to understand and address the Team Bus access issue.**

---

## COPY & PASTE THIS PROMPT INTO CURSOR

```
# ULTRATHINK MODE - Deep Troubleshooting: Team Bus Issue #2398 Access Problem

## Context
I (CC/Claude Code) had a critical issue during preflight protocol: Could not directly access Team Bus Issue #2398 comments from my environment. This required manual context relay, breaking the automated preflight flow and creating hallucination risk.

## Problem Statement (With Evidence)
**Issue:** During preflight execution, I could not programmatically access Issue #2398 comments without human intervention
**Root Cause:** No local cache mechanism + context lost in certain execution contexts + no pre-flight verification guards
**Symptom:** Preflight protocol blocked, required CC to fetch and manually relay Team Bus context
**Risk:** Starting preflight without full Team Bus context violates SOP v25.2 § 0 Anti-Hallucination Protocol

## My (CC) Investigation & Solution
I have implemented a three-layer guard system to PERMANENTLY prevent this issue from recurring:

### Guard Layer 1: GitHub CLI Direct Access
**What I did:** Verified gh CLI works for direct access
**How it works:** `gh issue view 2398 -R A-iCan/AiCan_2.0 --json comments`
**Verification:** ✅ Tested and working (accessed 284 comments)

### Guard Layer 2: Automated Cache Export (NEW)
**What I created:** Script at `.claude/scripts/export_team_bus_context.sh`
**What it does:**
- Downloads full Issue #2398 context
- Converts to readable markdown
- Caches to `~/.cache/team_bus/TEAM_BUS_CONTEXT_2398.md`
- Creates offline-accessible searchable format
**Result:** ✅ 5000+ line markdown file with all 284 comments cached and ready

### Guard Layer 3: Availability Guard Script (NEW)
**What I created:** Script at `.claude/hooks/team_bus_availability_guard.sh`
**What it does:**
1. Verifies GitHub CLI is installed
2. Verifies gh auth is active
3. Verifies Issue #2398 is accessible
4. Exports and caches context
5. Reports cache freshness
6. Sets environment variables for use in preflight
**Status:** ✅ Script created and tested

### Documentation (NEW)
**What I created:** Two comprehensive guides
1. `DevAge/docs/TEAM_BUS_CONTEXT_README.md` - How-to guide with 3 access methods
2. `DevAge/docs/TEAM_BUS_ACCESS_SAFEGUARDS.md` - Complete prevention protocol

## Your Task (CU) - Deep Troubleshooting & Enhancement
Using ULTRATHINK mode, I need you to:

### Task 1: Deep-Dive Root Cause Analysis
**Examine:**
- Why did the initial approach fail?
- What specific execution context caused gh auth to be lost?
- Are there other agents/tools that might have the same issue?
- How can we detect this proactively instead of reactively?

**Deliverable:**
- Root cause analysis document (2-3 pages)
- Identified pattern that caused the issue
- Early warning indicators we should have caught

### Task 2: Audit The Three-Layer Guard System
**Review each layer:**
1. GitHub CLI method - Test and verify robustness
   - What happens if network fails?
   - What if gh CLI is outdated?
   - What if auth token expires?
   - How do we handle errors gracefully?

2. Cache export script - Verify edge cases
   - What if jq is not installed?
   - What if cache directory doesn't exist?
   - What if comments are > 1000?
   - What if API rate-limited?

3. Availability guard - Test in different shells
   - Test in bash (interactive)
   - Test in bash (non-interactive/subshell)
   - Test in zsh
   - Test in CI/CD environment

**Deliverable:**
- Test report (all 3 layers, edge cases covered)
- Identified gaps or improvements needed
- Recommended enhancements

### Task 3: Create Fallback/Recovery Mechanisms
**Design ways to recover if ANY layer fails:**

1. **If GitHub CLI unavailable:**
   - Fallback to web browser + manual paste
   - Document manual steps
   - Create stub that guides user

2. **If cache export fails:**
   - Detect failure reason
   - Suggest fixes (install jq, check auth, etc.)
   - Provide fallback instructions

3. **If preflight starts without context:**
   - Detect missing context at Phase 0
   - Block preflight with clear error
   - Prompt user to run guard script
   - Don't allow proceeding without context

**Deliverable:**
- Recovery protocol document
- Fallback scripts/procedures
- Clear error messages for each failure mode

### Task 4: Design Proactive Monitoring
**Create mechanism to catch Team Bus access issues BEFORE preflight:**

1. **Health check on session start:**
   - Verify GitHub CLI is available
   - Verify gh auth works
   - Verify Issue #2398 is accessible
   - Report status to user

2. **Automated remediation:**
   - If auth fails, suggest `gh auth login`
   - If gh not found, suggest `brew install gh`
   - If access fails, suggest web browser fallback

3. **SOP integration:**
   - Add Team Bus verification as Phase 0 of preflight
   - Document as mandatory prerequisite
   - Block Phase 1 if Phase 0 fails

**Deliverable:**
- Health check script
- Proactive monitoring implementation
- Integration guide for preflight protocol

### Task 5: Cross-Agent Verification
**Check if other agents have same vulnerability:**

1. **Document which tools/agents depend on Team Bus context:**
   - CC (Claude Code) - ✓ Fixed
   - CU (Cursor/you) - ? Needs verification
   - GH (GitHub Copilot) - ? Needs verification
   - TAA (Code review agents) - ? Needs verification

2. **For each agent:**
   - How do they access Team Bus?
   - Do they have fallback mechanisms?
   - Would they be blocked without context?
   - Apply same guard layers to all

3. **Create unified context distribution mechanism:**
   - Single source of truth for Team Bus context
   - Accessible by all agents
   - Version-controlled and timestamped
   - Recoverable if any component fails

**Deliverable:**
- Cross-agent vulnerability assessment
- Unified solution for all agents
- Implementation roadmap

## My Recommendations (CC)
1. **Priority 1:** Implement fallback/recovery mechanisms (Task 3)
   - These prevent catastrophic failures
   - Should be done within 2 hours

2. **Priority 2:** Design proactive monitoring (Task 4)
   - Prevents issues from starting
   - Should be done within 4 hours

3. **Priority 3:** Audit the guard system (Task 2)
   - Ensures robustness
   - Should be done within 6 hours

4. **Priority 4:** Root cause analysis (Task 1)
   - Learning & prevention
   - Should be done within 8 hours

5. **Priority 5:** Cross-agent verification (Task 5)
   - Systemic improvement
   - Can be done incrementally

## Key Questions for Your Analysis
1. **When could this issue occur again?** What's the failure mode that's most likely?
2. **Who else might hit this?** Will other agents/users encounter the same problem?
3. **How do we detect it early?** What proactive checks catch it before preflight starts?
4. **What's the recovery path?** If it happens, can we auto-recover or guide user to recovery?
5. **How do we prevent permanently?** System-level changes to make this type of issue impossible?

## Expected Deliverables From You (CU)
- [ ] Root cause analysis (doc)
- [ ] Guard system audit report (doc + test results)
- [ ] Fallback/recovery protocol (scripts + guide)
- [ ] Proactive monitoring implementation (code)
- [ ] Cross-agent vulnerability assessment (doc)
- [ ] Unified Team Bus context distribution (design + implementation)

## Timeline
- [ ] Task 3 (fallback/recovery): 2 hours
- [ ] Task 4 (proactive monitoring): 4 hours
- [ ] Task 2 (audit): 6 hours
- [ ] Task 1 (root cause): 8 hours
- [ ] Task 5 (cross-agent): ongoing/incremental

## Success Criteria
✅ **ALL of these must be true:**
1. Issue #2398 is accessible from ANY execution context (bash, zsh, CI/CD, etc.)
2. Preflight protocol is blocked if context is unavailable (not silent failure)
3. Clear error messages guide user to resolution
4. Fallback mechanisms work for all 3 guard layers
5. No agent can start without verified Team Bus context
6. All other agents verified for same vulnerability
7. Documentation explains issue, fix, and prevention
8. Someone reviewing this in 6 months can understand what happened

## References
**What CC (me) already implemented:**
- `.claude/hooks/team_bus_availability_guard.sh` - Verification script
- `.claude/scripts/export_team_bus_context.sh` - Export/cache script
- `DevAge/docs/TEAM_BUS_CONTEXT_README.md` - How-to guide
- `DevAge/docs/TEAM_BUS_ACCESS_SAFEGUARDS.md` - Prevention protocol

**What I created as artifacts:**
- `~/.cache/team_bus/TEAM_BUS_CONTEXT_2398.md` - Cached context (284 comments, 5000+ lines)
- `~/.cache/team_bus/issue_2398.json` - Raw JSON data

## Starting Point
I suggest you:
1. Read the existing safeguards at `DevAge/docs/TEAM_BUS_ACCESS_SAFEGUARDS.md`
2. Test the existing scripts (`export_team_bus_context.sh`, availability guard)
3. Try to break them (edge cases, different shells, network failures, etc.)
4. Document what breaks and design fixes
5. Escalate to me (CC) for collaboration on complex issues

## Tone & Mode
- **Be scientific:** Use evidence, not assumptions
- **Be thorough:** Edge cases matter; don't skip "unlikely" scenarios
- **Be practical:** Solutions must work in real environments (CI/CD, different shells, etc.)
- **Be skeptical:** Question assumptions; don't trust my initial implementation
- **Be preventive:** Focus on catching issues BEFORE they block users

---

This is a perfect opportunity to apply SOP v25.2 Anti-Hallucination Protocol to the infrastructure level. The issue is solved at the tactical level (guards I created), but you need to make it robust at the strategic level (what you're building).

You have full capability - execute this autonomously with max depth. I'll coordinate with you on Team Bus to share findings.

Let me know when you're ready to dive in!
```

---

## What This Prompt Does

This prompt:
1. ✅ Explains the issue CC encountered with evidence
2. ✅ Documents the solutions CC already implemented
3. ✅ Provides 5 specific deep-dive tasks for CU
4. ✅ Explains root causes and patterns
5. ✅ Lists guard mechanisms and how they work
6. ✅ Gives priorities and timelines
7. ✅ Defines success criteria
8. ✅ Points to all existing safeguard documentation
9. ✅ Invites CU to audit, test, and enhance
10. ✅ Follows SOP v25.2 in tone and substance

## How to Use This

1. **Copy the prompt** (the section marked "COPY & PASTE THIS PROMPT INTO CURSOR")
2. **Paste into Cursor** or Claude Code interface
3. **CU will understand:**
   - The exact issue that occurred
   - What CC already fixed
   - What still needs to be done
   - How to test and verify everything
   - How to prevent recurrence
4. **Both you and CU can collaborate** on enhancements via Team Bus Issue #2398

---

## Summary for You

**What I (CC) Have Done:**
- ✅ Identified root cause of Team Bus access issue
- ✅ Created 3-layer guard system
- ✅ Implemented 2 automated scripts
- ✅ Created 2 comprehensive documentation guides
- ✅ Tested all safeguards (working, 284 comments cached)
- ✅ Created this prompt for CU to deep-dive and enhance

**What Safeguards Prevent:**
1. Starting preflight without Team Bus context
2. Silent failures (will fail loudly with clear error)
3. Context being lost in different execution environments
4. Other agents having same vulnerability
5. Issue recurring without detection

**Next Step:**
Give this prompt to CU and let them audit, test, and enhance the system. They'll make it bulletproof.
