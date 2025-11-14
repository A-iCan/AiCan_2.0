#!/bin/bash
# Monitor Jules Bot PRs for BSX App
# Agent: Cursor 2
# Supporting: Claude Code 2
# Authority: SOP v24.1

echo "=== JULES BOT PR MONITORING - BSX APP ==="
echo "Monitoring: Pull Requests from app/google-labs-jules with [BSX] prefix"
echo "Expected: 10 PRs total"
echo "Started: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo ""

# Load manifest
MANIFEST="/Users/nguythe/DevAge/blackjack-multiplayer-ais/binh-xap-sam/jules_bsx_dispatch_manifest.json"
if [ -f "$MANIFEST" ]; then
    EXPECTED=$(jq -r '.successful' "$MANIFEST")
    echo "Expected PRs: $EXPECTED (from manifest)"
else
    EXPECTED=10
    echo "Expected PRs: $EXPECTED (default)"
fi
echo ""

# Monitor loop
INTERVAL=30
MAX_WAIT=900  # 15 minutes
ELAPSED=0

while [ $ELAPSED -lt $MAX_WAIT ]; do
    echo "[$ELAPSED s] Checking for Jules PRs..."
    
    # Get Jules PRs
    PRS=$(gh pr list -R A-iCan/AiCan_2.0 --author "app/google-labs-jules" --json number,title,createdAt --jq '. | map(select(.title | contains("[BSX]")))')
    PR_COUNT=$(echo "$PRS" | jq '. | length')
    
    echo "  Found: $PR_COUNT/$EXPECTED PRs"
    
    if [ "$PR_COUNT" -ge "$EXPECTED" ]; then
        echo ""
        echo "✅ ALL EXPECTED PRS ARRIVED!"
        echo ""
        echo "$PRS" | jq -r '.[] | "  PR #\(.number): \(.title)"'
        echo ""
        break
    elif [ "$PR_COUNT" -gt 0 ]; then
        echo "  Latest PRs:"
        echo "$PRS" | jq -r '.[] | "    PR #\(.number): \(.title)"' | head -3
    fi
    
    # Wait before next check
    if [ $ELAPSED -lt $MAX_WAIT ]; then
        sleep $INTERVAL
        ELAPSED=$((ELAPSED + INTERVAL))
    fi
    echo ""
done

if [ "$PR_COUNT" -lt "$EXPECTED" ]; then
    echo "⚠️ TIMEOUT: Only $PR_COUNT/$EXPECTED PRs arrived after ${MAX_WAIT}s"
    echo "   Check Jules sessions status or wait longer"
else
    echo "🎉 SUCCESS: All $EXPECTED Jules PRs created!"
fi

echo ""
echo "=== MONITORING COMPLETE ==="
echo "Ended: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo ""
echo "Review PRs:"
echo "  gh pr list -R A-iCan/AiCan_2.0 --author app/google-labs-jules"
echo ""
echo "Enable auto-merge (if not already):"
echo "  gh workflow run jules-auto-merge.yml -R A-iCan/AiCan_2.0"

