#!/bin/bash
# Execute GG's P0 tasks - User approved
# Framework: P0-first, verify blockers, find solutions

set -euo pipefail

echo "=================================================="
echo "🎯 EXECUTING GG'S P0 TASKS (USER APPROVED)"
echo "=================================================="
echo ""

# --- TASK 1: VERIFY P0 BLOCKER A (API 404) ---
echo "[TASK 1] Verifying P0 Blocker A - API 404"
echo "---------------------------------------------------"
echo ""

echo "Testing: http://localhost:4820/api/pipeline"
API_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:4820/api/pipeline 2>/dev/null || echo "000")
echo "Result: HTTP $API_STATUS"

if [ "$API_STATUS" = "404" ]; then
    echo "❌ CONFIRMED: API endpoint is 404 (P0 blocker verified)"
elif [ "$API_STATUS" = "000" ]; then
    echo "❌ CONFIRMED: API endpoint not reachable (service not running)"
    echo "Checking if port 4820 is listening..."
    lsof -i :4820 || echo "❌ No process listening on port 4820"
elif [ "$API_STATUS" = "200" ] || [ "$API_STATUS" = "201" ]; then
    echo "✅ API endpoint is working (blocker resolved?)"
else
    echo "⚠️  Unexpected status: $API_STATUS"
fi

echo ""
echo "Checking for related processes..."
ps aux | grep -E "4820|pipeline|extraction-server" | grep -v grep || echo "No related processes found"

echo ""
echo ""

# --- TASK 2: SEARCH FOR NEW VIDEO CONTENT ---
echo "[TASK 2] Searching for 'Grateful Grove Gathering' content"
echo "---------------------------------------------------"
echo ""

echo "Searching DevAge for 'Grateful Grove' or 'grateful.*grove'..."
GROVE_FILES=$(find /Users/nguythe/DevAge -name "*.json" -o -name "*.md" 2>/dev/null | xargs grep -l -i "grateful.*grove" 2>/dev/null | head -10 || echo "")

if [ -n "$GROVE_FILES" ]; then
    echo "✅ Found files mentioning 'Grateful Grove':"
    echo "$GROVE_FILES"
    echo ""
    echo "Checking content of first match..."
    FIRST_FILE=$(echo "$GROVE_FILES" | head -1)
    if [ -f "$FIRST_FILE" ]; then
        echo "File: $FIRST_FILE"
        grep -i -C 3 "grateful.*grove" "$FIRST_FILE" 2>/dev/null | head -20
    fi
else
    echo "❌ No files found with 'Grateful Grove' content"
fi

echo ""
echo ""

# --- TASK 3: CHECK VIDEO RENDERING CAPABILITY ---
echo "[TASK 3] Checking video rendering capability"
echo "---------------------------------------------------"
echo ""

echo "Looking for video rendering scripts..."
RENDER_SCRIPTS=$(find /Users/nguythe/DevAge -name "*render*.sh" -o -name "*video*.sh" -o -name "*ffmpeg*.sh" 2>/dev/null | head -10)

if [ -n "$RENDER_SCRIPTS" ]; then
    echo "✅ Found rendering scripts:"
    echo "$RENDER_SCRIPTS"
else
    echo "⚠️  No rendering scripts found"
fi

echo ""
echo "Checking for FFmpeg (required for video rendering)..."
if command -v ffmpeg >/dev/null 2>&1; then
    echo "✅ FFmpeg installed: $(ffmpeg -version | head -1)"
else
    echo "❌ FFmpeg not installed (required for video rendering)"
fi

echo ""
echo "Checking for Puppeteer/Node (required for browser rendering)..."
if command -v node >/dev/null 2>&1; then
    echo "✅ Node.js installed: $(node --version)"
else
    echo "❌ Node.js not installed"
fi

echo ""
echo ""

# --- TASK 4: SUMMARIZE FINDINGS ---
echo "[TASK 4] Summary of P0 Blocker Status"
echo "---------------------------------------------------"
echo ""

echo "P0 BLOCKER A (API 404):"
if [ "$API_STATUS" = "404" ] || [ "$API_STATUS" = "000" ]; then
    echo "  Status: ❌ BLOCKED"
    echo "  Issue: API endpoint not reachable"
    echo "  Action: Need to start extraction-server.mjs or fix route"
else
    echo "  Status: ✅ RESOLVED"
fi

echo ""
echo "P0 BLOCKER B (Video Render):"
if [ -n "$GROVE_FILES" ]; then
    echo "  Status: ⚠️  PARTIAL - Content found, need to verify format"
    echo "  Next: Check if JSON is valid StoryPlan format"
else
    echo "  Status: ❌ BLOCKED"
    echo "  Issue: Cannot find 'Grateful Grove' content"
    echo "  Action: Need to confirm with Cursor2 or locate source"
fi

echo ""
echo "=================================================="
echo "✅ GG'S P0 TASK EXECUTION COMPLETE"
echo "=================================================="
echo ""

