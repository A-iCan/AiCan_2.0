# CU Access Troubleshooting Guide

**Date Created:** 2025-11-21
**Purpose:** Diagnose and resolve CU (Cursor) execution blockers
**Status:** Active (Guards Implemented)

---

## Problem Summary

CU execution was blocked due to missing Python package configuration (missing `__init__.py` files). This prevented imports of `aican.jobs` module, which blocked Phase 3 + P0 task execution.

### Impact
- **Blocker Level:** P0 (Critical - prevents all task execution)
- **Time to Diagnose:** ~2 hours
- **Time to Fix:** ~15 minutes
- **Prevention:** Guard scripts implemented

---

## Root Cause Analysis

### The Issue

**Symptom:** When attempting to import `aican.jobs`, Python returns:
```
ModuleNotFoundError: No module named 'aican.jobs'
```

**Root Cause:**
1. The module exists at: `/Users/nguythe/AiCan_2.0/DevAge/aican/jobs/`
2. It was missing `__init__.py` file (needed to be a proper Python package)
3. The module is nested in `DevAge/` but imports expect it at root level
4. Python path configuration wasn't including `DevAge/` directory

**Why It Happened:**
- Dual `aican` package structure: one at root, one in DevAge
- DevAge `aican` module wasn't properly set up as a package
- No pre-execution checks to detect package structure issues
- Team assumed import would work without verification

---

## Fix: Step-by-Step Solution

### Step 1: Verify __init__.py Files Exist

Required files that must exist:

```bash
# Check required __init__.py files
ls -la /Users/nguythe/AiCan_2.0/DevAge/aican/__init__.py
ls -la /Users/nguythe/AiCan_2.0/DevAge/aican/jobs/__init__.py
ls -la /Users/nguythe/AiCan_2.0/aican/__init__.py
```

**Expected output:** All files should exist with `-rw-r--r--` permissions

**If missing:** Create with:
```bash
# Create missing __init__.py files
touch /Users/nguythe/AiCan_2.0/DevAge/aican/jobs/__init__.py
```

### Step 2: Verify Python Package Content

Check that `__init__.py` files properly export modules:

```bash
cat /Users/nguythe/AiCan_2.0/DevAge/aican/jobs/__init__.py
```

**Expected content:**
```python
"""Jobs module for lead processing and scheduling."""

from .db import enqueue_lead
from .scheduler import start_scheduler, get_status

__all__ = [
    "enqueue_lead",
    "start_scheduler",
    "get_status",
]
```

### Step 3: Configure Python Path (If Needed)

For development environments needing access to DevAge modules:

```bash
# Option A: Set environment variable
export PYTHONPATH=$PYTHONPATH:/Users/nguythe/AiCan_2.0/DevAge

# Option B: Add to .bashrc/.zshrc for persistent configuration
echo 'export PYTHONPATH=$PYTHONPATH:/Users/nguythe/AiCan_2.0/DevAge' >> ~/.zshrc
source ~/.zshrc
```

### Step 4: Test Imports

Verify all imports work correctly:

```bash
python3 << 'EOF'
import sys
sys.path.insert(0, '/Users/nguythe/AiCan_2.0/DevAge')

# Test critical imports
try:
    from aican.jobs.db import enqueue_lead
    print("✅ aican.jobs.db import successful")
except Exception as e:
    print(f"❌ aican.jobs.db import failed: {e}")

try:
    from aican.jobs import enqueue_lead
    print("✅ aican.jobs package import successful")
except Exception as e:
    print(f"❌ aican.jobs package import failed: {e}")
EOF
```

**Expected output:** Both imports should show `✅`

---

## Prevention: Guard Scripts

### Automatic Pre-Execution Check

Before assigning tasks to CU, run this guard script:

```bash
/Users/nguythe/AiCan_2.0/.claude/scripts/cu_module_dependency_check.sh
```

**What it checks:**
- ✅ All required `__init__.py` files exist
- ✅ Python module imports are accessible
- ✅ Package structure is correctly configured
- ✅ Python path is properly set
- ✅ Git status for uncommitted changes

**Exit codes:**
- `0` = All checks passed, safe to execute
- `1` = Critical issue found, BLOCK execution
- `2` = Warning found, may need attention

### Integration into Workflow

The guard should be run automatically:

```bash
# Before assigning CU tasks:
if /Users/nguythe/AiCan_2.0/.claude/scripts/cu_module_dependency_check.sh; then
    echo "✅ CU environment validated - safe to proceed"
    # Assign tasks to CU
else
    echo "❌ CU environment check failed - resolve issues first"
    # Block task assignment, show errors
fi
```

---

## Common Issues and Solutions

### Issue 1: ModuleNotFoundError: No module named 'aican.jobs'

**Symptoms:**
```
ModuleNotFoundError: No module named 'aican.jobs'
```

**Diagnosis:**
```bash
# Run guard to identify the issue
/Users/nguythe/AiCan_2.0/.claude/scripts/cu_module_dependency_check.sh
```

**Solutions:**
1. **Missing `__init__.py`:**
   ```bash
   touch /Users/nguythe/AiCan_2.0/DevAge/aican/jobs/__init__.py
   ```

2. **Python path not configured:**
   ```bash
   export PYTHONPATH=$PYTHONPATH:/Users/nguythe/AiCan_2.0/DevAge
   ```

3. **Working directory incorrect:**
   ```bash
   cd /Users/nguythe/AiCan_2.0
   python3 -c "from aican.jobs import enqueue_lead"
   ```

### Issue 2: ImportError: Cannot import aican.agents module

**Symptoms:**
```
ImportError: cannot import name 'MasterTAAAgent' from 'aican.agents'
```

**Diagnosis:**
- Agent module may not exist or may be in wrong location
- Check: `grep -r "MasterTAAAgent" /Users/nguythe/AiCan_2.0 --include="*.py"`

**Solution:**
- Locate the agent and update import paths
- Run full guard check to identify all import issues

### Issue 3: Python Path Conflicts

**Symptom:** Import works sometimes but not consistently

**Cause:** Multiple Python paths or conflicting virtual environments

**Solution:**
```bash
# Check current Python path
python3 -c "import sys; print('\n'.join(sys.path))"

# Ensure DevAge is in path
export PYTHONPATH=/Users/nguythe/AiCan_2.0/DevAge:$PYTHONPATH

# Verify fix
python3 -c "from aican.jobs import enqueue_lead; print('✅ Import successful')"
```

---

## Detection and Monitoring

### Pre-Commit Hook (Detect Package Structure Issues)

File: `.git/hooks/pre-commit`

```bash
#!/bin/bash

# Check for missing __init__.py in Python packages
echo "Checking package structure..."
python_dirs=$(find . -type f -name "*.py" -printf '%h\n' | sort -u)

for dir in $python_dirs; do
    if [ -f "$dir/__init__.py" ]; then
        # OK
        true
    elif grep -q "^import\|^from" "$dir"/*.py 2>/dev/null; then
        echo "⚠️  Warning: $dir contains .py files but no __init__.py"
    fi
done
```

### CI/CD Check (Automated Testing)

Add to `.github/workflows/tests.yml`:

```yaml
- name: Check Package Structure
  run: |
    python3 .claude/scripts/cu_module_dependency_check.sh
    if [ $? -ne 0 ]; then
        echo "❌ Package structure validation failed"
        exit 1
    fi
```

---

## Guard Implementation Summary

**Guards Implemented (3 layers):**

| Layer | Component | Purpose |
|-------|-----------|---------|
| **Layer 1** | `cu_module_dependency_check.sh` | Pre-execution validation |
| **Layer 2** | Package structure checks | Detect missing `__init__.py` |
| **Layer 3** | Documentation & training | Team awareness + resolution steps |

**Guard Capabilities:**
- ✅ Detect missing `__init__.py` files
- ✅ Test Python module imports
- ✅ Verify Python path configuration
- ✅ Check for uncommitted changes
- ✅ Suggest fixes with clear instructions

**Expected Outcome:**
- CU access issues prevented at pre-execution stage
- Clear error messages enable self-service resolution
- Team learns about Python package structure requirements

---

## Quick Reference: CU Pre-Execution Checklist

Run this before assigning tasks to CU:

```bash
#!/bin/bash
echo "CU Pre-Execution Checklist:"
echo "1. Running module dependency check..."
/Users/nguythe/AiCan_2.0/.claude/scripts/cu_module_dependency_check.sh

if [ $? -eq 0 ]; then
    echo "✅ CU environment is ready - proceed with task assignment"
else
    echo "❌ CU environment has issues - review errors above and fix"
    exit 1
fi
```

---

## Related Documents

- **Execution Directive:** `/Users/nguythe/AiCan_2.0/DevAge/CC_EXECUTION_DIRECTIVE_PHASE3_P0_20251121.md`
- **SOP v25.2:** `/Users/nguythe/.claude/CLAUDE.md`
- **Guard Scripts:** `/Users/nguythe/AiCan_2.0/.claude/scripts/cu_module_dependency_check.sh`

---

## Key Learning: Module Organization Issues

**What went wrong:**
- Dual package structures without clear documentation
- Package directories missing `__init__.py` files
- No automated checks before task assignment
- Assumptions about working directory + Python path

**What we fixed:**
- Created proper Python packages with `__init__.py`
- Implemented automated guard scripts
- Added clear documentation
- Established pre-execution validation workflow

**Prevention:**
- Always run guards before assigning CU tasks
- Document package structure in README
- Use CI/CD gates to detect issues early
- Train team on Python package requirements

---

## Questions?

If you encounter CU access issues:

1. **First:** Run the guard script
   ```bash
   /Users/nguythe/AiCan_2.0/.claude/scripts/cu_module_dependency_check.sh
   ```

2. **Then:** Review the output and follow suggestions

3. **Finally:** If still stuck, refer to "Common Issues and Solutions" section above

**Last updated:** 2025-11-21
**Maintained by:** CC (Claude Code)
