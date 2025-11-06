#!/bin/bash
#
# Daily Experiment Cycle Orchestrator
# Runs the full hypothesis → experiment → validation loop
#
# Schedule: Run via cron at 06:00 UTC daily
# Cron: 0 6 * * * /path/to/daily_experiment_cycle.sh

set -euo pipefail

REPO_ROOT="/Users/nguythe/DevAge"
cd "$REPO_ROOT"

echo "╔════════════════════════════════════════════════════════╗"
echo "║       Daily Experiment Cycle (SOP v24.1)               ║"
echo "║  Hypothesis → Jules → Validation → Review              ║"
echo "╚════════════════════════════════════════════════════════╝"
echo
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo

# Phase 1: Generate Hypotheses (06:00-06:15)
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Phase 1: Hypothesis Generation (Gemini)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo

python3 aican/agents/hypothesis_generator.py

if [ $? -ne 0 ]; then
    echo "❌ Hypothesis generation failed"
    exit 1
fi

echo
echo "✅ Phase 1 complete"
echo

# Phase 2: Execute Experiments (06:15-07:00)
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Phase 2: Experiment Execution (Jules)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo

bash scripts/run_experiments.sh

if [ $? -ne 0 ]; then
    echo "⚠️  Experiment execution had errors (check logs)"
fi

echo
echo "✅ Phase 2 complete"
echo

# Phase 3: Monitor Validation (07:00-18:00 automated)
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Phase 3: Validation Monitoring"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo

# Count experiment PRs
EXPERIMENT_PR_COUNT=$(gh pr list --label "experiment" --json number --jq 'length')
echo "📊 Experiment PRs opened: $EXPERIMENT_PR_COUNT"

# Count validation statuses
PASS_COUNT=$(gh pr list --label "validation:PASS" --json number --jq 'length')
PASS_HIGH_COUNT=$(gh pr list --label "validation:PASS_HIGH_IMPACT" --json number --jq 'length')
FAIL_COUNT=$(gh pr list --label "validation:FAIL" --json number --jq 'length')

echo "   PASS: $PASS_COUNT"
echo "   PASS_HIGH_IMPACT: $PASS_HIGH_COUNT"
echo "   FAIL: $FAIL_COUNT"
echo "   Pending: $((EXPERIMENT_PR_COUNT - PASS_COUNT - PASS_HIGH_COUNT - FAIL_COUNT))"
echo

echo "✅ Phase 3 monitoring initiated"
echo "   Validation workflows will run automatically as PRs open"
echo

# Phase 4: Generate Review Summary
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Phase 4: Human Review Summary (10% Expertise)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo

# Generate review summary
REVIEW_FILE="automation/daily_review_$(date -u +%Y%m%d).md"

cat > "$REVIEW_FILE" <<EOF
# Daily Experiment Review - $(date -u +%Y-%m-%d)

**Generated:** $(date -u +%Y-%m-%dT%H:%M:%SZ)  
**SOP:** v24.1

---

## Summary

- **Hypotheses Generated:** Check automation/hypotheses/queue.jsonl
- **Experiments Dispatched:** $EXPERIMENT_PR_COUNT PRs
- **Validation Results:**
  - PASS: $PASS_COUNT
  - PASS_HIGH_IMPACT: $PASS_HIGH_COUNT
  - FAIL: $FAIL_COUNT
  - Pending: $((EXPERIMENT_PR_COUNT - PASS_COUNT - PASS_HIGH_COUNT - FAIL_COUNT))

---

## PRs Ready for Review (PASS)

EOF

# Add PASS PRs
gh pr list --label "validation:PASS" --json number,title,url \
  --jq '.[] | "- [#\(.number)](\(.url)) \(.title)"' >> "$REVIEW_FILE"

echo >> "$REVIEW_FILE"
echo "## High-Impact PRs (PASS_HIGH_IMPACT)" >> "$REVIEW_FILE"
echo >> "$REVIEW_FILE"

# Add HIGH_IMPACT PRs
gh pr list --label "validation:PASS_HIGH_IMPACT" --json number,title,url \
  --jq '.[] | "- [#\(.number)](\(.url)) \(.title)"' >> "$REVIEW_FILE"

echo >> "$REVIEW_FILE"
echo "---" >> "$REVIEW_FILE"
echo >> "$REVIEW_FILE"
echo "**Action Required:** Review PRs above and merge best candidates." >> "$REVIEW_FILE"
echo >> "$REVIEW_FILE"
echo "**Review Commands:**" >> "$REVIEW_FILE"
echo '```bash' >> "$REVIEW_FILE"
echo "# View specific PR" >> "$REVIEW_FILE"
echo "gh pr view <number> --web" >> "$REVIEW_FILE"
echo >> "$REVIEW_FILE"
echo "# Merge approved PR" >> "$REVIEW_FILE"
echo "gh pr merge <number> --squash --delete-branch" >> "$REVIEW_FILE"
echo '```' >> "$REVIEW_FILE"

echo "📝 Review summary generated: $REVIEW_FILE"
echo

# Post to Team Bus
gh issue comment 216 --body "$(cat <<EOF
## Daily Experiment Cycle Complete

**Date:** $(date -u +%Y-%m-%d)
**Time:** $(date -u +%H:%M:%S) UTC

**Results:**
- Hypotheses Generated: Check queue
- Experiments Dispatched: $EXPERIMENT_PR_COUNT PRs
- PASS: $PASS_COUNT
- PASS_HIGH_IMPACT: $PASS_HIGH_COUNT
- FAIL: $FAIL_COUNT

**Review Summary:** \`$REVIEW_FILE\`

**Monitor:**
- Jules: https://jules.google.com
- PRs: https://github.com/A-iCan/AiCan_2.0/pulls?q=is%3Apr+label%3Aexperiment
EOF
)"

echo
echo "╔════════════════════════════════════════════════════════╗"
echo "║           Daily Cycle Complete                         ║"
echo "║  Next: Human review of PASS/PASS_HIGH_IMPACT PRs       ║"
echo "╚════════════════════════════════════════════════════════╝"
echo
echo "✅ All phases complete"
echo "   Review summary: $REVIEW_FILE"

