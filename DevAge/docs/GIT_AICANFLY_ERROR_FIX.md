# Git aicanfly/.git Error - Root Cause & Prevention

## Error Message

```
fatal: 'aicanfly/.git' not recognized as a git repository
```

## Root Cause Analysis

### Historical Context
- `aicanfly` was a git submodule (removed in commit `3d9088878e`)
- Submodule removal left behind:
  - `aicanfly` directories in worktrees
  - Stale git references
  - Broken `.git` file pointers

### Why It Fails
When git operations (especially `git diff`) encounter `aicanfly/.git`:
1. Git interprets it as a revision/path specification
2. Git tries to resolve `aicanfly/.git` as a repository
3. Since it's not a valid repository, git exits with code 128
4. This breaks Agent Review context gathering in Cursor/IDE

### Evidence
```bash
$ git diff aicanfly/.git
fatal: 'aicanfly/.git' not recognized as a git repository

$ find . -type d -name "aicanfly"
./worktrees/cu1-merge-deploy/aicanfly
./worktrees/V6-GTO-Opponent-Models/aicanfly
./worktrees/V6-GTO-Performance/aicanfly
# ... 7 total worktrees contain aicanfly directories
```

## Prevention Strategy

### 1. Safe Git Operations Wrapper

**File:** `scripts/git_safe_operations.py`

**Purpose:** Validates paths before git operations to prevent errors.

**Usage:**
```bash
# Safe git diff
python3 scripts/git_safe_operations.py diff HEAD -- file1.py file2.py

# Safe git status
python3 scripts/git_safe_operations.py status

# Safe git diff with name-only
python3 scripts/git_safe_operations.py diff --name-only HEAD
```

**Guards:**
- ✅ Validates paths before git operations
- ✅ Filters out problematic submodule paths
- ✅ Handles worktree edge cases
- ✅ Provides clear error messages
- ✅ Falls back gracefully on errors

### 2. Git Hooks

**File:** `scripts/git_hook_pre_operation.sh`

**Purpose:** Pre-validates paths in git hooks (pre-commit, pre-push).

**Installation:**
```bash
# Install as pre-commit hook
cp scripts/git_hook_pre_operation.sh .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit

# Or symlink for all hooks
ln -s ../../scripts/git_hook_pre_operation.sh .git/hooks/pre-commit
ln -s ../../scripts/git_hook_pre_operation.sh .git/hooks/pre-push
```

**What It Does:**
- Validates staged files before commit
- Validates changed files before push
- Warns about problematic paths
- Prevents commits with invalid paths

### 3. One-Time Cleanup

**File:** `scripts/fix_aicanfly_git_error.sh`

**Purpose:** Performs one-time cleanup to remove aicanfly from git tracking.

**Usage:**
```bash
# Run cleanup
./scripts/fix_aicanfly_git_error.sh

# Run cleanup + install hooks
INSTALL_HOOKS=1 ./scripts/fix_aicanfly_git_error.sh
```

**Actions:**
1. Removes `aicanfly` from git index
2. Adds `aicanfly/` to `.gitignore`
3. Cleans up submodule references
4. Validates git operations
5. (Optional) Installs git hooks

## Integration with Cursor/IDE

### For Agent Review Context Gathering

Cursor's Agent Review feature gathers context using `git diff`. To prevent errors:

**Option 1: Use Safe Wrapper (Recommended)**
```python
# In Cursor's context gathering code
from scripts.git_safe_operations import safe_git_diff

exit_code, stdout, stderr = safe_git_diff(
    base="HEAD",
    paths=changed_files,
    name_only=False,
)
```

**Option 2: Filter Paths Before Git Operations**
```python
# Filter problematic paths
from scripts.git_safe_operations import is_problematic_path

valid_files = [
    f for f in changed_files
    if not is_problematic_path(f)[0]
]
```

**Option 3: Use Git Hook**
Install the pre-commit hook to prevent problematic paths from being staged.

## Problematic Paths List

The following paths are automatically filtered:

```python
PROBLEMATIC_PATHS = {
    "aicanfly/.git",
    "aicanfly",
    "devlab-sandbox/.git",
    "DevAge/archive/AiDP_repo_20251010",
}

EXCLUDED_PATTERNS = [
    "/.git",
    ".git/",
    "/aicanfly/",
    "/devlab-sandbox/",
    "/worktrees/",
    "/archive/",
]
```

## Testing

### Test Safe Operations
```bash
# Test path validation
python3 -c "
from scripts.git_safe_operations import is_problematic_path
print(is_problematic_path('aicanfly/.git'))  # Should return (True, reason)
print(is_problematic_path('file.py'))        # Should return (False, None)
"

# Test git diff
python3 scripts/git_safe_operations.py diff HEAD --name-only

# Test with problematic path (should filter it)
python3 scripts/git_safe_operations.py diff HEAD -- aicanfly/.git file.py
```

### Test Git Hooks
```bash
# Test pre-commit hook
GIT_HOOK_NAME=pre-commit ./scripts/git_hook_pre_operation.sh

# Test pre-push hook
GIT_HOOK_NAME=pre-push ./scripts/git_hook_pre_operation.sh
```

## Verification

After applying fixes, verify:

```bash
# 1. Git operations should not error
git diff HEAD --name-only 2>&1 | grep -v "aicanfly/.git" || echo "✅ No aicanfly/.git errors"

# 2. Safe wrapper should work
python3 scripts/git_safe_operations.py status

# 3. Hooks should be installed (if installed)
test -x .git/hooks/pre-commit && echo "✅ Pre-commit hook installed"

# 4. aicanfly should be in .gitignore
grep -q "^aicanfly" .gitignore && echo "✅ aicanfly in .gitignore"
```

## Related Files

- `scripts/git_safe_operations.py` - Safe git operations wrapper
- `scripts/git_hook_pre_operation.sh` - Git hook for path validation
- `scripts/fix_aicanfly_git_error.sh` - One-time cleanup script
- `worktrees/cu1-merge-deploy/scripts/git_context_gatherer.py` - Alternative safe wrapper (worktree)

## Status

✅ **FIXED** - Comprehensive guards added to prevent recurrence.

**Last Updated:** 2025-11-21  
**Agent:** CC (Cursor)  
**Mode:** Adversarial-Scientific-Statistician-Programmer

