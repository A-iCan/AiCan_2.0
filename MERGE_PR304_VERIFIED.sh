#!/bin/bash
# Merge PR #304 - User approved
# Verified: 18 files, safe, fixes P0 path hardcoding

set -euo pipefail

echo "=========================================================="
echo "🔄 MERGING PR #304 - USER APPROVED"
echo "=========================================================="
echo ""
echo "PR #304: Fix environment-specific path hardcoding"
echo "Files: 18"
echo "Status: CLOSED (reopening and merging)"
echo "Verification: Completed by Claude-Cursor-1"
echo ""

# Step 1: Reopen PR #304
echo "[1/5] Reopening PR #304..."
if gh pr reopen 304 --repo teano-uTTu-9788/AiCan_2.0; then
    echo "✅ PR #304 reopened"
else
    echo "⚠️ Failed to reopen (may already be open or merged)"
fi
echo ""

# Step 2: Verify current state
echo "[2/5] Verifying PR state..."
gh pr view 304 --repo teano-uTTu-9788/AiCan_2.0 --json state,isDraft,mergeable | jq .
echo ""

# Step 3: Merge PR #304
echo "[3/5] Merging PR #304..."
if gh pr merge 304 --repo teano-uTTu-9788/AiCan_2.0 --merge --delete-branch=false; then
    echo "✅ PR #304 merged successfully"
else
    echo "❌ Merge failed - checking status..."
    gh pr view 304 --repo teano-uTTu-9788/AiCan_2.0 --json state,mergedAt
    exit 1
fi
echo ""

# Step 4: Pull changes to local main
echo "[4/5] Pulling merged changes to local main..."
git checkout main
git pull origin main
echo "✅ Local main updated"
echo ""

# Step 5: Verify bus_path.sh exists
echo "[5/5] Verifying bus_path.sh exists in main..."
if [ -f "bus/bus_path.sh" ]; then
    echo "✅ VERIFIED: bus/bus_path.sh exists"
    head -10 bus/bus_path.sh
else
    echo "❌ WARNING: bus/bus_path.sh not found"
    exit 1
fi
echo ""

echo "=========================================================="
echo "✅ PR #304 MERGE COMPLETE"
echo "=========================================================="
echo "Verification: bus_path.sh exists in main branch"
echo "P0-Process Blocker (Comms): RESOLVED"
echo ""
