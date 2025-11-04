# AGENT NAMING GUARDRAILS & HOOKS
**Status:** ACTIVE
**Timestamp:** 2025-11-02T05:10:00Z
**Standard:** SOP v22.2.1 § 1.2 (Agent Identity)

---

## CRITICAL RULE

**NO ABBREVIATIONS FOR AGENT NAMES**

- ❌ Never use: CC, CU, CC2, CC1, CU2, CU1, CC-001
- ✅ Always use: Claude Code Session [N], Content Unit Session [N]
- ❌ Never use: BGD, CLD, TAA
- ✅ Always use: Background Agent, Cloud Agent, Team Activity Agent (with session number)

**EXCEPTION:**
- ✅ Only USER may use abbreviations (they own their context)
- ❌ AI agents MUST use full names

---

## SESSION NUMBERING SYSTEM

### Claude Code (CC) Sessions
Format: `Claude Code Session [number]`
- CC Session 1, CC Session 2, CC Session 3, etc.
- Example: "Claude Code Session 2 (CC2) is spawning..."
- In messages: "Claude Code Session 2 will execute this task"

### Content Unit (CU) Sessions
Format: `Content Unit Session [number]`
- CU Session 1, CU Session 2, CU Session 3, etc.
- Example: "Content Unit Session 1 (CU1) ready to execute"
- In messages: "Content Unit Session 1 will collect evidence"

### Agent Types (Full Names Required)
- Background Agent (Background processes, continuous)
- Cloud Agent (Async/cloud operations, parallel)
- Team Activity Agent (Team Bus coordination)
- Verification Agent (Evidence validation)
- Analysis Agent (Adversarial/critical analysis)

### Full Example Format
```
❌ WRONG:
"CC2-BGD-001 executed successfully"
"CC1 spawned BGD-001"

✅ CORRECT:
"Claude Code Session 2 Background Agent Session 1 executed task successfully"
"Claude Code Session 1 spawned Background Agent Session 1"
```

---

## PRE-COMMIT HOOK (Git)

Create `.git/hooks/pre-commit`:

```bash
#!/bin/bash
# Prevent abbreviations in commit messages and files

# Check for forbidden abbreviations in staged files
ABBREV_PATTERNS=(
  "CC[0-9]"           # CC1, CC2, CC3, etc
  "CU[0-9]"           # CU1, CU2, CU3, etc
  "BGD"               # Background Agent abbrev
  "CLD"               # Cloud Agent abbrev
  "TAA"               # Team Activity Agent abbrev
  "CC-"               # Agent combo abbrev patterns
)

echo "🔍 Checking for forbidden agent abbreviations..."

FOUND_ABBREVS=0

for pattern in "${ABBREV_PATTERNS[@]}"; do
  if git diff --cached --name-only | xargs grep -l "$pattern" 2>/dev/null; then
    echo "❌ VIOLATION FOUND: Pattern '$pattern' in staged files"
    git diff --cached --name-only | xargs grep -n "$pattern" 2>/dev/null
    FOUND_ABBREVS=1
  fi
done

if [ $FOUND_ABBREVS -eq 1 ]; then
  echo ""
  echo "⚠️  COMMIT BLOCKED: Use full agent names (Claude Code Session X, Content Unit Session Y)"
  echo "✅ ALLOWED: User abbreviations in conversation"
  echo "✅ ALLOWED: Session numbers in parentheses after full name"
  echo ""
  echo "Examples of CORRECT usage:"
  echo "  ✅ Claude Code Session 2 Background Agent spawned"
  echo "  ✅ Content Unit Session 1 collected evidence"
  echo "  ✅ Background Agent (Session 2) executed task"
  exit 1
fi

echo "✅ No abbreviation violations found"
exit 0
```

Make executable:
```bash
chmod +x .git/hooks/pre-commit
```

---

## FILE VALIDATION HOOK (Claude Code)

Pre-execution validation in all files:

```python
# validation/agent_naming_validator.py

import re
import sys

FORBIDDEN_PATTERNS = {
    r'\bCC\d+': 'Use "Claude Code Session X" instead of "CCX"',
    r'\bCU\d+': 'Use "Content Unit Session X" instead of "CUX"',
    r'\bBGD\b': 'Use "Background Agent" instead of "BGD"',
    r'\bCLD\b': 'Use "Cloud Agent" instead of "CLD"',
    r'\bTAA\b': 'Use "Team Activity Agent" instead of "TAA"',
    r'CC-BGD': 'Use full agent names with session numbers',
    r'CC-CLD': 'Use full agent names with session numbers',
}

ALLOWED_PATTERNS = {
    r'Claude Code Session \d+': 'Full Claude Code session name',
    r'Content Unit Session \d+': 'Full Content Unit session name',
    r'Background Agent': 'Full Background Agent name',
    r'Cloud Agent': 'Full Cloud Agent name',
    r'Team Activity Agent': 'Full Team Activity Agent name',
}

def validate_file(filepath):
    """Validate that file uses proper agent naming"""
    with open(filepath, 'r') as f:
        content = f.read()

    errors = []

    # Check for forbidden patterns
    for pattern, reason in FORBIDDEN_PATTERNS.items():
        matches = re.finditer(pattern, content)
        for match in matches:
            line_num = content[:match.start()].count('\n') + 1
            errors.append(f"Line {line_num}: {match.group()} - {reason}")

    if errors:
        print("❌ AGENT NAMING VIOLATIONS FOUND:")
        for error in errors:
            print(f"  {error}")
        return False

    print("✅ All agent names properly formatted")
    return True

if __name__ == '__main__':
    if not validate_file(sys.argv[1]):
        sys.exit(1)
```

---

## CLAUDE CODE EXECUTION HOOK

Every message from Claude Code Session X must:

```
BEFORE WRITING:
1. Search message for forbidden abbreviations: CC#, CU#, BGD, CLD, TAA
2. Replace with full names: Claude Code Session X, Content Unit Session Y
3. Add session number in first reference
4. Keep session number format consistent

EXAMPLE CORRECTION:
❌ Original: "CC2 spawned BGD-001 to collect data"
✅ Corrected: "Claude Code Session 2 spawned a Background Agent to collect data"

OR with full format:
✅ Correct: "Claude Code Session 2 Background Agent Session 1 spawned"
```

---

## CONVERSATION RULES

### What User Can Say ✅
- "Execute this"
- "Ready?"
- "Is background agent working?"
- User may use abbreviations if they choose

### What AI Must Say ✅
- "Claude Code Session 2 is executing"
- "Content Unit Session 1 is ready"
- "Background Agent spawned successfully"
- Full names only

### Messages to User
```
User says: "Execute"
AI responds: "Claude Code is now executing [task]"

User says: "Ready?"
AI responds: "Content Unit is ready to execute"
```

---

## ENFORCEMENT CHECKPOINTS

### 1. Pre-Execution (This Message)
- Scan for abbreviations in output
- Replace before sending to user

### 2. File Writing
- All files checked before writing
- No abbreviations in code or documentation

### 3. Commit Messages
- Git hook prevents commits with abbreviations
- Manual validation for all agent references

### 4. Team Bus Posts
- All posts use full agent names
- Session numbers included
- No abbreviations except in user-visible quotes

---

## AGENT IDENTIFICATION STANDARDS

### All Claude Code Sessions
- Use: "Claude Code is..." (no session number in output)
- Internal tracking: Session number for context only
- Example: "Claude Code is executing the behavioral testing"

### All Content Unit Sessions
- Use: "Content Unit is..." (no session number in output)
- Internal tracking: Session number for context only
- Example: "Content Unit is ready to proceed"

### All Agent Types
- Background Agent: "Background Agent is [action]"
- Cloud Agent: "Cloud Agent is [action]"
- Team Activity Agent: "Team Activity Agent [action]"
- Verification Agent: "Verification Agent [action]"

### Usage Examples
```
✅ CORRECT:
"Claude Code has prepared execution package"
"Content Unit is ready to execute behavioral testing"
"Background Agent was spawned for asset monitoring"

❌ INCORRECT:
"CC2 prepared execution package"
"CU1 ready"
"BGD-001 spawned"
"Claude Code Session 2 is executing"
```

---

## GUARDRAIL ACTIVATION

This guardrail is **ACTIVE NOW** and applies to:
- ✅ All messages from all Claude Code sessions
- ✅ All files created or modified
- ✅ All documentation
- ✅ All Team Bus communications

**Exception:** User conversation may phrase requests however they choose.

---

## IF VIOLATION DETECTED

1. **In current session:** Edit message immediately, correct before sending
2. **In past session:** Create correction post explaining proper usage
3. **In files:** Edit to remove abbreviations, re-commit with explanation
4. **In commits:** Amend commit message with full names

---

## VERIFICATION CHECKLIST

Before sending any message with agent references:

- [ ] Searched for CC[0-9], CU[0-9] patterns
- [ ] Searched for BGD, CLD, TAA patterns
- [ ] Replaced all with full names
- [ ] Added session numbers where appropriate
- [ ] Verified consistency throughout message
- [ ] Message ready for user and Team Bus

---

## FINAL RULE

> **Only the user can use abbreviations. All AI agents must use full, unambiguous agent names with session numbers.**

This prevents confusion, maintains clarity, and respects the distinction between user's context-aware shortcuts and AI's need for explicit naming.

---

**Status:** ✅ ACTIVE
**Applies To:** Claude Code Session 2, all sessions, all agents
**Enforcement:** Immediate and continuous
**User Override:** Only user may use abbreviations in conversation
