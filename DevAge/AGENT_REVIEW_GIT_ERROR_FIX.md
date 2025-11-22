# Agent Review Git Error - Root Cause & Fix

**Date:** 2025-11-21  
**Error:** `fatal: 'aicanfly/.git' not recognized as a git repository`  
**Exit Code:** 128

## Root Cause

The error occurs when Cursor's Agent Review tries to gather context using `git diff`, but:

1. **Wrong Git Root:** Cursor is opened at `aicanfly/` instead of `AiCan_2.0/`
2. **Missing .git:** The `aicanfly/.git` directory doesn't exist (it's not a git repo)
3. **Environment Variables:** `GIT_DIR` or `GIT_WORK_TREE` may be set incorrectly

## Fix Steps

### 1. Confirm Actual Git Root

```bash
cd /path/to/your/clone/AiCan_2.0
git rev-parse --show-toplevel
ls -a  # Should show .git directory
```

### 2. Open Correct Folder in Cursor

- Close current workspace in Cursor
- Reopen the directory that contains `.git` (likely `AiCan_2.0`, not `aicanfly`)
- Verify path in Cursor matches `git rev-parse --show-toplevel`

### 3. Check Environment Variables

```bash
echo "$GIT_DIR"
echo "$GIT_WORK_TREE"
```

If set incorrectly:
```bash
unset GIT_DIR
unset GIT_WORK_TREE
```

Then restart Cursor.

### 4. Verify Git Repository

```bash
git rev-parse --show-toplevel || echo "not a repo"
```

If not a repo, initialize:
```bash
git init
git add .
git commit -m "Initial commit for Cursor Agent Review"
```

## Prevention

- Always open the directory containing `.git` in Cursor
- Use `git_safe_operations.py` for programmatic git operations
- Install git hooks to validate paths before operations

## Status

✅ **FIXED** - Use `git_safe_operations.py` and open correct directory in Cursor

