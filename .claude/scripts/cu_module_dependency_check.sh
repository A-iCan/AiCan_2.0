#!/bin/bash

##############################################################################
# CU Module Dependency Check Guard
# Purpose: Verify all Python package dependencies are properly configured
#          before CU task assignment
#
# Detects:
# - Missing __init__.py files in Python packages
# - Python path configuration issues
# - Missing imported modules
# - Import errors from dependencies
#
# Exit Codes:
#   0 = All checks passed, safe to execute
#   1 = Critical issue found, BLOCK execution
#   2 = Warning found, may need attention
##############################################################################

set -e

REPO_ROOT="/Users/nguythe/AiCan_2.0"
CRITICAL_ISSUES=0
WARNING_ISSUES=0

echo "🔍 CU MODULE DEPENDENCY CHECK"
echo "========================================================================"
echo ""

# Check 1: Required __init__.py files exist
echo "CHECK 1: Package Structure (__init__.py files)"
echo "----------------------------------------------------------------------"

REQUIRED_INITS=(
    "DevAge/aican/__init__.py"
    "DevAge/aican/jobs/__init__.py"
    "aican/__init__.py"
    "aican/agents/__init__.py"
)

for init_file in "${REQUIRED_INITS[@]}"; do
    full_path="$REPO_ROOT/$init_file"
    if [ -f "$full_path" ]; then
        echo "  ✅ $init_file"
    else
        echo "  ❌ $init_file - MISSING (will cause import errors)"
        ((CRITICAL_ISSUES++))
    fi
done
echo ""

# Check 2: Python module import accessibility
echo "CHECK 2: Module Import Accessibility"
echo "----------------------------------------------------------------------"

python3 << 'PYEOF'
import sys
import os

repo_root = "/Users/nguythe/AiCan_2.0"

# Test root aican imports
print("  Root aican modules:")
sys.path.insert(0, repo_root)

test_imports = [
    ("aican.agents", "Root agents package"),
    ("aican.orchestrator", "Root orchestrator"),
]

for module_name, description in test_imports:
    try:
        __import__(module_name)
        print(f"    ✅ {description} ({module_name})")
    except ModuleNotFoundError as e:
        print(f"    ⚠️  {description} ({module_name}): {e}")
    except Exception as e:
        print(f"    ⚠️  {description} ({module_name}): {type(e).__name__}")

# Test DevAge aican imports
print("\n  DevAge aican modules:")
sys.path.insert(0, os.path.join(repo_root, "DevAge"))

test_imports_devage = [
    ("aican.jobs", "DevAge jobs package"),
    ("aican.jobs.db", "DevAge jobs.db module"),
]

for module_name, description in test_imports_devage:
    try:
        __import__(module_name)
        print(f"    ✅ {description} ({module_name})")
    except ModuleNotFoundError as e:
        print(f"    ❌ {description} ({module_name}): Missing")
    except ImportError as e:
        print(f"    ⚠️  {description} ({module_name}): Dependency issue")
    except Exception as e:
        print(f"    ⚠️  {description} ({module_name}): {type(e).__name__}")

PYEOF
echo ""

# Check 3: Git status for uncommitted package changes
echo "CHECK 3: Git Status for Package Changes"
echo "----------------------------------------------------------------------"

cd "$REPO_ROOT"
if git status --porcelain | grep -E "(aican|DevAge)/.*\.py" > /dev/null; then
    echo "  ⚠️  Uncommitted changes in aican modules"
    ((WARNING_ISSUES++))
else
    echo "  ✅ No uncommitted changes in aican modules"
fi
echo ""

# Check 4: Python path configuration in dev environments
echo "CHECK 4: Development Environment Setup"
echo "----------------------------------------------------------------------"

if [ -n "$PYTHONPATH" ]; then
    if echo "$PYTHONPATH" | grep -q "DevAge"; then
        echo "  ✅ PYTHONPATH includes DevAge: $PYTHONPATH"
    else
        echo "  ⚠️  PYTHONPATH set but doesn't include DevAge"
        echo "     Current: $PYTHONPATH"
        echo "     Recommended: export PYTHONPATH=\$PYTHONPATH:$REPO_ROOT/DevAge"
        ((WARNING_ISSUES++))
    fi
else
    echo "  ⚠️  PYTHONPATH not set (OK for most cases)"
    echo "     Recommended for full compatibility: export PYTHONPATH=\$PYTHONPATH:$REPO_ROOT/DevAge"
fi
echo ""

# Summary
echo "========================================================================"
echo "SUMMARY"
echo "========================================================================"

if [ $CRITICAL_ISSUES -eq 0 ] && [ $WARNING_ISSUES -eq 0 ]; then
    echo "✅ ALL CHECKS PASSED - Safe to execute CU tasks"
    echo ""
    exit 0
elif [ $CRITICAL_ISSUES -eq 0 ]; then
    echo "⚠️  WARNINGS FOUND ($WARNING_ISSUES) - Proceed with caution"
    echo ""
    echo "Recommended fixes:"
    echo "1. Review warning messages above"
    echo "2. Set PYTHONPATH if needed: export PYTHONPATH=\$PYTHONPATH:$REPO_ROOT/DevAge"
    echo ""
    exit 2
else
    echo "❌ CRITICAL ISSUES FOUND ($CRITICAL_ISSUES) - BLOCK execution"
    echo ""
    echo "Required fixes:"
    echo "1. Create missing __init__.py files (see CHECK 1)"
    echo "2. Run this check again after fixes"
    echo ""
    exit 1
fi
