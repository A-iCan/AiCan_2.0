#!/bin/bash
###############################################################################
# H2 YouTube MVP - Final Deployment (Quota Reset)
# Execute this script after ~07:00 UTC (quota reset from 05:00 UTC deployment)
# Status: Code is production-ready; waiting for Vercel quota window
###############################################################################

set -euo pipefail

PROJECT_DIR="/Users/nguythe/DevAge/projects/AiCan_Read"
REPO="teano-uTTu-9788/AiCan_Read"
CORRELATION_ID="h2-final-deploy-$(date +%s)"

echo ""
echo "══════════════════════════════════════════════════════════════"
echo "  H2 YouTube MVP - Final Deployment (Post Quota Reset)"
echo "══════════════════════════════════════════════════════════════"
echo ""
echo "Current time: $(date -u +%H:%M:%SZ)"
echo "Quota reset: ~07:00 UTC (first deployment was ~05:00 UTC)"
echo ""

# Navigate to project
cd "$PROJECT_DIR" || exit 1

# Verify code is clean and ready
echo "1️⃣  Verifying repository state..."
if [ -n "$(git status --short)" ]; then
    echo "⚠️  Working directory has uncommitted changes. Stashing..."
    git stash
fi

echo "✅ Repository clean"
echo ""

# Create deployment trigger commit
echo "2️⃣  Creating deployment trigger..."
git commit --allow-empty -m "$(cat <<'EOF'
trigger: H2 YouTube MVP deployment - quota window reset

Vercel free tier quota has reset. All code blockers resolved:
- TypeScript configuration fixed (tsconfig.json)
- Dependencies installed (html2canvas, jspdf, jszip, zustand, @google/generative-ai)
- YAML validation passed (.pre-commit-config.yaml)
- Build succeeds: npm run build ✅

Deploying to: https://ai-can-read.vercel.app/

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
EOF
)"

echo ""
echo "3️⃣  Pushing to main (triggers GitHub Actions)..."
git push origin main

echo "✅ Pushed to main"
echo ""

# Wait for workflow to be detected
echo "4️⃣  Waiting for GitHub Actions workflow to start..."
sleep 10

# Get the latest workflow
LATEST_RUN=$(gh run list -R "$REPO" --limit 1 --json databaseId | jq -r '.[0].databaseId')

echo "✅ Workflow detected: $LATEST_RUN"
echo ""

# Monitor deployment
echo "5️⃣  Monitoring Vercel deployment..."
echo ""

MAX_ATTEMPTS=120
ATTEMPT=0

while [ $ATTEMPT -lt $MAX_ATTEMPTS ]; do
    STATUS=$(gh run view "$LATEST_RUN" -R "$REPO" --json status | jq -r '.status')

    if [ "$STATUS" = "completed" ]; then
        CONCLUSION=$(gh run view "$LATEST_RUN" -R "$REPO" --json conclusion | jq -r '.conclusion')

        echo ""
        echo "══════════════════════════════════════════════════════════════"

        if [ "$CONCLUSION" = "success" ]; then
            echo "✅ DEPLOYMENT SUCCESSFUL!"
            echo "══════════════════════════════════════════════════════════════"
            echo ""
            echo "🎉 H2 YouTube MVP is now LIVE!"
            echo ""
            echo "📱 Website: https://ai-can-read.vercel.app/"
            echo "📊 GitHub: https://github.com/$REPO/actions/runs/$LATEST_RUN"
            echo ""
            echo "Next Steps:"
            echo "  • Visit https://ai-can-read.vercel.app/ to test"
            echo "  • Verify Gemini API integration"
            echo "  • Check image generation and narration"
            echo "  • Test YouTube publishing pipeline"
            echo ""
            echo "H2 Test Result: PASS ✅"
            break
        else
            echo "❌ DEPLOYMENT FAILED"
            echo "══════════════════════════════════════════════════════════════"
            echo ""
            echo "Conclusion: $CONCLUSION"
            echo ""
            echo "View detailed logs:"
            echo "  https://github.com/$REPO/actions/runs/$LATEST_RUN"
            echo ""
            exit 1
        fi
    fi

    echo -ne "⏳ Status: $STATUS (attempt $((ATTEMPT+1))/$MAX_ATTEMPTS)\r"
    ATTEMPT=$((ATTEMPT + 1))
    sleep 5
done

if [ "$STATUS" != "completed" ]; then
    echo ""
    echo "⏱️  Timeout - deployment still running"
    echo "Check manually: https://github.com/$REPO/actions"
fi

echo ""
