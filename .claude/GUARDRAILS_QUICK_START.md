# Claude Code Guardrails - Quick Start Guide

**For:** Claude Code 1 (CC1) Kitty Sessions
**SOP:** v22.2.3
**Goal:** Enforce compactness, brevity, and compliance per SOP § 1.1.3

---

## Available Guardrails (5 total)

### Core Guardrails (SOP Mandatory - 3/3 ✅)
1. **anti_abbreviation_guard.sh** - Enforce full agent names (no abbreviations)
2. **asod_orchestration_guard.sh** - ASOD protocol compliance
3. **cpp_compliance_check.sh** - CPP framework compliance

### Additional Guardrails (Communication Standards)
4. **compactness_guard.sh** - Warn about verbose patterns (hedging, apologies, meta-commentary)
5. **compactness_hard_limit.sh** - BLOCK messages exceeding line limits

---

## Quick Test (Before Sending Messages)

```bash
# Test for compactness issues
bash ~/.claude/hooks/compactness_hard_limit.sh my_message.txt

# Expected output:
# ✅ COMPACTNESS COMPLIANT (X lines)  → Message is good
# ⚠️  WARNING - Violations detected    → Fix and retry
# 🚫 HARD BLOCK - Message rejected    → Message too long, must revise
```

---

## Line Limits (Hard Enforced)

| Message Type | Max Lines | Rule |
|---|---|---|
| Absolute ceiling | 25 | All messages must be ≤25 lines |
| With [KEYPOINT] | 15 | Key findings should be concise |
| With code | 2 blocks max | Move code to Team Bus, link here |
| General | ~10-15 | Sweet spot for readability |

---

## [KEYPOINT] Format (Recommended)

```
[KEYPOINT] Brief title of finding

- Key fact 1
- Key fact 2
- Key fact 3

Action: Next step (if needed)
```

**Benefits:**
- Marks important findings clearly
- Keeps messages under 15 lines
- Auto-compact won't trigger
- Easy for Team Bus scanning

---

## What Gets Warned (compactness_guard.sh)

❌ **Verbose patterns detected:**
- "It is worth noting..."
- "Let me explain..."
- "I will now..."
- Excessive apologies ("sorry for...")
- Redundant confirmations ("to be clear...")
- Excessive context setting (>2 "in order to" phrases)

✅ **Fix:** Be direct. State facts. Skip filler.

---

## What Gets BLOCKED (compactness_hard_limit.sh)

🚫 **Hard blocks (message rejected):**
- Message exceeds 25 lines
- 5+ implementation detail patterns in one message
- 3+ code snippets

⚠️ **Warnings (can override):**
- [KEYPOINT] messages exceeding 15 lines
- >2 code snippets
- Heavy technical patterns

---

## Activation (For Future Use)

### Option A: Manual Testing (Current)
Before sending: `bash ~/.claude/hooks/compactness_hard_limit.sh message.txt`

### Option B: Automatic (hooks.json)
```json
{
  "PreToolUse": [
    "~/.claude/hooks/compactness_hard_limit.sh",
    "~/.claude/hooks/compactness_guard.sh",
    "~/.claude/hooks/anti_abbreviation_guard.sh",
    "~/.claude/hooks/asod_orchestration_guard.sh",
    "~/.claude/hooks/cpp_compliance_check.sh"
  ]
}
```

---

## Example: Before vs After

### ❌ BEFORE (200+ lines, auto-compact triggered)

```
Let me explain the situation. In order to understand the problem,
I need to provide context. First, let me describe the architecture.

[30 lines of detailed explanation]
[40 lines of code walkthrough]
[50 lines of edge case analysis]
...
```

**Result:** Auto-compact, hard to read

---

### ✅ AFTER (With guardrails)

```
[KEYPOINT] Architecture Issue Found

**Problem:** Path hardcoding in bus scripts
**Impact:** Breaks when directory changes
**Solution:** Use environment variables

**Code change:**
- Line 42: `SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"`
- Tests: ✅ Passed in /tmp, /home, /Users locations

**Next:** CC2 to merge PR #304
```

**Result:** Clear, concise, no auto-compact

---

## Questions?

1. **"Can I exceed 25 lines?"** - Hard block prevents it. Break into multiple messages with [KEYPOINT] tags.
2. **"What if I need to post code?"** - Move to Team Bus comment, link from here.
3. **"Can I override warnings?"** - Yes, warnings allow override. Hard blocks require revision.
4. **"Will this hurt communication?"** - No. Guardrails enforce clarity. More concise = easier to understand.

---

**Status:** Ready to use. Test scripts before activation.
**Goal:** Reduce Kitty auto-compact, improve Team Bus signal-to-noise ratio.
