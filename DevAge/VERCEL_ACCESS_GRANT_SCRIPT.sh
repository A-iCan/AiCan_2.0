#!/bin/bash

##############################################################################
# VERCEL TEAM ACCESS GRANT SCRIPT
# Purpose: Add GitHub bot to Vercel team to unblock YouTube MVP deployment
# Action Required: Team member with Vercel admin access must run this
# Time Required: 5 minutes
# Impact: Unlocks YouTube MVP revenue launch (15-20 min to production)
##############################################################################

set -e

echo "=========================================="
echo "VERCEL TEAM ACCESS GRANT PROCEDURE"
echo "=========================================="
echo ""
echo "⚠️  IMPORTANT: You must be a team member with Vercel admin access"
echo ""
echo "GitHub Bot Account to Add:"
echo "  Username: teano-uTTu-9788"
echo "  Email: 217684658+teano-uTTu-9788@users.noreply.github.com"
echo ""
echo "Vercel Team to Update:"
echo "  Team: uttu-9788"
echo ""
echo "=========================================="
echo ""

# Option 1: Verify Vercel CLI is available
echo "STEP 1: Verify Vercel CLI access"
if command -v vercel &> /dev/null; then
    echo "✅ Vercel CLI found"
    VERCEL_CMD="vercel"
elif [ -f "/Users/nguythe/.nvm/versions/node/v24.4.1/bin/vercel" ]; then
    echo "✅ Vercel CLI found at NVM location"
    VERCEL_CMD="/Users/nguythe/.nvm/versions/node/v24.4.1/bin/vercel"
else
    echo "❌ Vercel CLI not found. Please install it:"
    echo "   npm install -g vercel"
    exit 1
fi

echo ""
echo "STEP 2: Check Vercel authentication"
if $VERCEL_CMD whoami &> /dev/null; then
    VERCEL_USER=$($VERCEL_CMD whoami 2>/dev/null | tail -1)
    echo "✅ Authenticated as: $VERCEL_USER"
else
    echo "⚠️  Not authenticated to Vercel. Please run:"
    echo "   $VERCEL_CMD login"
    exit 1
fi

echo ""
echo "=========================================="
echo "PROCEDURE: Add GitHub bot to Vercel team"
echo "=========================================="
echo ""
echo "You have THREE options:"
echo ""
echo "OPTION A (FASTEST - Recommended):"
echo "  1. Open: https://vercel.com/dashboard"
echo "  2. Go to: Team Settings → Members"
echo "  3. Click: Invite Member"
echo "  4. Enter: teano-uTTu-9788"
echo "  5. Assign Role: Developer (or higher)"
echo "  6. Click: Send Invite"
echo ""
echo "OPTION B (Via CLI - if you have permissions):"
echo "  $VERCEL_CMD teams add teano-uTTu-9788"
echo ""
echo "OPTION C (Direct dashboard link):"
echo "  https://vercel.com/account/team/uttu-9788/settings/members"
echo ""
echo "=========================================="
echo ""
echo "⏱️  TIMING:"
echo "  - Team action: 5 minutes"
echo "  - Vercel deployment: 2-3 minutes"
echo "  - Canary test: 3-5 minutes"
echo "  - Total to revenue: ~10 minutes"
echo ""
echo "=========================================="
echo ""

# After team member completes action
read -p "Have you completed the team action above? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "❌ Action cancelled. Please complete the steps above and try again."
    exit 1
fi

echo ""
echo "✅ Recording team action completion..."
echo ""

# Post completion to coordination bus
BUS_FILE="/Users/nguythe/DevAge/bus/message_bus.jsonl"
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")

cat >> "$BUS_FILE" << EOF
{"from": "TEAM_MEMBER", "to": "CC2,CG,ALL", "type": "TEAM_ACTION_COMPLETE", "priority": "P0", "sop": "v22", "ts": "$TIMESTAMP", "stream": "coordination", "correlation_id": "team-vercel-access-grant-complete", "payload": {"action": "VERCEL_TEAM_ACCESS_GRANTED", "github_bot": "teano-uTTu-9788", "vercel_team": "uttu-9788", "status": "COMPLETE", "timestamp": "$TIMESTAMP", "next_action": "CC2 to execute: vercel deploy --prod"}}
EOF

echo "✅ Completion recorded to coordination bus"
echo ""
echo "=========================================="
echo "NEXT STEPS: CC2 will now automatically:"
echo "  1. Execute: vercel deploy --prod"
echo "  2. Run canary test with production render-service"
echo "  3. Report YouTube MVP launch to CG"
echo "=========================================="
echo ""
echo "🚀 YouTube MVP deployment pipeline ACTIVATED!"
echo ""
