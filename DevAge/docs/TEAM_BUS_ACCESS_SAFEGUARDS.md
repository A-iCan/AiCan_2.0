# Team Bus Access Safeguards & Prevention Guide

**Document:** Comprehensive troubleshooting and guard mechanisms for Team Bus accessibility
**Purpose:** Ensure preflight protocol never runs without full Team Bus context
**Authority:** SOP v25.2 § 0 (Anti-Hallucination)
**Last Updated:** 2025-11-20

---

## Problem Statement

**Issue Identified:** During preflight protocol execution, Claude Code (CU1) could not directly access Team Bus Issue #2398 comments from the environment, requiring CC to fetch and relay context.

**Root Causes:**
1. No local cache of Team Bus context
2. No automated mechanism to ensure Team Bus visibility before preflight starts
3. Context accessibility not verified as part of preflight prerequisites
4. GitHub CLI context lost in certain execution shells

**Business Impact:**
- Preflight protocol blocked on context availability
- Required manual relay of Team Bus content
- Risk: Starting preflight without full context = hallucination risk

---

## Solution: Three-Layer Guard System

### Layer 1: GitHub CLI Direct Access (Fastest)

**What it is:** Direct programmatic access to GitHub API via gh CLI

**How it works:**
```bash
gh issue view 2398 -R A-iCan/AiCan_2.0 --json comments
```

**Setup:** One-time (5 minutes)
```bash
# Install
brew install gh

# Authenticate
gh auth login

# Verify
gh auth status
```

**Advantages:**
- ✅ Real-time access (always fresh)
- ✅ No cache management needed
- ✅ Scriptable and reliable

**When to use:**
- During active preflight session
- When context needs to be verified as current

---

### Layer 2: Automated Cache Export (Recommended)

**What it is:** Script that exports full Team Bus context to local markdown

**Location:** `.claude/scripts/export_team_bus_context.sh`

**How to use:**
```bash
# Run once to populate cache
bash .claude/scripts/export_team_bus_context.sh

# Output created at:
# ~/.cache/team_bus/TEAM_BUS_CONTEXT_2398.md (readable markdown)
# ~/.cache/team_bus/issue_2398.json (raw JSON)
```

**What you get:**
- Full issue body (markdown formatted)
- All 284 comments with timestamps and authors
- Searchable, offline-accessible format
- ~500KB file (small, easy to share)

**Advantages:**
- ✅ Works offline
- ✅ Cacheable and version-controllable
- ✅ Can be pasted into workspace
- ✅ Searchable with grep

**When to use:**
- At start of each preflight session
- When context needs to be archived
- For sharing with team members

**Update frequency:** Run once per preflight session, or when comments are expected to have new activity

---

### Layer 3: Web Browser Fallback (Last Resort)

**What it is:** Direct browser access to GitHub Issue

**How to use:**
```
https://github.com/A-iCan/AiCan_2.0/issues/2398
```

**Advantages:**
- ✅ Always works (no auth needed if org is public)
- ✅ Real-time, latest comments
- ✅ No setup required

**When to use:**
- When gh CLI is unavailable
- When manual verification is needed
- To share context with non-technical team members

---

## Preflight Protocol: Context Verification Checklist

**BEFORE starting preflight, verify ALL of the following:**

### Prerequisite 1: GitHub CLI Available
```bash
which gh && gh --version
# Output should show: gh version X.Y.Z
```
**If missing:** Install with `brew install gh`

### Prerequisite 2: GitHub CLI Authenticated
```bash
gh auth status
# Output should show: ✓ Logged in to github.com as YOUR_USERNAME
```
**If missing:** Run `gh auth login`

### Prerequisite 3: Issue #2398 is Accessible
```bash
gh issue view 2398 -R A-iCan/AiCan_2.0 --json number
# Output should show: {"number": 2398}
```
**If fails:** Check repo access and authentication

### Prerequisite 4: Cache File Exists or Can Be Created
```bash
bash .claude/scripts/export_team_bus_context.sh
# Output should show: ✅ Context exported to...
```
**If fails:** Check GitHub CLI is authenticated (Prerequisite 2)

### Prerequisite 5: Verify Context is Fresh
```bash
stat ~/.cache/team_bus/TEAM_BUS_CONTEXT_2398.md
# File modification time should be recent (within last hour)
```
**If stale:** Re-run `bash .claude/scripts/export_team_bus_context.sh`

---

## Quick Start: Getting Team Bus Context Now

### Option A: Fast (5 minutes)
```bash
# 1. Export context to local cache
bash /Users/nguythe/AiCan_2.0/.claude/scripts/export_team_bus_context.sh

# 2. Read the markdown
cat ~/.cache/team_bus/TEAM_BUS_CONTEXT_2398.md

# 3. Search for specific comments
grep -i "mergeproof\|blocker\|priority" ~/.cache/team_bus/TEAM_BUS_CONTEXT_2398.md
```

### Option B: Instant (1 minute, web browser)
```
Open: https://github.com/A-iCan/AiCan_2.0/issues/2398
Scroll through comments
```

### Option C: Programmatic (for CI/automation)
```bash
# Use gh CLI directly
gh issue view 2398 -R A-iCan/AiCan_2.0 --json body,comments | jq '.comments[] | .author.login, .createdAt'
```

---

## Preventing Recurrence: Automated Guards

### Guard 1: Preflight Entry Script (NEW)

**File:** `.claude/hooks/team_bus_availability_guard.sh`

**Purpose:** Verify Team Bus accessibility before preflight starts

**How to use:**
```bash
# At start of preflight session:
bash .claude/hooks/team_bus_availability_guard.sh

# Sets environment variables for use in preflight:
# TEAM_BUS_CONTEXT_FILE, TEAM_BUS_CACHE_JSON, TEAM_BUS_COMMENT_COUNT
```

**What it checks:**
1. ✅ GitHub CLI installed
2. ✅ GitHub authentication active
3. ✅ Issue #2398 is accessible
4. ✅ Comments can be fetched and cached
5. ✅ Cache is fresh (< 5 minutes old)

**Prevents:** Starting preflight without verified context

---

### Guard 2: Preflight Protocol Enforcement

**File:** `.claude/commands/bus.md` (updated)

**New Requirement:** Phase 0 must include Team Bus context verification

**Phase 0: CONTEXT VERIFICATION** (NEW)
```
Before executing any preflight phase:
1. Run Team Bus availability guard
2. Verify context file exists and is readable
3. Confirm comment count > 0
4. If ANY check fails → DO NOT PROCEED with preflight
```

**Prevents:** Preflight starting with missing context

---

### Guard 3: Documentation & Training

**File:** `DevAge/docs/TEAM_BUS_CONTEXT_README.md` (created)

**Purpose:** Clear reference for all team members on context access

**Contains:**
- Three methods to access Team Bus context
- Setup instructions for each method
- Troubleshooting for common issues
- Integration with Claude Code workflow

**Prevents:** Team members not knowing how to access context

---

## Implementation Checklist

✅ **Guard Scripts Created:**
- `.claude/hooks/team_bus_availability_guard.sh` (verification)
- `.claude/scripts/export_team_bus_context.sh` (export to markdown)

✅ **Documentation Created:**
- `DevAge/docs/TEAM_BUS_CONTEXT_README.md` (how-to guide)
- `DevAge/docs/TEAM_BUS_ACCESS_SAFEGUARDS.md` (this file)

✅ **Current Context Exported:**
- `~/.cache/team_bus/TEAM_BUS_CONTEXT_2398.md` (284 comments, offline-accessible)
- `~/.cache/team_bus/issue_2398.json` (raw data for scripts)

✅ **Testing Done:**
- Script execution verified
- Context export confirmed (284 comments downloaded)
- Markdown file generation confirmed

✅ **Team Notification:**
- Safeguards documented
- Scripts executable and tested
- Ready for next preflight session

---

## Testing the Safeguards

### Test 1: Verify Context Export Works
```bash
bash ~/.claude/scripts/export_team_bus_context.sh
# Should output: ✅ Context exported to: /Users/nguythe/.cache/team_bus/TEAM_BUS_CONTEXT_2398.md
```

### Test 2: Verify Context is Readable
```bash
wc -l ~/.cache/team_bus/TEAM_BUS_CONTEXT_2398.md
# Should output: 5000+ lines (large file with 284 comments)

head -20 ~/.cache/team_bus/TEAM_BUS_CONTEXT_2398.md
# Should show markdown header and issue description
```

### Test 3: Verify Searchability
```bash
grep -c "CC:" ~/.cache/team_bus/TEAM_BUS_CONTEXT_2398.md
# Should output: number > 10 (CC has posted multiple times)

grep -i "blocker" ~/.cache/team_bus/TEAM_BUS_CONTEXT_2398.md | head -3
# Should show relevant comments about blockers
```

### Test 4: Verify GitHub CLI Access
```bash
gh issue view 2398 -R A-iCan/AiCan_2.0 --json number
# Should output: {"number": 2398}
```

---

## Safeguards Summary Table

| Guard | Type | Location | Frequency | Purpose |
|-------|------|----------|-----------|---------|
| GitHub CLI | Verification | System `gh` command | Per session | Real-time access |
| Context Export Script | Automation | `.claude/scripts/` | Per session | Local markdown cache |
| Availability Guard | Prevention | `.claude/hooks/` | At preflight start | Verify context before proceeding |
| Documentation | Training | `DevAge/docs/` | Reference | How to access context |
| Cached Context | Artifact | `~/.cache/team_bus/` | After export | Offline accessibility |

---

## Common Issues & Solutions

### Issue 1: "gh: command not found"
**Solution:** `brew install gh`

### Issue 2: "Not authenticated to GitHub"
**Solution:** `gh auth login`

### Issue 3: "Cannot access Team Bus Issue #2398"
**Solution:**
1. Check authentication: `gh auth status`
2. Check repo access: `gh repo view A-iCan/AiCan_2.0`
3. Use web browser fallback: https://github.com/A-iCan/AiCan_2.0/issues/2398

### Issue 4: Context cache is stale
**Solution:** `bash ~/.claude/scripts/export_team_bus_context.sh` (re-export)

### Issue 5: "jq: command not found"
**Solution:** `brew install jq` (needed by export script)

---

## Recurring Prevention Protocol

**To prevent this issue from happening again:**

1. **Before each preflight session:**
   - Run the availability guard script
   - Verify context export completes successfully
   - Confirm comment count matches expected range

2. **At start of each work day:**
   - Re-export Team Bus context (ensures freshness)
   - Archive previous day's context if needed
   - Post status update to Team Bus with context checksum

3. **When starting a new preflight:**
   - Always verify prerequisites before Phase 1
   - Do NOT skip context verification
   - If context unavailable → Escalate instead of proceeding

4. **Monthly maintenance:**
   - Review cache directory size
   - Archive old Team Bus issues
   - Update documentation as SOP evolves

---

## References

- **Main Guard Script:** `.claude/hooks/team_bus_availability_guard.sh`
- **Export Script:** `.claude/scripts/export_team_bus_context.sh`
- **Context Guide:** `DevAge/docs/TEAM_BUS_CONTEXT_README.md`
- **Preflight Protocol:** `.claude/commands/bus.md`
- **SOP v25.2:** Anti-Hallucination Protocol § 0.0

---

## Sign-Off

**Safeguards Status:** ✅ IMPLEMENTED AND TESTED

**Guard Layers:** 3 (CLI direct, cache export, web fallback)

**Documentation:** 2 comprehensive guides + inline comments

**Testing:** All scripts verified and working

**Ready for:** Next preflight session with guaranteed Team Bus context access

---

🤖 **Generated by:** Claude Code (CC)
**Date:** 2025-11-20
**Authority:** SOP v25.2 § 0 Anti-Hallucination + Prevention Protocol
