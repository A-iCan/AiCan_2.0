#!/bin/bash
#
# Daily Experiment Cycle
#
# Orchestrates the daily hypothesis generation and experiment execution cycle.
# 
# SOP v13 Compliance:
# - KASD: Coordinates generation → execution → validation workflow
# - H0M: Each phase has clear success criteria
# - Zero Regression: Statistical validation prevents harmful merges
#
# Usage:
#   ./automation/daily_cycle.sh

set -euo pipefail

# Change to repository root
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== Daily Experiment Cycle ===${NC}"
echo "Repository: $REPO_ROOT"
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo

# Phase 1: Generate hypotheses
echo -e "${GREEN}[Phase 1/2] Generating hypotheses...${NC}"
python3 aican/agents/hypothesis_generator.py
echo

# Phase 2: Execute experiments
echo -e "${GREEN}[Phase 2/2] Executing experiments...${NC}"
./scripts/run_experiments.sh
echo

# Summary
echo -e "${BLUE}=== Daily Cycle Complete ===${NC}"
echo
echo "Next steps:"
echo "1. GitHub Actions will validate experiments"
echo "2. Review PRs labeled 'validation:PASS'"
echo "3. Merge approved experiments"
echo
echo "Monitor progress:"
echo "  gh pr list --label experiment"
echo "  gh pr list --label validation:PASS"
