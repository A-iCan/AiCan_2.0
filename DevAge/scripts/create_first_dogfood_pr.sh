#!/bin/bash
# Script to push branch and create first dogfood PR
# Run this after the branch is created and committed

set -e

echo "=== Creating First Dogfood PR ==="
echo ""

# Check if we're on the right branch
CURRENT_BRANCH=$(git branch --show-current)
if [ "$CURRENT_BRANCH" != "test/mergeproof-dogfood-first" ]; then
    echo "⚠️  WARNING: Not on test/mergeproof-dogfood-first branch"
    echo "   Current branch: $CURRENT_BRANCH"
    echo "   Switch with: git checkout test/mergeproof-dogfood-first"
    exit 1
fi

echo "✅ On correct branch: $CURRENT_BRANCH"

# Push branch
echo ""
echo "Pushing branch to origin..."
git push -u origin test/mergeproof-dogfood-first

# Create PR
echo ""
echo "Creating PR..."
gh pr create \
  --title "test(mergeproof): first dogfood PR for metrics collection" \
  --body "$(cat <<'PRBODY'
## Purpose
First PR to test MergeProof dogfood metrics collection infrastructure.

## Changes
- Add minimal test file: \`DevAge/mergeproof_notebook/test/first_dogfood_test.md\`
- This PR is for testing metrics collection, not production code

## Metrics Collection
**Reviewer:** Please add the following block to a PR comment:

\`\`\`
[MERGEPROOF_DOGFOOD_METRICS]

total_decisions=5
harmful_decisions=0
notes=Test PR for metrics collection. All suggestions were helpful.
\`\`\`

## Next Steps
1. Add metrics comment block (see above)
2. Run collector: \`python3 scripts/mergeproof_collect_dogfood_metrics.py --repo A-iCan/AiCan_2.0 --label mergeproof-internal --state all --experiment-id mergeproof_dogfood_aican2_repo_v1 --output DevAge/mergeproof_notebook/experiments/aican2_dogfood_v1/metrics.json\`
3. Verify metrics.json generated

## References
- Protocol: \`DevAge/coordination/MERGEPROOF_DOGFOOD_METRICS_PROTOCOL.md\`
- Template: \`DevAge/coordination/MERGEPROOF_FIRST_DOGFOOD_PR_TEMPLATE.md\`
PRBODY
)" \
  --label mergeproof-internal \
  --base main

echo ""
echo "✅ PR created successfully!"
echo ""
echo "Next steps:"
echo "1. Add [MERGEPROOF_DOGFOOD_METRICS] block to PR comment"
echo "2. Run collector script (see PR description)"
echo "3. Verify metrics.json generated"
