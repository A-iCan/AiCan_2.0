# GUARDRAILS AUTO-ENFORCEMENT DESIGN
## Architecture for Automatic Guard Execution (All Claude Code Sessions)

**Document:** Guardrails Auto-Enforcement Architecture
**Timestamp:** 2025-11-04T09:05:18Z
**SOP:** v22.2.3
**Scope:** ALL Claude Code sessions (CC1, CC2, CC-N)
**Requirement:** Automatic blocking of violations without manual invocation

---

## CURRENT STATE (BROKEN)

```
User Input → Claude Code CLI → Bash Tool → Execute Command
                                              ↓
                            hooks.json lists PreToolUse hooks
                            BUT CLI doesn't call them
                            ↓
                            Hooks are INERT (never execute)
```

**Result:** Guardrails exist but don't enforce anything.

---

## DESIGN SOLUTION: Three-Layer Auto-Enforcement

### Layer 1: Command Interception (Highest Priority)

**Concept:** Intercept ALL bash commands BEFORE CLI executes them

**Entry Point:** Environment variable hook in Claude Code CLI startup

```bash
# Location: ~/.claude/pre_command_hook.sh
# Trigger: Before ANY bash command execution
# Scope: System-wide for all Claude Code sessions

#!/usr/bin/env bash

# This script runs BEFORE Claude Code CLI executes any bash command
# Captures the command, tests it against guardrails, blocks if needed

COMMAND="$1"

# Layer 1: Anti-Abbreviation Check
echo "$COMMAND" | ~/.claude/hooks/anti_abbreviation_guard.sh || {
    echo "❌ BLOCKED: Abbreviation violation detected"
    exit 1
}

# Layer 2: Permission Check
~/.claude/hooks/bash_permission_check.sh "$COMMAND" || {
    echo "❌ BLOCKED: Prohibited command"
    exit 1
}

# Layer 3: Compactness Check (for output-generating commands)
if [[ "$COMMAND" =~ gh\ issue\ comment|gh\ pr\ comment ]]; then
    # Extract body content
    BODY=$(echo "$COMMAND" | grep -oP "(?<=--body\s['\"])[^'\"]*")
    echo "$BODY" | ~/.claude/hooks/compactness_guard.sh || {
        echo "❌ BLOCKED: Output exceeds compactness limits"
        exit 1
    }
fi

# All checks passed - proceed with execution
exec bash -c "$COMMAND"
```

**Integration Point:**
```bash
# Add to ~/.bashrc or Claude Code startup
export BASH_ENV="~/.claude/pre_command_hook.sh"
# OR configure Claude Code CLI to set this before invoking bash
```

**Pros:**
- Catches ALL commands before execution
- Works for all sessions automatically
- No manual invocation needed

**Cons:**
- Requires Claude Code CLI integration
- May have performance impact
- Needs careful command parsing

---

### Layer 2: Bash Wrapper Functions (Fallback)

**Concept:** Override bash builtins and common commands with wrapper functions

**Entry Point:** ~/.bashrc or environment initialization

```bash
# Location: ~/.claude/safe_bash_functions.sh
# Trigger: On shell initialization
# Scope: All interactive bash sessions

# Override 'gh' command with safe wrapper
gh() {
    # Check for Team Bus posts specifically
    if [[ "$1" == "issue" ]] && [[ "$2" == "comment" ]] && [[ "$3" == "216" ]]; then

        # Extract body content
        local body=""
        for arg in "$@"; do
            if [[ "$prev_arg" == "--body" ]] || [[ "$prev_arg" == "--repo" ]]; then
                body="$arg"
                break
            fi
            prev_arg="$arg"
        done

        # Run guardrails on body
        if [[ -n "$body" ]]; then
            echo "$body" | ~/.claude/hooks/anti_abbreviation_guard.sh || {
                echo "❌ BLOCKED: Post contains abbreviations"
                return 1
            }
            echo "$body" | ~/.claude/hooks/compactness_guard.sh || {
                echo "❌ BLOCKED: Post exceeds length limits"
                return 1
            }
        fi
    fi

    # If checks pass, execute original gh command
    command gh "$@"
}

# Override 'bash' command
bash() {
    # Run permission check on script
    ~/.claude/hooks/bash_permission_check.sh "${1:-}" || {
        echo "❌ BLOCKED: Script violates policies"
        return 1
    }
    command bash "$@"
}

# Source this in ~/.bashrc
source ~/.claude/safe_bash_functions.sh
```

**Pros:**
- Works without Claude Code CLI changes
- Can target specific commands (gh, bash, npm, etc.)
- Per-session configuration possible

**Cons:**
- Only works for interactive shells
- Doesn't catch direct tool invocations
- Requires ~/.bashrc configuration

---

### Layer 3: Git Pre-Commit Hook (Secondary)

**Concept:** Use git hooks to catch violations before commits

**Entry Point:** .git/hooks/pre-commit

```bash
#!/bin/bash
# Location: .git/hooks/pre-commit (project root)
# Trigger: Before git commit
# Scope: Catches code+message violations

# Check commit message for abbreviations
COMMIT_MSG=$(git diff --cached --name-only | xargs git show | head -100)
echo "$COMMIT_MSG" | ~/.claude/hooks/anti_abbreviation_guard.sh || {
    echo "❌ BLOCKED: Commit message contains abbreviations"
    exit 1
}

# Check file changes for violations
CHANGED_FILES=$(git diff --cached --name-only)
for file in $CHANGED_FILES; do
    git show ":$file" | ~/.claude/hooks/compactness_guard.sh || {
        echo "❌ BLOCKED: File exceeds compactness limits"
        exit 1
    }
done

exit 0
```

**Pros:**
- Catches violations before they're committed
- Works for all developers
- Enforces project-wide standards

**Cons:**
- Only for commits, not real-time
- Doesn't catch Team Bus posts (not git commits)
- Can be bypassed with --no-verify

---

## RECOMMENDED ARCHITECTURE: Layered Defense

**Combine all three layers for maximum coverage:**

```
┌─────────────────────────────────────────┐
│   Claude Code CLI Input                 │
└────────────────┬────────────────────────┘
                 │
        ┌────────▼────────┐
        │ Layer 1:        │
        │ Pre-Command     │
        │ Interception    │ ← BLOCKS violations before execution
        │ (CLI-level)     │
        └────────┬────────┘
                 │
        ┌────────▼────────┐
        │ Layer 2:        │
        │ Bash Wrappers   │
        │ (session-level) │ ← BLOCKS if Layer 1 not available
        └────────┬────────┘
                 │
        ┌────────▼────────┐
        │ Layer 3:        │
        │ Git Hooks       │
        │ (commit-level)  │ ← CATCHES if layers 1+2 bypassed
        └────────┬────────┘
                 │
        ┌────────▼────────┐
        │ Command         │
        │ Executes        │
        │ (or blocked)    │
        └─────────────────┘
```

---

## IMPLEMENTATION PHASES

### Phase 1: Wrapper Functions (IMMEDIATE)
- Create ~/.claude/safe_bash_functions.sh
- Source in ~/.bashrc
- Covers Layer 2 (session-level)
- Works today, no CLI changes needed

### Phase 2: Pre-Command Hook (MEDIUM)
- Design pre_command_hook.sh
- Add to Claude Code CLI initialization
- Covers Layer 1 (CLI-level)
- Requires Claude Code CLI integration

### Phase 3: Git Hooks (NEAR-TERM)
- Install .git/hooks/pre-commit
- Deploy to all projects
- Covers Layer 3 (commit-level)
- Catches late-stage violations

### Phase 4: Custom Bash Interceptor (ADVANCED)
- Create ~/.claude/bash_interceptor.sh
- Uses process monitoring to catch commands
- Covers commands executed outside Claude Code
- Highest coverage but highest complexity

---

## KEY DESIGN DECISIONS

### Decision 1: Where to Intercept?
**Options:**
- A) Claude Code CLI startup (requires CLI changes)
- B) ~/.bashrc wrapper functions (no CLI changes)
- C) Git pre-commit hooks (catches late violations)
- D) Process monitor (covers everything)

**Recommendation:** Start with B (wrappers), add A (CLI) when available

### Decision 2: What to Check?
**Core checks (mandatory):**
- ✅ Anti-abbreviation (CC1, CC2, agent names)
- ✅ Permission checking (prohibited commands)
- ✅ Compactness (output line limits)

**Secondary checks (should implement):**
- Claim verification (metrics pre-posting)
- CPP protocol compliance
- ASOD orchestration

### Decision 3: Enforcement Level?
**Options:**
- A) HARD BLOCK (exit 1, fail command) ← RECOMMENDED
- B) WARN ONLY (log violation, allow execution)
- C) PROMPT (ask user, allow override)

**Recommendation:** HARD BLOCK for all guards per SOP v22.2.3

### Decision 4: Scope - Which Commands?
**All commands:**
- ✅ gh issue comment, gh pr comment (Team Bus posts)
- ✅ git commit (check messages)
- ✅ bash/python/node (check scripts)
- ✅ npm install (check safety)

**Recommendation:** All commands via Layer 1 interception when available

---

## SUCCESS CRITERIA

**Auto-enforcement is WORKING when:**

1. ✅ User posts to Team Bus with abbreviation → BLOCKED automatically
2. ✅ User runs prohibited command (vim, curl) → BLOCKED automatically
3. ✅ User submits metric claim without verification → BLOCKED automatically
4. ✅ ALL Claude Code sessions enforce rules (CC1, CC2, CC-N)
5. ✅ No manual hook invocation required
6. ✅ No user action needed except fixing violation and retrying

**Example of Success:**
```bash
$ gh issue comment 216 --body "This is from CC1"
❌ BLOCKED: Communication standards violation
- 'CC/CC1/CC2' (use 'Claude Code'/'Claude Code 1')

$ gh issue comment 216 --body "This is from Claude Code 1"
✅ Post successful (comment #3484XXXXX)
```

---

## IMPLEMENTATION ROADMAP

**Week 1: Layer 2 (Wrappers)**
- [ ] Create ~/.claude/safe_bash_functions.sh
- [ ] Add gh wrapper for Team Bus safety
- [ ] Test with abbreviations (should block)
- [ ] Source in ~/.bashrc

**Week 2: Layer 3 (Git Hooks)**
- [ ] Create .git/hooks/pre-commit
- [ ] Test commit message checking
- [ ] Deploy to all projects
- [ ] Verify team adoption

**Week 3-4: Layer 1 (CLI Integration)**
- [ ] Design pre_command_hook.sh
- [ ] Propose Claude Code CLI integration
- [ ] Implement if approved
- [ ] Test with all command types

**Month 2: Layer 4 (Monitor)**
- [ ] Design process monitoring approach
- [ ] Implement if higher layers insufficient
- [ ] Performance testing
- [ ] Deployment

---

## RISKS & MITIGATIONS

**Risk 1: Performance Impact**
- Every command delayed by guard execution
- **Mitigation:** Cache results, optimize regex, profile

**Risk 2: False Positives**
- Guard blocks legitimate content (strings containing "CC1")
- **Mitigation:** Whitelist patterns, context-aware checks, user override

**Risk 3: Bypass Attempts**
- Users circumvent guards (run commands outside Claude Code)
- **Mitigation:** Layer 4 process monitoring, git hooks, team culture

**Risk 4: Maintenance Burden**
- Guardrails need updates as standards change
- **Mitigation:** Centralized policy in SOP, automated sync, version control

---

## OPEN QUESTIONS FOR CLARIFICATION

1. **Should guards run for ALL commands or just Team Bus/git?**
   - Current design: ALL commands (most secure)
   - Alternative: Team Bus + git only (lower overhead)

2. **What's the override mechanism if legitimate content matches pattern?**
   - Current design: Hard block, no override
   - Alternative: --force flag to bypass (less secure)

3. **Should enforcement be per-session or system-wide?**
   - Current design: System-wide (all sessions)
   - Alternative: Per-session config (more flexible)

4. **Which layer should be implemented first?**
   - Recommendation: Layer 2 (wrappers) - works today
   - Then Layer 3 (git) - medium effort
   - Then Layer 1 (CLI) - requires integration

---

## CONCLUSION

**Current State:** Guardrails registered but inert (not enforced)

**Design Solution:** Three-layer auto-enforcement architecture
- Layer 1: Pre-command interception (CLI-level)
- Layer 2: Bash wrappers (session-level)
- Layer 3: Git hooks (commit-level)

**Recommendation:** Implement Layer 2 immediately (wrappers), add Layer 1 when Claude Code CLI integration available.

**Timeline:** Layer 2 (ready now), Layer 3 (1-2 weeks), Layer 1 (2-4 weeks with CLI cooperation)

**Impact:** ALL Claude Code sessions automatically enforced, zero manual invocation needed.
