#!/usr/bin/env bash
# validate_autonomy_sandbox.sh
# Comprehensive validation script for Option C Bounded Autonomy Sandbox

set -e

echo "============================================================"
echo "Autonomy Sandbox Validation"
echo "============================================================"
echo

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

success() {
    echo -e "${GREEN}✓${NC} $1"
}

warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

error() {
    echo -e "${RED}✗${NC} $1"
}

# 1. Check Python version
echo "1. Checking Python version..."
python_version=$(python3 --version 2>&1 | cut -d' ' -f2)
if [[ $(echo "$python_version" | cut -d. -f1) -ge 3 ]] && [[ $(echo "$python_version" | cut -d. -f2) -ge 10 ]]; then
    success "Python $python_version (≥3.10 required)"
else
    error "Python $python_version (requires ≥3.10)"
    exit 1
fi
echo

# 2. Check required files
echo "2. Checking required files..."
required_files=(
    "aican/policies/__init__.py"
    "aican/policies/autonomy_policy.py"
    "config/autonomy.yml"
    "scripts/nnp_scoring.py"
    "scripts/auto_merge_safe_prs.py"
    "scripts/mint_installation_token.py"
    "scripts/svc_runner.sh"
    ".github/workflows/autonomy_sandbox.yml"
    "docs/AUTONOMY_PLAN.md"
    "docs/AUTONOMY_SANDBOX_QUICKSTART.md"
    "tests/test_autonomy_policy.py"
    "tests/test_auto_merge_integration.py"
)

all_files_exist=true
for file in "${required_files[@]}"; do
    if [[ -f "$file" ]]; then
        success "$file"
    else
        error "$file (missing)"
        all_files_exist=false
    fi
done

if [[ "$all_files_exist" == "false" ]]; then
    echo
    error "Some required files are missing"
    exit 1
fi
echo

# 3. Check Python dependencies
echo "3. Checking Python dependencies..."
dependencies=("yaml" "requests")
all_deps_ok=true
for dep in "${dependencies[@]}"; do
    if python3 -c "import $dep" 2>/dev/null; then
        success "$dep"
    else
        error "$dep (not installed)"
        all_deps_ok=false
    fi
done

if [[ "$all_deps_ok" == "false" ]]; then
    echo
    warning "Install missing dependencies: pip install pyyaml requests"
    exit 1
fi
echo

# 4. Validate YAML configuration
echo "4. Validating YAML configuration..."
if python3 -c "import yaml; yaml.safe_load(open('config/autonomy.yml'))" 2>/dev/null; then
    success "config/autonomy.yml is valid YAML"
else
    error "config/autonomy.yml has syntax errors"
    exit 1
fi
echo

# 5. Validate workflow YAML
echo "5. Validating workflow YAML..."
if python3 -c "import yaml; yaml.safe_load(open('.github/workflows/autonomy_sandbox.yml'))" 2>/dev/null; then
    success "autonomy_sandbox.yml is valid YAML"
else
    error "autonomy_sandbox.yml has syntax errors"
    exit 1
fi
echo

# 6. Test Python syntax
echo "6. Testing Python syntax..."
python_files=(
    "aican/policies/autonomy_policy.py"
    "scripts/nnp_scoring.py"
    "scripts/auto_merge_safe_prs.py"
    "scripts/mint_installation_token.py"
)

all_syntax_ok=true
for file in "${python_files[@]}"; do
    if python3 -m py_compile "$file" 2>/dev/null; then
        success "$file"
    else
        error "$file (syntax error)"
        all_syntax_ok=false
    fi
done

if [[ "$all_syntax_ok" == "false" ]]; then
    echo
    error "Some Python files have syntax errors"
    exit 1
fi
echo

# 7. Test bash syntax
echo "7. Testing bash scripts..."
if bash -n scripts/svc_runner.sh 2>/dev/null; then
    success "scripts/svc_runner.sh"
else
    error "scripts/svc_runner.sh (syntax error)"
    exit 1
fi
echo

# 8. Run unit tests
echo "8. Running unit tests..."
if python3 tests/test_autonomy_policy.py > /dev/null 2>&1; then
    success "test_autonomy_policy.py (all tests passed)"
else
    error "test_autonomy_policy.py (some tests failed)"
    echo "Run manually for details: python3 tests/test_autonomy_policy.py"
    exit 1
fi
echo

# 9. Run integration tests
echo "9. Running integration tests..."
if python3 tests/test_auto_merge_integration.py > /dev/null 2>&1; then
    success "test_auto_merge_integration.py (all tests passed)"
else
    error "test_auto_merge_integration.py (some tests failed)"
    echo "Run manually for details: python3 tests/test_auto_merge_integration.py"
    exit 1
fi
echo

# 10. Test NNP scoring CLI
echo "10. Testing NNP scoring CLI..."
cat > /tmp/test_meta.json << 'EOF'
{
  "changed_paths": ["docs/test.md"],
  "task_meta": {"confidence": 0.98, "lines_changed": 45},
  "check_run_quality": 1.0
}
EOF

if python3 scripts/nnp_scoring.py /tmp/test_meta.json > /dev/null 2>&1; then
    success "nnp_scoring.py CLI works"
else
    error "nnp_scoring.py CLI failed"
    exit 1
fi
rm -f /tmp/test_meta.json
echo

# 11. Check file permissions
echo "11. Checking file permissions..."
executable_files=(
    "scripts/nnp_scoring.py"
    "scripts/auto_merge_safe_prs.py"
    "scripts/mint_installation_token.py"
    "scripts/svc_runner.sh"
    "tests/test_autonomy_policy.py"
    "tests/test_auto_merge_integration.py"
)

all_perms_ok=true
for file in "${executable_files[@]}"; do
    if [[ -x "$file" ]]; then
        success "$file (executable)"
    else
        warning "$file (not executable, but works with python3/bash)"
    fi
done
echo

# Summary
echo "============================================================"
echo -e "${GREEN}✅ All validations passed!${NC}"
echo "============================================================"
echo
echo "The Autonomy Sandbox is ready for deployment."
echo
echo "Next steps:"
echo "  1. Set repository secrets (ORCHESTRATOR_APP_ID, ORCHESTRATOR_PRIVATE_KEY)"
echo "  2. Enable the GitHub Actions workflow"
echo "  3. Run SVC harness: ./scripts/svc_runner.sh 10"
echo "  4. Monitor workflow runs in GitHub Actions"
echo
echo "Documentation:"
echo "  - Quick start: docs/AUTONOMY_SANDBOX_QUICKSTART.md"
echo "  - Full plan: docs/AUTONOMY_PLAN.md"
echo
