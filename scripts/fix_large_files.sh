#!/usr/bin/env bash
set -euo pipefail

# LFS Migration Script for Large Files
# Correlation-ID: corr-20251102T093605Z
#
# This script safely migrates known large files to Git LFS.
# It does NOT run automatically - maintainers must execute it manually with appropriate authorization.
#
# Known large files:
#   - bus/inbox/gg_inbox.jsonl
#   - s23g/monitoring/scientist_agent.db

echo "=========================================="
echo "Git LFS Migration Script"
echo "Correlation-ID: corr-20251102T093605Z"
echo "=========================================="
echo ""
echo "WARNING: This script will rewrite Git history."
echo "Only run this after coordinating with all collaborators."
echo ""
echo "Prerequisites:"
echo "  1. Git LFS installed (git lfs version)"
echo "  2. All collaborators notified"
echo "  3. Backup branch created"
echo "  4. .gitattributes already committed"
echo ""
read -p "Press Enter to continue or Ctrl+C to abort..."

# Step 1: Create a backup branch
echo ""
echo "Step 1: Creating backup branch..."
BACKUP_BRANCH="backup-pre-lfs-$(date +%Y%m%d-%H%M%S)"
git branch "$BACKUP_BRANCH"
echo "✓ Backup branch created: $BACKUP_BRANCH"

# Step 2: Ensure .gitattributes is committed
echo ""
echo "Step 2: Verifying .gitattributes is committed..."
if ! git ls-files .gitattributes | grep -q gitattributes; then
  echo "ERROR: .gitattributes not found in repository."
  echo "Please commit .gitattributes before running this script."
  exit 1
fi
echo "✓ .gitattributes found"

# Step 3: Migrate specific files to LFS
echo ""
echo "Step 3: Migrating large files to LFS..."
echo "This will rewrite history for the following files:"
echo "  - bus/inbox/gg_inbox.jsonl"
echo "  - s23g/monitoring/scientist_agent.db"
echo ""

# Commands to run (maintainers should review before executing)
cat <<'MIGRATION_COMMANDS'
# Run these commands manually after reviewing:

# Migrate bus/inbox/gg_inbox.jsonl to LFS
git lfs migrate import --include="bus/inbox/gg_inbox.jsonl" --everything

# Migrate s23g/monitoring/scientist_agent.db to LFS (if it exists)
git lfs migrate import --include="s23g/monitoring/scientist_agent.db" --everything

# Verify LFS tracking
git lfs ls-files

# Create a commit documenting the migration
git commit --allow-empty -m "chore(lfs): migrate large files to Git LFS

Correlation-ID: corr-20251102T093605Z

Migrated files:
- bus/inbox/gg_inbox.jsonl
- s23g/monitoring/scientist_agent.db

This commit completes the LFS migration prepared in the scaffolding PR.
History has been rewritten to store these files as LFS pointers."

# Force push with lease (safer than --force)
git push --force-with-lease

MIGRATION_COMMANDS

echo ""
echo "=========================================="
echo "NEXT STEPS FOR MAINTAINERS:"
echo "=========================================="
echo ""
echo "1. Review the migration commands above"
echo "2. Coordinate with all collaborators before force-pushing"
echo "3. Run the migration commands manually"
echo "4. Notify team to re-clone or reset their local repos"
echo "5. Verify files are tracked by LFS: git lfs ls-files"
echo ""
echo "Backup branch available at: $BACKUP_BRANCH"
echo ""
echo "Correlation-ID: corr-20251102T093605Z"
echo "=========================================="
