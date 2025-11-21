# Safe Git Diff Patterns

**Purpose:** Prevent errors like `fatal: 'aicanfly/.git' not recognized as a git repository`

---

## Quick Start

### ✅ DO: Use Safe Wrapper

```python
from scripts.git_context_gatherer import gather_agent_review_context

# Safe way to get git diff context
success, context, error = gather_agent_review_context(
    base_revision="HEAD",
    paths=["scripts/my_file.py", "docs/README.md"],
)

if success:
    print(context)
else:
    print(f"Error: {error}")
```

### ❌ DON'T: Call git diff directly

```python
# ❌ BAD: Direct subprocess call
import subprocess
result = subprocess.run(["git", "diff", "HEAD", "--", "aicanfly/.git"])
# This will fail with: fatal: 'aicanfly/.git' not recognized as a git repository

# ✅ GOOD: Use safe wrapper
from scripts.git_context_gatherer import gather_agent_review_context
success, context, error = gather_agent_review_context(
    base_revision="HEAD",
    paths=["aicanfly/.git"],  # Will be caught and rejected with helpful error
)
```

---

## Available Tools

### 1. `git_context_gatherer.py` - Core Safe Wrapper

**Functions:**
- `gather_agent_review_context()` - Main entry point for Agent Review
- `safe_git_diff()` - Low-level safe git diff wrapper
- `validate_git_path()` - Path validation utility

**Usage:**
```python
from scripts.git_context_gatherer import (
    gather_agent_review_context,
    safe_git_diff,
    validate_git_path,
)

# High-level API (recommended)
success, context, error = gather_agent_review_context(
    base_revision="HEAD",
    paths=["file1.py", "file2.py"],
)

# Low-level API (if needed)
exit_code, stdout, stderr = safe_git_diff(
    revisions=["HEAD"],
    paths=["file1.py"],
    name_only=False,
)

# Path validation
is_valid, error_msg = validate_git_path("aicanfly/.git")
# Returns: (False, "Path contains .git: 'aicanfly/.git' is not a valid git diff target")
```

### 2. `filter_git_paths_safe.py` - Path List Filter

**Purpose:** Filter problematic paths from lists before passing to git diff.

**Use Case:** When you get paths from `git ls-files`, `git diff --name-only`, etc.

**Usage:**
```python
from scripts.filter_git_paths_safe import filter_git_paths_safe

# Get paths from git command
import subprocess
result = subprocess.run(["git", "ls-files"], capture_output=True, text=True)
all_paths = result.stdout.strip().split("\n")

# Filter problematic paths
safe_paths = filter_git_paths_safe(all_paths)

# Now safe to use with git diff
success, context, error = gather_agent_review_context(
    base_revision="HEAD",
    paths=safe_paths,
)
```

**CLI Usage:**
```bash
# Filter paths from stdin
git ls-files | python3 scripts/filter_git_paths_safe.py > safe_paths.txt
```

### 3. `gather_agent_review_context.sh` - Bash Wrapper

**Purpose:** Bash wrapper for external code (e.g., Cursor Agent Review).

**Usage:**
```bash
# Basic usage
./scripts/gather_agent_review_context.sh --base HEAD --paths file1.py file2.py

# With working directory
./scripts/gather_agent_review_context.sh \
    --base HEAD \
    --paths file1.py file2.py \
    --cwd /path/to/repo
```

---

## Common Patterns

### Pattern 1: Getting Changed Files

```python
from scripts.git_context_gatherer import gather_agent_review_context
from scripts.filter_git_paths_safe import filter_git_paths_safe
import subprocess

# Get changed files
result = subprocess.run(
    ["git", "diff", "--name-only", "HEAD~1", "HEAD"],
    capture_output=True,
    text=True,
)
changed_files = result.stdout.strip().split("\n") if result.stdout.strip() else []

# Filter problematic paths
safe_files = filter_git_paths_safe(changed_files)

# Get diff context for safe files
success, context, error = gather_agent_review_context(
    base_revision="HEAD~1",
    paths=safe_files,
)
```

### Pattern 2: Agent Review Context

```python
from scripts.git_context_gatherer import gather_agent_review_context

# For Agent Review, get context for specific paths
success, context, error = gather_agent_review_context(
    base_revision="HEAD",
    paths=["scripts/my_script.py", "docs/README.md"],
)

if not success:
    # Handle error gracefully
    print(f"Failed to gather context: {error}")
    # Fallback: continue without context
else:
    # Use context for Agent Review
    process_context(context)
```

### Pattern 3: Pre-filtering Path Lists

```python
from scripts.filter_git_paths_safe import filter_git_paths_safe

# Always filter paths from git commands
paths_from_git = get_paths_from_git_command()
safe_paths = filter_git_paths_safe(paths_from_git)

# Now safe to use
use_paths(safe_paths)
```

---

## What Gets Blocked

The guards block these problematic patterns:

- ✅ `aicanfly/.git` - Paths ending in `.git`
- ✅ `aicanfly/.git/` - Paths with trailing slash
- ✅ `./aicanfly/.git` - Relative paths
- ✅ `aicanfly/.git/config` - Files inside `.git` directory
- ✅ `.git/HEAD` - Files in `.git` directory
- ✅ `some/path/.git` - Any path containing `/.git/`

**Why?** Git cannot diff `.git` directories. These are not valid git diff targets.

---

## Error Handling

### Example: Graceful Error Handling

```python
from scripts.git_context_gatherer import gather_agent_review_context

def get_review_context(paths):
    success, context, error = gather_agent_review_context(
        base_revision="HEAD",
        paths=paths,
    )
    
    if not success:
        # Log error but don't fail
        print(f"Warning: Failed to gather context: {error}")
        # Option 1: Return empty context
        return ""
        # Option 2: Retry with filtered paths
        # from scripts.filter_git_paths_safe import filter_git_paths_safe
        # safe_paths = filter_git_paths_safe(paths)
        # return get_review_context(safe_paths)
    
    return context
```

---

## Integration Checklist

When adding git diff functionality:

- [ ] Use `gather_agent_review_context()` instead of direct `git diff` calls
- [ ] Filter paths from git commands using `filter_git_paths_safe()`
- [ ] Handle errors gracefully (don't fail on guard rejections)
- [ ] Test with problematic paths (e.g., `aicanfly/.git`)
- [ ] Document usage in code comments

---

## CI Enforcement

**Coming Soon:** CI check to prevent direct `git diff` calls.

**For now:** Manual review required. Use safe wrappers.

---

## Troubleshooting

### Error: "Path contains .git"

**Cause:** You're trying to diff a `.git` directory.

**Solution:**
1. Use `filter_git_paths_safe()` to filter paths before passing to git diff
2. Check if path is actually a `.git` directory
3. Use parent directory instead if you need to diff files

### Error: "Not in a git repository"

**Cause:** Code is running outside a git repository.

**Solution:**
1. Check current working directory
2. Use `--cwd` parameter to specify git repository path
3. Verify git repository exists

### Error: "git diff timed out"

**Cause:** Git diff operation took too long (>30 seconds).

**Solution:**
1. Check if paths are correct
2. Verify git repository is not corrupted
3. Consider using `--name-only` for large diffs

---

## Examples

See:
- `scripts/git_context_gatherer.py` - Implementation
- `scripts/filter_git_paths_safe.py` - Filter utility
- `scripts/gather_agent_review_context.sh` - Bash wrapper

---

**Last Updated:** 2025-11-21  
**Maintainer:** CU4

