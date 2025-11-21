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
# MergeProof-specific readiness checks
echo ""
echo "=== MergeProof Readiness (Production Lane) ==="
mergeproof_ready=0

# Check science artifacts
if [ -f scripts/check_science_artifacts.py ]; then
    if python3 scripts/check_science_artifacts.py --ci 2>&1 | grep -q "All critical artifacts verified"; then
        echo -e "${GREEN}✓${NC} MergeProof science artifacts verified"
        ((mergeproof_ready++))
    else
        echo -e "${RED}✗${NC} MergeProof science artifacts check failed"
        python3 scripts/check_science_artifacts.py --ci 2>&1 | head -5
    fi
else
    echo -e "${YELLOW}!${NC} scripts/check_science_artifacts.py not found"
fi

# Check monetization config
if [ -f scripts/check_monetization_config.py ]; then
    if python3 scripts/check_monetization_config.py 2>&1 | grep -q "Validation PASSED"; then
        echo -e "${GREEN}✓${NC} Monetization config valid"
        ((mergeproof_ready++))
    else
        echo -e "${RED}✗${NC} Monetization config invalid"
        python3 scripts/check_monetization_config.py 2>&1 | head -5
    fi
else
    echo -e "${YELLOW}!${NC} scripts/check_monetization_config.py not found"
fi

# Check notebook writer
if [ -f scripts/append_science_notebook.py ]; then
    # Dry-run test (mock data)
    if python3 scripts/append_science_notebook.py --project-id P001_MERGEPROOF --experiment-id TEST_DRY_RUN --repo-name test --url https://test.com --baseline-json /dev/null --after-json /dev/null --time-hours 0.1 --dry-run 2>&1 | head -1 | grep -q "dry-run\|ERROR"; then
        echo -e "${YELLOW}!${NC} append_science_notebook.py dry-run test (manual verification needed)"
    else
        echo -e "${GREEN}✓${NC} append_science_notebook.py exists"
    fi
else
    echo -e "${RED}✗${NC} scripts/append_science_notebook.py not found"
fi

if [ $mergeproof_ready -ge 2 ]; then
    echo -e "${GREEN}✅ MergeProof lane is production-ready${NC}"
else
    echo -e "${YELLOW}⚠️  MergeProof lane needs attention before production${NC}"
fi

