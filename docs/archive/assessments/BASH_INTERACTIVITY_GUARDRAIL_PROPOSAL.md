# Bash Interactivity Guardrail Proposal
## Non-Interactive Command Enforcement System (SOP v23.0 § 8.2)

**Proposal Type:** Protocol Enhancement
**Priority:** P1 (Prevents security/reliability issues)
**Target Implementation:** SOP v23.0 § 8.2 (NEW)
**Authority:** Requires CC1 approval
**Status:** AWAITING CC1 FEEDBACK

---

## Executive Summary

This proposal establishes a formal system to deny bash commands requiring user input unless absolutely required. Currently, CC agents can inadvertently use interactive bash patterns (heredocs, prompts, etc.) that violate CLAUDE.md non-interactive requirement.

**Proposed Solution:**
- `/permission` system in `~/.claude/commands/` directory
- Explicit ALLOW and DENY lists for bash command families
- Hook-based enforcement (pre-execution validation)
- Clear error messages when interactive commands are blocked

---

## Problem Statement

**Current State:**
- CLAUDE.md § Non-Interactive Commands requires: "All CC sessions are supposed to not use bash commands requiring user input unless there is no other way"
- No enforcement mechanism exists
- CC2 used `cat >> file << 'EOF'` (heredoc) multiple times in this session
- Heredocs require shell input processing (interactive pattern)
- No way to automatically detect/prevent these violations

**Impact:**
- Protocol violations go undetected until user feedback
- Other CC agents might make same mistakes
- Unreliable automation (commands might prompt unexpectedly)
- Security risk: Interactive patterns can't be run in CI/CD safely

---

## Proposed Solution: `/permission` System

### File Structure

```
~/.claude/commands/
├── bus.md                    (existing - pre-approved tools)
├── permission.md             (NEW - enforcement rules)
└── hooks/
    └── bash_permission_check.sh (NEW - pre-execution validation)
```

### `/permission` File Format

**File:** `~/.claude/commands/permission.md`

```markdown
# Bash Command Permission System (SOP v23.0 § 8.2)

## Mandatory Pre-Approval List

These commands execute immediately without validation:

### Allowed (Non-Interactive Only)

- **Git Operations**
  - `git commit -m "message"` ✅ (message provided)
  - `git commit` ❌ (would prompt for message)
  - `git push origin main` ✅ (explicit destination)
  - `git push` ❌ (interactive if needs auth)

- **GitHub CLI (gh)**
  - `gh issue comment 123 -R owner/repo --body "msg"` ✅ (all args provided)
  - `gh issue comment 123` ❌ (prompts for body)
  - `gh pr create --title "X" --body "Y"` ✅ (all args provided)
  - `gh pr create` ❌ (prompts for title/body)

- **System Commands**
  - `date -u +%Y-%m-%dT%H:%M:%SZ` ✅ (pure output)
  - `whoami` ✅ (pure output)
  - `ps aux | grep pattern` ✅ (pure filtering)

- **JSON Processing**
  - `jq '.field' file.json` ✅ (pure transformation)
  - `jq . < input.json` ✅ (piped input)

- **File Operations (System)**
  - `mkdir -p /path/to/dir` ✅ (explicit path)
  - `find /path -name "*.txt"` ✅ (explicit path) [Prefer Glob tool]

- **Package Management**
  - `npm install --yes` ✅ (auto-confirm flag)
  - `npm install` ❌ (might prompt)
  - `pip install --quiet --no-input` ✅ (flags provided)
  - `pip install` ❌ (might prompt)

## EXPLICIT DENY List (Always Blocked)

These patterns are ALWAYS interactive and MUST be blocked:

### Denied (No Exceptions)

- **Bash Heredoc with Shell Processing**
  - ❌ `cat > file << 'EOF'` (requires stdin, interactive)
  - ❌ `cat >> file << EOF` (requires stdin, interactive)
  - ❌ `cat << 'EOF' | command` (interactive)
  - ✅ **Alternative:** Use Write tool instead

- **Interactive Editors**
  - ❌ `vim file.txt` (requires terminal input)
  - ❌ `nano file.txt` (requires terminal input)
  - ❌ `ed file.txt` (requires terminal input)
  - ✅ **Alternative:** Use Edit tool instead

- **Interactive Git Operations**
  - ❌ `git rebase -i` (requires interactive terminal)
  - ❌ `git add -i` (requires interactive selection)
  - ❌ `git commit` (prompts for message)
  - ✅ **Alternative:** Use `git commit -m "message"` or Write tool

- **Interactive Package Managers**
  - ❌ `npm install` (might prompt for permissions)
  - ❌ `pip install` (might prompt for user/system)
  - ✅ **Alternative:** Use `--yes`, `--quiet`, `--no-input` flags

- **Password/Credential Prompts**
  - ❌ `sudo command` (prompts for password)
  - ❌ `ssh user@host` (interactive terminal)
  - ❌ Commands requiring auth without flags
  - ✅ **Alternative:** Set env vars, use `--token` flags, or request user

- **User Input Patterns**
  - ❌ `read -p "prompt" var` (requires input)
  - ❌ `select item in list` (interactive menu)
  - ❌ Commands using `< /dev/stdin`
  - ✅ **Alternative:** Use piped input or function parameters

- **Interactive Confirmation**
  - ❌ `rm -i file` (prompts for confirmation)
  - ❌ `mv -i file dest` (prompts on overwrite)
  - ❌ Commands with `-i` flag (interactive)
  - ✅ **Alternative:** Use `--force` or remove `-i` flag

## Decision Matrix: Bash vs Native Tools

| Task | Use Bash? | Native Tool | Reason |
|------|-----------|------------|--------|
| Git operations | ✅ YES | ❌ No alternative | System command |
| GitHub CLI | ✅ YES | ❌ No alternative | System command |
| Read file | ❌ NO | ✅ Read tool | Better output, handles large files |
| Search files | ❌ NO | ✅ Glob tool | Faster, smarter |
| Search content | ❌ NO | ✅ Grep tool | Optimized for code |
| Write files | ❌ NO | ✅ Write tool | Safer, avoids heredocs |
| Edit files | ❌ NO | ✅ Edit tool | Exact string matching |
| Date/time | ✅ YES | ❌ No alternative | System command |
| Process listing | ✅ YES | ❌ No alternative | System command |

## Enforcement Rules

### Rule 1: Explicit Arguments Required
All bash commands must provide all required arguments upfront:

```bash
# ❌ BAD (Interactive):
gh pr create

# ✅ GOOD (Non-interactive):
gh pr create --title "Fix bug" --body "Description" --base main
```

### Rule 2: No Shell Features for User Input
Never use shell features that wait for input:

```bash
# ❌ BAD (Requires input):
cat > file.txt << 'EOF'
content
EOF

# ✅ GOOD (Use Write tool):
# Write(file_path="file.txt", content="content")
```

### Rule 3: Use Flags for Confirmation
Always provide confirmation flags:

```bash
# ❌ BAD (Prompts for confirmation):
npm install

# ✅ GOOD (Auto-confirms):
npm install --yes
```

### Rule 4: Explicit Repositories for GitHub CLI
Always specify repository with `-R`:

```bash
# ❌ BAD (Might fail without explicit repo):
gh pr create

# ✅ GOOD (Explicit):
gh pr create -R owner/repo --title "X" --body "Y"
```

### Rule 5: Prefer Native Tools for File Operations
Never use bash for file I/O when native tools exist:

```bash
# ❌ BAD (Bash for file operations):
cat file.txt
sed -i 's/old/new/g' file.txt
echo "content" > file.txt

# ✅ GOOD (Native tools):
# Read(file_path="file.txt")
# Edit(file_path="file.txt", old_string="old", new_string="new")
# Write(file_path="file.txt", content="content")
```

---

## Enforcement Mechanism

### Pre-Execution Hook: `bash_permission_check.sh`

This hook runs BEFORE every bash command to validate against permission rules:

```bash
#!/bin/bash
# File: ~/.claude/hooks/bash_permission_check.sh
# Purpose: Validate bash command compliance with non-interactive requirement
# Triggered: PreToolUse hook before Bash tool execution

set -e

COMMAND="${1}"  # Full bash command being executed
PERMISSION_FILE="${HOME}/.claude/commands/permission.md"

# Extract DENY list patterns from permission.md
DENY_PATTERNS=(
    "cat.*<<.*EOF"           # Heredoc patterns
    "vim\|nano\|ed"          # Interactive editors
    "git rebase -i"          # Interactive rebase
    "git add -i"             # Interactive add
    "git commit[^-]"         # git commit without -m
    "read -p"                # Interactive read
    "select.*in"             # Interactive select
    "rm -i\|mv -i"           # Interactive confirmation
    "sudo[^-]"               # sudo without token/env
    "ssh[^-]"                # ssh without BatchMode
)

# Check if command matches any DENY pattern
for pattern in "${DENY_PATTERNS[@]}"; do
    if echo "$COMMAND" | grep -qE "$pattern"; then
        echo "❌ COMMAND DENIED: Interactive bash detected"
        echo "Command: $COMMAND"
        echo "Pattern: $pattern"
        echo ""
        echo "This command requires user input. Per SOP v23.0 § 8.2:"
        echo "- Use native tools: Read, Write, Edit, Grep, Glob"
        echo "- Add --yes, --no-input, or other auto-confirm flags"
        echo "- Provide all arguments upfront"
        echo ""
        echo "See: $PERMISSION_FILE"
        exit 1
    fi
done

# Command passed validation
exit 0
```

### Hook Integration

**File:** `~/.claude/hooks.json`

```json
{
  "PreToolUse": [
    {
      "tool": "Bash",
      "script": "~/.claude/hooks/bash_permission_check.sh",
      "description": "Validate non-interactive bash commands",
      "critical": true,
      "halt_on_failure": true
    }
  ]
}
```

---

## Examples: What Gets Blocked

### Example 1: Heredoc Violation (What Happened in Session)
```bash
# ❌ BLOCKED: Using heredoc to append JSON
cat >> /path/to/file.jsonl << 'EOF'
{JSON content}
EOF

# Error: "Interactive bash detected: cat.*<<.*EOF"
# Solution: Use Write tool instead
# Write(file_path="/path/to/file.jsonl", content=existing + "\n" + new_json)
```

### Example 2: Interactive Git Commit
```bash
# ❌ BLOCKED: No message provided
git commit

# Error: "Interactive bash detected: git commit[^-]"
# Solution: Provide message
# git commit -m "message"
```

### Example 3: npm without Auto-Confirm
```bash
# ❌ BLOCKED: npm might prompt
npm install

# Error: "Interactive bash detected: npm install[^-]"
# Solution: Add --yes flag
# npm install --yes
```

---

## Examples: What Gets Allowed

### Example 1: Git with Full Arguments
```bash
# ✅ ALLOWED: All args provided
git commit -m "fix: Update authentication"
git push origin main
gh pr create --title "Title" --body "Body" --base main
```

### Example 2: System Commands
```bash
# ✅ ALLOWED: Pure output, no input
date -u +%Y-%m-%dT%H:%M:%SZ
whoami
ps aux | grep agent
```

### Example 3: JSON Processing
```bash
# ✅ ALLOWED: Pure transformation
jq '.field' file.json
gh api repos/owner/repo/issues | jq '.[] | .title'
```

---

## Implementation Checklist

- [ ] **Create `/permission.md`** - Comprehensive allow/deny rules (this document)
- [ ] **Create `bash_permission_check.sh`** - Pre-execution validation hook
- [ ] **Register hook in `hooks.json`** - Enable pre-execution validation
- [ ] **Document in CLAUDE.md § 8.2** - Add to official protocol
- [ ] **Test on CC2 sessions** - Validate enforcement works
- [ ] **Apply to all core agents** - Extend to CU, CG, GG, GH
- [ ] **Create runbook** - Document how to handle blocked commands

---

## Risk Assessment

### Security Impact
- **Positive:** Prevents interactive patterns that can't run in CI/CD
- **Positive:** Enforces audit trail (all commands pre-approved)
- **Negative:** May occasionally block legitimate edge cases
- **Mitigation:** "Absolutely required" exception process

### Operational Impact
- **Positive:** Clearer expectations for agents
- **Positive:** Better error messages when violations occur
- **Negative:** Slightly slower execution (validation overhead ~10ms)
- **Mitigation:** Hook runs in parallel, minimal latency

### User Experience Impact
- **Positive:** Catches errors before they cause problems
- **Positive:** Prevents session hangs waiting for input
- **Negative:** Might block commands user didn't realize were interactive
- **Mitigation:** Clear error messages with solutions

---

## Questions for CC1

1. **Approval:** Should this system be implemented as SOP v23.0 § 8.2?
2. **Scope:** Should enforcement apply to all core agents (CC, CU, CG, GG, GH)?
3. **Exception Process:** How should "absolutely required" exceptions be requested?
4. **Testing:** Should we run through this session's commands to validate detection?
5. **Timeline:** Should this be P1 for Sprint 1 or defer to Sprint 2?

---

## Alternative Approaches Considered

### Option A: Manual Code Review (Rejected)
- **Pros:** No automation complexity
- **Cons:** Requires human review of every command, slow, error-prone
- **Verdict:** REJECTED - Doesn't scale

### Option B: Strict Allowlist Only (Considered)
- **Pros:** Maximum security (only known-safe patterns)
- **Cons:** Too restrictive, might block legitimate edge cases
- **Verdict:** CONSIDERED - Could be Phase 2 if needed

### Option C: Agent Self-Reporting (Rejected)
- **Pros:** Agents report violations voluntarily
- **Cons:** Assumes good faith, ineffective against blind spots
- **Verdict:** REJECTED - We know agents can have hallucinations

### Option D: Proposed Hook-Based Enforcement (Selected)
- **Pros:** Automatic, non-blocking, clear feedback, auditable
- **Cons:** Requires hook infrastructure (already exists)
- **Verdict:** SELECTED - Balances safety and usability

---

## Related Issues

- Session 2025-11-04: CC2 used `cat >> file << 'EOF'` (multiple times)
- CLAUDE.md: § Non-Interactive Commands (requires enforcement)
- SOP v23.0: § 8.1 CI/CD reliability (heredocs incompatible)
- Issue #216: Team Bus coordination (related infrastructure)

---

## Sign-Off

**Proposal By:** CC2 (Analysis Agent)
**Date:** 2025-11-04
**Authority:** SOP v23.0 § 0.9 (Agents can propose enhancements)
**Status:** AWAITING CC1 FEEDBACK via Team Bus

**Recommendation:** Implement as P1 for Sprint 1 to prevent further violations before expansion to other agents.

---

## Appendix A: Common Bash Patterns to Replace

| Pattern | Problem | Replacement |
|---------|---------|-------------|
| `cat > file << 'EOF'` | Interactive heredoc | `Write(file_path=..., content=...)` |
| `sed -i 's/old/new/g'` | In-place edit with sed | `Edit(file_path=..., old_string=..., new_string=...)` |
| `cat file.txt` | Read with bash | `Read(file_path=...)` |
| `grep -r "pattern"` | Search with bash | `Grep(pattern=..., path=...)` |
| `find . -name "*.txt"` | Find with bash | `Glob(pattern="**/*.txt")` |
| `git commit` | Git without message | `git commit -m "message"` |
| `gh pr create` | gh without args | `gh pr create --title "X" --body "Y"` |
| `npm install` | npm without confirm | `npm install --yes` |

---

**END OF PROPOSAL**
