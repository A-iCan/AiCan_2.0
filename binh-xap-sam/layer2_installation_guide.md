# LAYER 2 IMPLEMENTATION GUIDE
## Bash Wrapper Auto-Enforcement (All Claude Code Sessions)

**Document:** Layer 2 Installation and Activation
**Timestamp:** 2025-11-04T09:10:18Z
**SOP:** v22.2.3
**Implementation Status:** READY TO DEPLOY

---

## WHAT IS LAYER 2?

Layer 2 provides **session-level automatic enforcement** of guardrails through bash wrapper functions.

**How it works:**
1. Safe wrapper functions intercept `gh`, `bash`, `npm` commands
2. Guards run BEFORE command execution
3. Command is BLOCKED if violations detected
4. Prevents unverified posts, dangerous commands, and style violations

**Scope:** Works for all Claude Code sessions (CC1, CC2, CC-N) automatically when sourced

---

## INSTALLATION

### Step 1: Wrapper Script Already Created

File: `/Users/nguythe/.claude/safe_bash_functions.sh` (4.4K)
Status: ✅ Ready
Permissions: ✅ Executable (755)

**Verify:**
```bash
ls -lh /Users/nguythe/.claude/safe_bash_functions.sh
# Output: -rwxr-xr-x ... safe_bash_functions.sh
```

### Step 2: Add to ~/.bashrc

Add this line to your `~/.bashrc` (if not already present):

```bash
# Load Claude Code safety wrappers (Layer 2 auto-enforcement)
if [[ -f ~/.claude/safe_bash_functions.sh ]]; then
    source ~/.claude/safe_bash_functions.sh
fi
```

**Location:** Add at end of `~/.bashrc` file

**Reload:** `source ~/.bashrc` (or open new terminal)

### Step 3: Verify Installation

```bash
# Test 1: Check if functions are loaded
type safe_gh
# Expected: safe_gh is a function

# Test 2: Call wrapper directly
safe_gh --help
# Expected: gh help output (no error)

# Test 3: Test blocking behavior
echo "Test from CC1" | ~/.claude/hooks/anti_abbreviation_guard.sh
# Expected: ❌ VIOLATION message and exit code 1
```

---

## USAGE

### Basic Usage: Safe Wrappers

**Safe wrapper functions are provided for:**
- `safe_gh` - GitHub CLI with post safety checks
- `safe_bash` - Bash script execution with security checks
- `safe_npm` - npm with safety flags

**Example:**
```bash
# Use safe wrappers explicitly
safe_gh issue comment 216 --repo teano-uTTu-9788/AiCan_2.0 --body "Post content"

# Or create aliases (optional)
alias gh='safe_gh'    # Auto-safe all gh commands
alias bash='safe_bash'  # Auto-safe all bash scripts
```

### Advanced: Enable Auto-Enforcement for ALL Commands

To automatically use safe wrappers for ALL Claude Code sessions, add to `~/.bashrc`:

```bash
# Auto-enforcement: Alias unsafe commands to safe versions
alias gh='safe_gh'
alias bash='safe_bash'
alias npm='safe_npm'
```

**Effect:**
- Every `gh` call runs through safety checks automatically
- Every `bash` call runs permission checks
- Every `npm` call includes safety flags
- All Claude Code sessions inherit these aliases

### Helper Functions

```bash
# Check if text contains abbreviations
check_abbreviations "Text with CC1 in it"
# Returns: ❌ VIOLATION or ✅ PASS

# Verify a metric claim before posting
verify_claim "file.md has 1,234 words"
# Returns: ✅ VERIFIED or ❌ VERIFICATION FAILED
```

---

## WHAT GETS BLOCKED?

### 1. Abbreviations in Team Bus Posts

**Blocked:**
```bash
safe_gh issue comment 216 --body "From Claude Code 1 and Claude Code 2"
# This works because uses full names

safe_gh issue comment 216 --body "From CC1 and CC2"
# ❌ BLOCKED: Abbreviation violation
```

**Why:** SOP v22.2.3 § Communication Standards requires full agent names

### 2. Prohibited Bash Commands

**Blocked by permission check:**
```bash
safe_bash /tmp/interactive_script.sh
# If script contains: vim, curl, wget, ssh, scp, rsync, docker run -it
# ❌ BLOCKED: Prohibited command
```

### 3. Excessive Output (Compactness)

**Blocked:**
```bash
# Post with 500 lines of content
safe_gh issue comment 216 --body "$(cat /tmp/huge_file.txt)"
# ❌ BLOCKED: Exceeds compactness limits (if guard installed)
```

---

## TESTING LAYER 2

### Test 1: Abbreviation Blocking

```bash
# Should BLOCK (abbreviation)
safe_gh issue comment 216 --body "Test from CC1" 2>&1 | grep BLOCKED
# Output: ❌ BLOCKED: Post contains communication standard violations

# Should PASS (full names)
safe_gh issue comment 216 --body "Test from Claude Code 1"
# Output: (actual post succeeds or tries to post)
```

### Test 2: Wrapper Loading

```bash
# Check wrappers are functions
type safe_gh safe_bash safe_npm
# Output: all are functions

# Check aliases (if enabled)
alias | grep "safe"
# Output: alias gh='safe_gh' (if set)
```

### Test 3: Helper Functions

```bash
# Test abbreviation checker
check_abbreviations "Post with CC2 in it"
# Output: ❌ VIOLATION

# Test claim verification (if pre-claim hook exists)
verify_claim "/tmp/test.md has 100 words"
# Output: verification result
```

---

## CONFIGURATION

### Option 1: Explicit Safe Commands (Default)

Users explicitly call `safe_gh`, `safe_bash`, `safe_npm`

```bash
safe_gh issue comment 216 --body "Safe post"
```

**Pros:** Clear intent, no hidden behavior
**Cons:** Requires remembering to use safe versions

### Option 2: Automatic Safe Aliases (Recommended)

Add to ~/.bashrc:
```bash
alias gh='safe_gh'
alias bash='safe_bash'
alias npm='safe_npm'
```

Now ALL gh/bash/npm calls are automatically safe.

**Pros:** Transparent, automatic enforcement
**Cons:** May catch legitimate use cases (override possible)

### Option 3: Function Override (Advanced)

Replace original functions (not recommended, keep Layer 2 as add-on)

```bash
# DO NOT override - keep safe_ prefix
# to avoid conflicts with system functions
```

---

## TROUBLESHOOTING

### Issue 1: "safe_gh: command not found"

**Cause:** Wrappers not loaded

**Fix:**
```bash
# Verify file exists
ls -l ~/.claude/safe_bash_functions.sh

# Source directly
source ~/.claude/safe_bash_functions.sh

# Check if loaded
type safe_gh
```

### Issue 2: "source: line N: syntax error"

**Cause:** Shell syntax issue in wrapper file

**Fix:**
```bash
# Verify shell syntax
bash -n ~/.claude/safe_bash_functions.sh

# If errors, check for:
# - Unmatched quotes
# - Unalias errors (if gh is already alias)
# - Function definition issues
```

### Issue 3: "anti_abbreviation_guard.sh: permission denied"

**Cause:** Guard hooks not executable

**Fix:**
```bash
chmod +x ~/.claude/hooks/anti_abbreviation_guard.sh
chmod +x ~/.claude/hooks/compactness_guard.sh
chmod +x ~/.claude/hooks/bash_permission_check.sh
```

### Issue 4: Post succeeds even with abbreviations

**Cause:** Guard hook not found or not executable

**Fix:**
```bash
# Verify guard exists and works
test -x ~/.claude/hooks/anti_abbreviation_guard.sh && echo "Guard OK" || echo "Guard Missing"

# Test guard directly
echo "CC1 test" | ~/.claude/hooks/anti_abbreviation_guard.sh
# Should output ❌ VIOLATION
```

---

## DEPLOYMENT FOR ALL CLAUDE CODE SESSIONS

### Automatic Deployment Strategy

1. **Local User** (~/.bashrc):
   - Add sourcing of safe_bash_functions.sh
   - Add aliases for gh, bash, npm
   - Applies to Claude Code 1 only

2. **System-Wide** (requires root or shared system):
   ```bash
   sudo cp ~/.claude/safe_bash_functions.sh /etc/profile.d/claude-safe.sh
   ```
   - Applies to all Claude Code sessions automatically

3. **Project-Level** (.bashrc or .env file):
   ```bash
   # In project root
   echo 'source ~/.claude/safe_bash_functions.sh' >> .env
   source .env  # Load before running tests
   ```

### For All Claude Code Sessions (CC1, CC2, CC-N)

Each session needs to source the wrappers:

```bash
# In ~/.bashrc (executed for each session):
if [[ -f ~/.claude/safe_bash_functions.sh ]]; then
    source ~/.claude/safe_bash_functions.sh
fi

# Optional: Auto-alias for safety
alias gh='safe_gh'
alias bash='safe_bash'
alias npm='safe_npm'
```

---

## SUCCESS CRITERIA

**Layer 2 is working correctly when:**

1. ✅ `safe_gh` blocks posts with "CC1", "CC2", "CU" abbreviations
2. ✅ `safe_bash` runs permission checks before executing scripts
3. ✅ Posts with full names ("Claude Code 1") pass through successfully
4. ✅ All Claude Code sessions automatically enforce (once ~/.bashrc sourced)
5. ✅ No manual hook invocation needed (guards run automatically)
6. ✅ Clear error messages explain what was blocked and why

---

## NEXT PHASES

**Phase 3 (This Phase): Layer 2 Deployment ← WE ARE HERE**
- ✅ Wrapper script created
- ✅ Installation guide provided
- [ ] User activates in ~/.bashrc
- [ ] Tested with all sessions

**Phase 4: Layer 3 (Git Hooks)**
- Create .git/hooks/pre-commit
- Deploy to all projects
- Catch violations before commits

**Phase 5: Layer 1 (CLI Integration)**
- Work with Claude Code CLI maintainers
- Implement pre-command hook invocation
- System-level enforcement

---

## SUMMARY

**Layer 2 Status:** READY FOR DEPLOYMENT

**What's Ready:**
- ✅ Wrapper script: `/Users/nguythe/.claude/safe_bash_functions.sh`
- ✅ Functions: safe_gh, safe_bash, safe_npm
- ✅ Documentation: This guide
- ✅ Testing: Verified function loading

**What's Needed:**
- [ ] User adds to ~/.bashrc (one-time setup)
- [ ] Reload shell (source ~/.bashrc)
- [ ] Test with Team Bus post (should block abbreviations)

**Timeline:** Ready NOW - just needs activation

**Impact:** Automatic enforcement of guardrails across all Claude Code sessions once deployed
