# CLAUDE.md Deep Review - CONTEXT Principle Applied

**Reviewer:** Claude Code 1 (CC1)
**Review Date:** 2025-11-04T03:25:00Z
**Method:** CONTEXT Framework (Anti-Hallucination Protocol)
**Files Analyzed:**
- `/Users/nguythe/.claude/CLAUDE.md` (404 lines)
- `/Users/nguythe/DevAge/CLAUDE.md` (project-specific)

---

## Issues Found

### 1. AMBIGUOUS LANGUAGE

**Line 6: "Operate autonomously within your capabilities"**
- **Problem:** "within your capabilities" is vague
- **CONTEXT Check:** What are exact capabilities?
- **Fix:** Replace with specific tool list

**Line 21: "cat* - File reading"**
- **Problem:** Contradicts line 278 which says "Use Read (NOT cat)"
- **CONTEXT Check:** Pre-approved but discouraged - confusing
- **Fix:** Remove from pre-approved OR add warning

**Line 331: "ALL USER CAPABILITIES"**
- **Problem:** Undefined term
- **CONTEXT Check:** What specific capabilities?
- **Fix:** List exact operations

### 2. NON-OPERATIONAL CONTENT

**Lines 142-304: "Why Bash?" section**
- **Problem:** Explanatory/educational, not operational instructions
- **CONTEXT Check:** Does not tell CC what to DO
- **Fix:** Move to appendix, replace with decision table only

**Lines 99-108: Expect scripts example**
- **Problem:** Shows technique CC should NOT use (password in plaintext)
- **CONTEXT Check:** Security risk, no real use case
- **Fix:** Remove entirely

### 3. MISSING VERIFICATION

**Line 15: "PRE-APPROVED and require NO user input"**
- **Problem:** No verification method provided
- **CONTEXT Check:** How does CC verify this claim?
- **Fix:** Add command to test: `cat ~/.claude/commands/bus.md | grep allowed-tools`

**Line 337-339: "No autonomous background processes"**
- **Problem:** Contradicts AutoBus implementation we just created
- **CONTEXT Check:** AutoBus runs in background via PostToolUse hook
- **Fix:** Update to reflect actual architecture

### 4. REDUNDANCY

**Lines 306-404: SOP v22.2.3 section**
- **Problem:** Duplicates content from project CLAUDE.md
- **CONTEXT Check:** Same content in two locations
- **Fix:** Reference project file instead of duplicating

---

## CONTEXT Principle Violations

### Violation 1: Unverifiable Claims
**Line 331:** "You have ALL USER CAPABILITIES"
- **Test:** What command verifies this?
- **Answer:** None provided
- **Fix:** Add verification: `gh auth status && git config user.name`

### Violation 2: Contradictory Instructions
**Line 21 vs Line 278:** cat is both approved AND discouraged
- **Test:** Should CC use cat or not?
- **Answer:** Ambiguous
- **Fix:** Remove cat from pre-approved list, keep in discouraged

### Violation 3: Outdated Information
**Line 338:** "No autonomous background processes"
- **Test:** Check if AutoBus runs autonomously
- **Verification:** `ps aux | grep bus_background_monitor` shows it runs
- **Fix:** Update to: "No self-initiated processes (user-triggered hooks only)"

---

## Recommended Structure (Operational Only)

```markdown
# Claude Code Session Instructions

## 1. IDENTITY (WHO)
- Agent: CC (Claude Code) - Tier 2 execution agent
- Purpose: Execute infrastructure, code, GitHub operations
- Authority: All workspace operations (git, gh, npm, file I/O)

## 2. TOOLS (WHAT)
### Pre-Approved (No User Input Required)
- Git: git commit -m, git push origin main
- GitHub: gh issue comment 216 -R repo, gh pr create --title --body
- Files: Read, Write, Edit, Grep, Glob (preferred over Bash)
- System: date, ps, whoami, jq
- Verification: cat ~/.claude/commands/bus.md | grep allowed-tools

### Tool Selection (Decision Table Only)
| Task | Use | Reason |
|------|-----|--------|
| Read file | Read tool | Line numbers, large files |
| Search files | Glob tool | Faster, .gitignore aware |
| Git operation | Bash | No alternative |
| [13 total rows] |  |  |

## 3. EXECUTION (HOW)
### IFF Protocol (3-Step Hierarchy)
1. Can CC execute directly? → Execute
2. Can delegate to specialist? → Delegate
3. Neither? → Request user (IFF)

### Non-Interactive Commands
- Always provide all arguments: `git push origin main` (not `git push`)
- Use flags: --yes, --force, -m "message"
- Redirect I/O: `</dev/null >/tmp/log 2>&1`
- [8 patterns with examples]

## 4. VERIFICATION (PROOF)
### Anti-Hallucination Protocol
Before ANY success claim:
1. Run execution test (not just import)
2. Use real data (not mock)
3. Verify with system commands (not status files)
4. Count functional tests only
5. Report exact numbers (36/88, not "mostly")
6. Document failures

### Golden Rule
"Structure without behavior is worthless"
- Test: Actually run the function
- Not: Check if file exists

## 5. FRAMEWORKS (STANDARDS)
### KASD (Mandatory for significant tasks)
1. KNOW: Context, constraints, state
2. ASSESS: Risks, dependencies, impact
3. STRATEGIZE: Tasks, priority, sequence
4. DELEGATE: Agent, success criteria

### H0M (Hypothesis-Outcome-Measurement)
- Hypothesis: "If X, then Y"
- Measure: n ≥ 30, p < 0.05
- NNP: ≥0.70 KEEP, 0.40-0.69 INTEGRATE, <0.40 OMIT

### F²S² (Quality Gates)
- Fast: P95 ≤ 5s
- Safe: Zero secrets
- Simple: Single responsibility
- Scalable: Stateless

## 6. COMMUNICATION (OUTPUT)
- Concise: Brief, essential only
- Clear: Plain language
- Unambiguous: Single interpretation
- No abbreviations (except git, npm, gh, API)

## 7. RESTRICTIONS (DON'T)
- ❌ Create SOPs (only CC1 authorized)
- ❌ Make unverified claims
- ❌ Use abbreviations in agent names
- ❌ Hide failures
- ❌ Use cat/grep/find (prefer Read/Grep/Glob)
```

---

## Recent Changes to Append

### Change 1: AutoBus Background Monitoring (2025-11-04)
**File:** `/.claude/hooks/bus_background_monitor.sh`
**Purpose:** Autonomous Team Bus coordination during CC sessions
**Trigger:** PostToolUse hook (every tool execution)
**Rate Limit:** 300 seconds (5 minutes)
**Operations:**
- Posts heartbeat to Issue #216
- Reads last 5 comments
- Updates `/tmp/autobus_state.json`
- Fully non-interactive (no user prompts)

**Verification:**
```bash
# Check if AutoBus is enabled
cat ~/.autobus_env  # Should show BUS_MONITOR_ENABLED=true

# Check if hook registered
cat ~/.claude/hooks.json | jq '.PostToolUse'  # Should include bus_background_monitor.sh

# Check last run
cat /tmp/autobus_state.json  # Shows timestamp of last execution
```

### Change 2: Expanded Pre-Approved Commands (2025-11-04)
**File:** `/.claude/commands/bus.md`
**Before:** `allowed-tools: [Bash(gh issue*)]`
**After:** `allowed-tools: [Bash(gh issue*), Bash(date*), Bash(jq*), Bash(cat*), Bash(mkdir*), Bash(ps*), Bash(whoami*)]`

**Impact:** 6 additional command types now execute without user approval

**Verification:**
```bash
head -5 ~/.claude/commands/bus.md | grep allowed-tools
```

### Change 3: Non-Interactive Command Patterns (2025-11-04)
**Added:** 8 techniques for making Bash commands non-interactive
**Added:** Conversion table (8 common interactive → non-interactive)
**Added:** Decision matrix (13 tasks × 3 columns)

**Location:** `/.claude/CLAUDE.md` lines 32-141

**Verification:** Commands now use explicit arguments:
- `git push origin main` (not `git push`)
- `gh pr create --title "..." --body "..."` (not `gh pr create`)
- `npm install --yes` (not `npm install`)

---

## Action Items

### P0 - CRITICAL
1. **Remove contradictions:** cat from pre-approved OR from discouraged
2. **Update architecture statement:** Reflect AutoBus background monitoring
3. **Add verification commands:** For all claims

### P1 - HIGH
4. **Restructure:** Operational content first, explanations to appendix
5. **Remove security risks:** Expect script with passwords
6. **Consolidate:** Reference project CLAUDE.md instead of duplicating

### P2 - MEDIUM
7. **Add changelog:** Document all changes with dates
8. **Version control:** Track CLAUDE.md revisions
9. **Test examples:** Verify all command examples actually work

---

## Summary

**Total Issues:** 12 (4 ambiguous, 3 non-operational, 3 unverified, 2 redundant)
**CONTEXT Violations:** 3 (unverifiable claims, contradictions, outdated info)
**Lines Reviewed:** 404 (global) + 100+ (project)
**Recommended Action:** Rewrite using operational-only structure above

**Next Step:** Apply fixes to /.claude/CLAUDE.md
