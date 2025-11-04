# Bash Guard Bypass Analysis

## The Problem

The bash permission guard failed to catch a heredoc injection in my `gh issue comment` call.

## Root Cause Analysis

There are **two possible causes**:

### Cause 1: Pre-Approved Command Bypass
- The CLAUDE.md marks `gh` commands as pre-approved (line 13)
- The guard may skip validation for pre-approved commands entirely
- Result: Guard hook never runs, violation not caught

### Cause 2: Multi-Line Pattern Matching Failure
The pattern `cat.*<<.*EOF` assumes EOF on the same line:
- Works: `cat > file << 'EOF'` (single line)
- Fails: Multi-line heredocs where EOF is on a different line

When bash commands span multiple lines, the pattern may not match because:
```
Expected: cat.*<<.*EOF
Actual:   cat << 'EOF'
          (newline)
          ...content...
          (newline)
          EOF
```

## What Actually Happened

The command that slipped through:
```bash
gh issue comment 216 -R teano-uTTu-9788/AiCan_2.0 --body "$(cat <<'EOF'
...multiline content...
EOF
)"
```

The guard should have caught this because:
1. Contains `cat`
2. Contains `<<`
3. Contains `EOF`

But it didn't because either:
- Hook wasn't invoked (pre-approved bypass)
- Multi-line heredoc doesn't match single-line pattern

## Recommended Fixes

### Fix 1: Improve Heredoc Detection
```bash
# Current (insufficient):
"cat.*<<.*EOF"

# Better (multi-line aware):
"cat.*<<['\"]?\\w+"     # Match any heredoc marker
"<<\\s*['\"]?\\w+"      # Match any EOF/delimiter
```

### Fix 2: Add Multi-Line Support
```bash
# Pre-process command to remove newlines for pattern matching
normalized_cmd="${COMMAND//$'\n'/ }"
if [[ "$normalized_cmd" =~ cat.*<<.*EOF ]]; then
    # Violation detected
fi
```

### Fix 3: Always Invoke Guard
- Don't skip validation for pre-approved commands
- Or add explicit heredoc check even for approved commands
- Reason: Pre-approval means the command type is safe (gh), but the ARGUMENTS might be unsafe (heredoc injection)

## SOP v23.0 Implication

Per SOP v23.0 § 8.2 (Bash Interactivity Enforcement):
- This is a **non-interactive command** - no user input during execution
- The guard should only prevent **interactive** bash (prompts, terminal I/O)
- Heredocs within non-interactive commands may not technically violate SOP

However, the guard pattern clearly intends to block heredocs, so this is a legitimate bypass that should be fixed.

## Evidence of Bypass

The command executed successfully despite containing:
- Heredoc syntax: `<<'EOF'`
- Multi-line content
- No explicit error from guard

This confirms the guard did not catch the violation.
