#!/usr/bin/env bash
# Fix large files by preparing Git LFS tracking and documenting safe local migration steps.
# USAGE (local): chmod +x scripts/fix_large_files.sh && ./scripts/fix_large_files.sh <feature-branch>
# NOTE: This script does NOT run git lfs migrate automatically. It prepares the branch and commit.
set -euo pipefail

BRANCH="${1:-$(git rev-parse --abbrev-ref HEAD)}"
TIMESTAMP="20251102T093605Z"
BACKUP_BRANCH="backup/${BRANCH}-before-lfs-${TIMESTAMP}"
CORRELATION_ID="corr-20251102T093605Z"

echo "Preparing LFS migration scaffolding on branch: ${BRANCH}"
echo "Creating backup branch: ${BACKUP_BRANCH}"
git checkout -b "${BACKUP_BRANCH}"

# Ensure working tree clean
if [ -n "$(git status --porcelain)" ]; then
  echo "Working tree is not clean. Stash or commit changes and re-run."
  exit 1
fi

git checkout "${BRANCH}"

# Ensure git-lfs installed locally
echo "Ensure git-lfs is installed: git lfs install --local"
git lfs install --local || true

# Track the specific problematic files (exact paths)
git lfs track "bus/inbox/gg_inbox.jsonl"
git lfs track "s23g/monitoring/scientist_agent.db"

# Add .gitattributes and commit the tracking file
git add .gitattributes
git commit -m "chore(repo): add git-lfs tracking for known large files

Correlation-ID: ${CORRELATION_ID}
Verification: git lfs track && git lfs ls-files
Issue: Fix GH push blocker due to files >100MB"

echo "Scaffolding committed. Next steps (run locally when ready):"
echo ""
echo "1) Inspect current state:"
echo "   git status"
echo "   git rev-parse --abbrev-ref HEAD"
echo ""
echo "2) OPTIONAL: create a fresh backup branch if you didn't use this script:"
echo "   git checkout -b backup/${BRANCH}-pre-migration-${TIMESTAMP}"
echo ""
echo "3) Run the migration to move file history into LFS (this rewrites history):"
echo "   git lfs migrate import --include=\"bus/inbox/gg_inbox.jsonl,s23g/monitoring/scientist_agent.db\""
echo ""
echo "4) Cleanup reflog and gc:"
echo "   git reflog expire --expire=now --all"
echo "   git gc --prune=now --aggressive"
echo ""
echo "5) Fetch remote and rebase/merge as required to reconcile divergence:"
echo "   git fetch origin"
echo "   git rebase origin/main   # or merge, per your workflow"
echo ""
echo "6) When ready, push with caution (force-with-lease):"
echo "   git push origin ${BRANCH} --force-with-lease"
echo ""
echo "IMPORTANT:"
echo "- Migration rewrites history. Coordinate with collaborators; they must rebase."
echo "- Keep the backup branch (created above) until you confirm remote state is stable."
echo "- Correlation-ID: ${CORRELATION_ID}"
