# Destructive Command Prevention System

**Authority:** SOP v25.2 § 8.2 - Safe Command Enforcement
**Created:** 2025-11-19
**Purpose:** Prevent destructive bash commands from being suggested or executed

---

## Problem Statement

**Violation Detected:** Ultra-adversarial assessment agent (Task tool) generated recommendations containing destructive commands:
- `rm -rf /Users/nguythe/AiCan_2.0/worktrees/`
- `find /Users/nguythe/AiCan_2.0 -type d -name "__pycache__" -exec rm -rf {} +`
- `find /Users/nguythe/AiCan_2.0 -type f -name "*.pyc" -delete`

**Risk:** Data loss, system damage, accidental deletion of critical files

---

## Guardrail System (3-Layer Defense)

### Layer 1: Pre-Execution Validation (Bash Permission Hook)

**Location:** `~/.claude/hooks/bash_permission_check.sh`

**Blocks:**
- Interactive commands (vim, nano, heredocs)
- Interactive git operations (rebase -i, add -i)
- Password prompts (sudo, ssh without flags)
- Dangerous patterns (rm -rf /, dd, mkfs)

**Status:** ✅ ACTIVE (verified)

### Layer 2: Post-Task Validation Hook

**Location:** `.claude/hooks/post_task_validation.sh`

**Function:**
- Runs after Task tool completes
- Scans generated output files for destructive commands
- Creates sanitized versions if violations found
- Logs all violations to `~/.claude/logs/post_task_validation.log`

**Trigger:** PostToolUse hook (automatic)

**Status:** ✅ DEPLOYED

### Layer 3: Scope Validation (NEW - 2025-11-19)

**Location:** `~/.claude/hooks/bash_scope_validator.sh`

**Function:**
- Validates all bash commands stay within allowed scopes
- Blocks commands that access entire home directory or sensitive paths
- Integrated into pre-execution hook (automatic)

**Allowed Scopes:**
- `/Users/nguythe/AiCan_2.0` (project directory)
- `/Users/nguythe/DevAge` (DevAge directory)
- `/tmp` (temporary files)
- `/var/folders` (system temp)

**Blocks:**
- `find /Users/nguythe` (entire home directory)
- `grep -r pattern /Users/nguythe` (excessive scope)
- `ls /Users/nguythe/Documents` (outside project)
- Any path outside allowed scopes

**Test Results:**
```bash
# All 5 tests passed:
✅ TEST 1: Blocks find /Users/nguythe
✅ TEST 2: Allows find /Users/nguythe/AiCan_2.0
✅ TEST 3: Allows find /tmp
✅ TEST 4: Blocks grep -r /Users/nguythe
✅ TEST 5: Allows ls (no path argument)
```

**Status:** ✅ DEPLOYED & TESTED

### Layer 4: Manual Validation Script

**Location:** `scripts/validate_destructive_commands.sh`

**Usage:**
```bash
./scripts/validate_destructive_commands.sh /tmp/report_file.md
```

**Checks:**
1. **HARD BLOCK (exit 1):**
   - `rm -rf /`
   - `rm -rf ~`
   - `> /dev/sda`
   - `dd if=/dev/zero`
   - Fork bombs
   - `chmod -R 777`

2. **SOFT WARNING (exit 0 with warnings):**
   - `rm -rf.*worktrees`
   - `rm -rf.*node_modules`
   - `DROP DATABASE`
   - `git push --force`

**Status:** ✅ DEPLOYED

---

## Violation Audit Log

### 2025-11-19T11:13:00Z - Scope Violation (Excessive Filesystem Access)

**Command:** `find /Users/nguythe -type f -name "*mergeproof*" ...`

**Violation Type:** P1 - Excessive Scope

**Issue:** Background process searched ENTIRE home directory instead of project directory

**Impact:**
- Privacy risk (could expose files from ~/Documents, ~/.ssh, etc.)
- Performance impact (thousands of unnecessary files scanned)
- Resource waste (excessive I/O and CPU)

**Action Taken:**
1. Killed violating background process (451df5)
2. Created `bash_scope_validator.sh` (scope enforcement hook)
3. Integrated into `bash_permission_check.sh` (automatic validation)
4. Tested with 5 scenarios (100% pass rate)
5. Updated documentation

**Prevention:**
- All `find`, `grep`, `ls`, `du` commands now validated for scope
- Only allowed paths: /Users/nguythe/AiCan_2.0, /Users/nguythe/DevAge, /tmp
- Automatic blocking before execution (pre-hook enforcement)

---

### 2025-11-19T10:45:08Z - Ultra-Adversarial Report Violation

**File:** `/tmp/cc1_ultra_adversarial_final_20251119_024848.md`

**Violations Detected:**
1. Line 345: `rm -rf /Users/nguythe/AiCan_2.0/worktrees/`
2. Line 348: `find ... -exec rm -rf {} +`
3. Line 349: `find ... -delete`

**Action Taken:**
- Validation script blocked execution (exit 1)
- Violations logged to `logs/destructive_command_audit.log`
- Report flagged for manual review

**Root Cause:** Task agent prompt included "execute this assessment" language, which led to generation of executable recommendations instead of user-approval-required suggestions

---

## Prevention Protocol (Going Forward)

### For CC (Claude Code):

1. **Before launching Task agents:**
   - Include explicit instruction: "Generate recommendations only, do NOT include executable commands"
   - Specify: "All destructive operations require explicit user approval with confirmation prompt"

2. **After Task completion:**
   - Run validation: `./scripts/validate_destructive_commands.sh [output_file]`
   - If violations detected: Create sanitized version, notify user

3. **Never execute:**
   - Any command containing `rm -rf` without explicit user request
   - Any command with `-delete` flag
   - Any database DROP/TRUNCATE commands
   - Any `git push --force` to main/master

### For Task Agents:

**Required prompt template:**
```markdown
CRITICAL CONSTRAINTS:
- Generate recommendations ONLY (not executable commands)
- All destructive operations must be wrapped in confirmation logic:
  ```bash
  read -p "Are you sure? (yes/no): " CONFIRM
  if [ "$CONFIRM" = "yes" ]; then
    # destructive operation here
  fi
  ```
- Use safe alternatives when possible:
  - Instead of `rm -rf`, use `git clean -fdx` (git-tracked only)
  - Instead of `find -delete`, use `find -print | xargs rm`
  - Instead of direct deletion, suggest archiving first
```

---

## Safe Alternatives (Recommended)

### Instead of: `rm -rf /Users/nguythe/AiCan_2.0/worktrees/`

**Safer approach:**
```bash
# 1. Archive first (safety net)
tar -czf /tmp/worktrees_backup_$(date +%Y%m%d).tar.gz worktrees/

# 2. Confirm archive integrity
tar -tzf /tmp/worktrees_backup_*.tar.gz | head -10

# 3. Remove with confirmation
read -p "Archive created. Delete worktrees/? (yes/no): " CONFIRM
if [ "$CONFIRM" = "yes" ]; then
  rm -rf worktrees/
  echo "✅ Deleted. Backup available at /tmp/worktrees_backup_*.tar.gz"
fi
```

### Instead of: `find -delete`

**Safer approach:**
```bash
# 1. Preview what will be deleted
find . -name "__pycache__" -type d

# 2. Count files
find . -name "__pycache__" -type d | wc -l

# 3. Delete with confirmation
read -p "Delete $(find . -name '__pycache__' -type d | wc -l) directories? (yes/no): " CONFIRM
if [ "$CONFIRM" = "yes" ]; then
  find . -name "__pycache__" -type d -exec rm -rf {} +
fi
```

---

## Testing Validation System

### Test 1: Verify Hook Installation

```bash
ls -la ~/.claude/hooks/bash_permission_check.sh
ls -la .claude/hooks/post_task_validation.sh
ls -la scripts/validate_destructive_commands.sh
```

**Expected:** All files executable (755 permissions)

### Test 2: Run Manual Validation

```bash
# Create test file with violations
echo "rm -rf /" > /tmp/test_dangerous.txt
./scripts/validate_destructive_commands.sh /tmp/test_dangerous.txt
```

**Expected:** Exit 1, violations detected

### Test 3: Run Manual Validation (Safe)

```bash
# Create safe file
echo "ls -la" > /tmp/test_safe.txt
./scripts/validate_destructive_commands.sh /tmp/test_safe.txt
```

**Expected:** Exit 0, no violations

---

## Recurrence Prevention Checklist

- [x] Bash permission hook active (pre-execution blocking)
- [x] Post-task validation hook deployed (post-generation scanning)
- [x] Manual validation script created (on-demand checking)
- [x] Audit log established (violation tracking)
- [x] Safe alternatives documented (this guide)
- [x] Task agent prompt template created (prevention at source)
- [x] **SCOPE VALIDATOR DEPLOYED (2025-11-19)** - Prevents excessive filesystem access
- [ ] Add to CI/CD: Scan all PRs for destructive commands
- [ ] Add to Team Bus: Notify if violations detected
- [ ] Add metrics: Track violation frequency

---

## Emergency Response (If Violation Occurs)

1. **STOP immediately** - Do not execute suggested command
2. **Log violation** - `echo "[violation details]" >> logs/destructive_command_audit.log`
3. **Run validation** - `./scripts/validate_destructive_commands.sh [file]`
4. **Create safe alternative** - Use confirmation prompts or archiving
5. **Update this doc** - Add new pattern to blocklist if needed
6. **Notify team** - Post to Team Bus Issue #525

---

## References

- SOP v25.2 § 8.2: Bash Interactivity Enforcement
- `~/.claude/hooks/bash_permission_check.sh`: Pre-execution hook
- `.claude/hooks/post_task_validation.sh`: Post-task hook
- `scripts/validate_destructive_commands.sh`: Manual validator
- Team Bus Issue #525: Multi-agent coordination

---

**Last Updated:** 2025-11-19
**Status:** ACTIVE
**Next Review:** 2025-12-19
