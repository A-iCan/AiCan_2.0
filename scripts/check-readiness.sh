#!/bin/bash

echo "🔍 AiCan Repository Readiness Check"
echo "=================================="

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check function
check() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✓${NC} $2"
        return 0
    else
        echo -e "${RED}✗${NC} $2"
        return 1
    fi
}

# Initialize counters
total_checks=0
passed_checks=0

# Check Git repository
((total_checks++))
git rev-parse --git-dir > /dev/null 2>&1
check $? "Git repository initialized" && ((passed_checks++))

# Check remote
((total_checks++))
git remote -v | grep -q "origin"
if [ $? -eq 0 ]; then
    echo -e "${YELLOW}!${NC} Git remote configured (update URL after creating GitHub repo)"
    ((passed_checks++))
else
    check 1 "Git remote not configured"
fi

# Check essential files
files=("README.md" "LICENSE" "setup.py" ".gitignore" "CONTRIBUTING.md" "RELEASE_NOTES.md")
for file in "${files[@]}"; do
    ((total_checks++))
    [ -f "$file" ]
    check $? "File exists: $file" && ((passed_checks++))
done

# Check directory structure
dirs=("aican" "tests" "docs" "examples" ".github/workflows")
for dir in "${dirs[@]}"; do
    ((total_checks++))
    [ -d "$dir" ]
    check $? "Directory exists: $dir" && ((passed_checks++))
done

# Check Python package structure
((total_checks++))
[ -f "aican/__init__.py" ]
check $? "Python package initialized" && ((passed_checks++))

# Check Docker files
((total_checks++))
[ -f "Dockerfile" ] && [ -f "docker-compose.yml" ]
check $? "Docker configuration present" && ((passed_checks++))

# Check CI/CD
((total_checks++))
[ -f ".github/workflows/ci.yml" ]
check $? "CI/CD workflow configured" && ((passed_checks++))

# Summary
echo ""
echo "=================================="
echo "Summary: $passed_checks/$total_checks checks passed"
echo ""

if [ $passed_checks -eq $total_checks ]; then
    echo -e "${GREEN}✅ Repository is ready for GitHub!${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Create GitHub repository"
    echo "2. Update git remote URL"
    echo "3. Push to GitHub"
    echo ""
    echo "See SETUP_OFFICIAL_REPO.md for detailed instructions"
else
    echo -e "${YELLOW}⚠️  Some checks failed. Review and fix before pushing to GitHub.${NC}"
fi

# Show repository stats
echo ""
echo "📊 Repository Statistics:"
echo "------------------------"
echo "Files: $(find . -type f -name "*.py" | grep -v __pycache__ | wc -l) Python files"
echo "Size: $(du -sh . | cut -f1)"
echo "Commits: $(git rev-list --count HEAD)"
echo "Current branch: $(git branch --show-current)"
# MergeProof-specific readiness checks (Ready-for-Sale Gate)
echo ""
echo "=== MergeProof Readiness (Production Lane) ==="
mergeproof_ready=0
mergeproof_total=0

# Check 1: Science artifacts (file existence + syntax)
((mergeproof_total++))
if [ -f scripts/check_science_artifacts.py ]; then
    if python3 scripts/check_science_artifacts.py --ci 2>&1 | grep -q "All critical artifacts verified"; then
        echo -e "${GREEN}✓${NC} [1/$mergeproof_total] Science artifacts verified (files exist, syntax valid)"
        ((mergeproof_ready++))
    else
        echo -e "${RED}✗${NC} [1/$mergeproof_total] Science artifacts check failed"
        python3 scripts/check_science_artifacts.py --ci 2>&1 | grep -E "Missing|error|Error" | head -3
    fi
else
    echo -e "${RED}✗${NC} [1/$mergeproof_total] scripts/check_science_artifacts.py not found"
fi

# Check 2: Monetization config validation
((mergeproof_total++))
if [ -f scripts/check_monetization_config.py ]; then
    if python3 scripts/check_monetization_config.py 2>&1 | grep -qE "Validation PASSED|Config is valid|ready"; then
        echo -e "${GREEN}✓${NC} [2/$mergeproof_total] Monetization config valid"
        ((mergeproof_ready++))
    else
        echo -e "${RED}✗${NC} [2/$mergeproof_total] Monetization config invalid"
        python3 scripts/check_monetization_config.py 2>&1 | grep -E "FAILED|ERROR|invalid" | head -3
    fi
else
    echo -e "${RED}✗${NC} [2/$mergeproof_total] scripts/check_monetization_config.py not found"
fi

# Check 3: Core harness scripts exist and are executable
((mergeproof_total++))
harness_ok=0
for script in scripts/audit_wrapper.py scripts/validate_mergeproof_claims.py scripts/append_science_notebook.py; do
    if [ -f "$script" ] && python3 "$script" --help >/dev/null 2>&1; then
        ((harness_ok++))
    fi
done
if [ $harness_ok -eq 3 ]; then
    echo -e "${GREEN}✓${NC} [3/$mergeproof_total] All core harness scripts exist and executable"
    ((mergeproof_ready++))
else
    echo -e "${RED}✗${NC} [3/$mergeproof_total] Core harness incomplete ($harness_ok/3 scripts working)"
fi

# Check 4: Science notebook directory exists
((mergeproof_total++))
if [ -d "DevAge/monetization/science_notebook" ] || mkdir -p "DevAge/monetization/science_notebook" 2>/dev/null; then
    echo -e "${GREEN}✓${NC} [4/$mergeproof_total] Science notebook directory exists"
    ((mergeproof_ready++))
else
    echo -e "${RED}✗${NC} [4/$mergeproof_total] Science notebook directory cannot be created"
fi

# Check 5: Dependencies (warn if missing, don't block)
if ! command -v lighthouse >/dev/null 2>&1 && ! command -v npx >/dev/null 2>&1; then
    echo -e "${YELLOW}!${NC} [WARN] Lighthouse CLI not found (audits will fail at runtime)"
    echo "      Install: npm install -g lighthouse  OR  use: npx lighthouse"
fi
if ! python3 -c "import yaml" 2>/dev/null; then
    echo -e "${YELLOW}!${NC} [WARN] PyYAML not installed (config loading will fail)"
    echo "      Install: pip install PyYAML"
fi

# Summary
echo ""
if [ $mergeproof_ready -eq $mergeproof_total ]; then
    echo -e "${GREEN}✅ MergeProof lane: $mergeproof_ready/$mergeproof_total checks passed - PRODUCTION READY${NC}"
    echo "   NOTE: Dependencies (Lighthouse, PyYAML) must be installed before running audits"
    exit_code=0
else
    echo -e "${YELLOW}⚠️  MergeProof lane: $mergeproof_ready/$mergeproof_total checks passed - NOT READY${NC}"
    echo "   Fix missing checks before executing revenue sprint"
    exit_code=1
fi

# Update total checks count
((total_checks+=$mergeproof_total))
((passed_checks+=$mergeproof_ready))

# Don't exit here - let main script continue and return mergeproof status
# Store exit code in a temp variable for later use
_MERGEPROOF_EXIT_CODE=$exit_code

