#!/bin/bash
#
# Jules Experiment Executor
#
# Processes hypothesis queue and dispatches to Jules for execution.
# Jules will auto-create PRs for each experiment (automationMode: AUTO_CREATE_PR).
#
# Usage:
#   ./scripts/run_experiments.sh [--max N] [--concurrent N]
#
# SOP v13 Compliance:
# - KASD: Know queue state, Assess capacity, Strategize batch size, Delegate to Jules
# - H0M: Each experiment will be measured by statistical_gate.py
# - Zero Regression: Only experiments that pass statistical validation get merged

set -euo pipefail

# Configuration
JULES_CONFIG="${JULES_CONFIG:-.jules/config.json}"
HYPOTHESIS_QUEUE="${HYPOTHESIS_QUEUE:-automation/hypotheses/queue.jsonl}"

# Parse and validate arguments
MAX_EXPERIMENTS="${1:-300}"
CONCURRENT="${2:-60}"

# Validate MAX_EXPERIMENTS is a number
if ! [[ "$MAX_EXPERIMENTS" =~ ^[0-9]+$ ]]; then
    echo -e "${RED}ERROR: MAX_EXPERIMENTS must be a positive integer${NC}"
    echo "Usage: $0 [max_experiments] [concurrent]"
    exit 1
fi

# Validate CONCURRENT is a number
if ! [[ "$CONCURRENT" =~ ^[0-9]+$ ]]; then
    echo -e "${RED}ERROR: CONCURRENT must be a positive integer${NC}"
    echo "Usage: $0 [max_experiments] [concurrent]"
    exit 1
fi

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "=== Jules Experiment Executor ==="
echo "Config: $JULES_CONFIG"
echo "Queue: $HYPOTHESIS_QUEUE"
echo "Max experiments: $MAX_EXPERIMENTS"
echo "Concurrency: $CONCURRENT"
echo

# Check prerequisites
if [[ ! -f "$JULES_CONFIG" ]]; then
    echo -e "${RED}ERROR: Jules config not found: $JULES_CONFIG${NC}"
    exit 1
fi

if [[ ! -f "$HYPOTHESIS_QUEUE" ]]; then
    echo -e "${YELLOW}WARNING: Queue file not found: $HYPOTHESIS_QUEUE${NC}"
    echo "No experiments to run."
    exit 0
fi

# Check Jules CLI availability
if ! command -v jules &> /dev/null; then
    echo -e "${YELLOW}WARNING: Jules CLI not installed${NC}"
    echo "This is a placeholder script for demonstration."
    echo "In production, install Jules CLI and configure API key."
    echo
    echo "Would execute:"
    echo "  jules experiment batch \\"
    echo "    --config $JULES_CONFIG \\"
    echo "    --backlog $HYPOTHESIS_QUEUE \\"
    echo "    --max $MAX_EXPERIMENTS \\"
    echo "    --concurrent $CONCURRENT"
    echo
    exit 0
fi

# Execute Jules experiment batch
echo "Starting Jules experiment batch..."
echo

jules experiment batch \
    --config "$JULES_CONFIG" \
    --backlog "$HYPOTHESIS_QUEUE" \
    --max "$MAX_EXPERIMENTS" \
    --concurrent "$CONCURRENT"

EXIT_CODE=$?

echo
if [[ $EXIT_CODE -eq 0 ]]; then
    echo -e "${GREEN}✅ Experiment batch completed successfully${NC}"
    echo
    echo "Next steps:"
    echo "1. Jules will create PRs with label 'experiment'"
    echo "2. GitHub Actions will run experiment_validation.yml"
    echo "3. Statistical gate will label PRs as validation:PASS or validation:FAIL"
    echo "4. Review validation:PASS PRs for merging"
else
    echo -e "${RED}❌ Experiment batch failed (exit code: $EXIT_CODE)${NC}"
fi

exit $EXIT_CODE
