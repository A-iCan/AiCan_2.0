#!/bin/bash
# Fix Cursor Cache - Run this script to clear corrupted Cursor cache

echo "🔧 Fixing Cursor cache issue..."

# Step 1: Check if Cursor is running
if pgrep -x "Cursor" > /dev/null; then
    echo "❌ ERROR: Cursor is still running!"
    echo "Please QUIT Cursor completely first (Cmd+Q), then run this script again."
    exit 1
fi

echo "✅ Cursor is not running"

# Step 2: Backup and clear workspace state
WORKSPACE_STATE="$HOME/Library/Application Support/Cursor/User/workspaceStorage"
if [ -d "$WORKSPACE_STATE" ]; then
    echo "📦 Clearing workspace state cache..."
    mv "$WORKSPACE_STATE" "$WORKSPACE_STATE.backup.$(date +%s)" 2>/dev/null || true
    echo "✅ Workspace state cleared (backup created)"
fi

# Step 3: Clear code cache
CODE_CACHE="$HOME/Library/Application Support/Cursor/Code Cache"
if [ -d "$CODE_CACHE" ]; then
    echo "📦 Clearing code cache..."
    rm -rf "$CODE_CACHE"
    echo "✅ Code cache cleared"
fi

# Step 4: Clear CachedData
CACHED_DATA="$HOME/Library/Application Support/Cursor/CachedData"
if [ -d "$CACHED_DATA" ]; then
    echo "📦 Clearing cached data..."
    find "$CACHED_DATA" -name "index" -delete 2>/dev/null || true
    echo "✅ Cached data cleared"
fi

# Step 5: Clear GPUCache
GPU_CACHE="$HOME/Library/Application Support/Cursor/GPUCache"
if [ -d "$GPU_CACHE" ]; then
    echo "📦 Clearing GPU cache..."
    rm -rf "$GPU_CACHE"
    echo "✅ GPU cache cleared"
fi

echo ""
echo "✨ Cache cleared successfully!"
echo ""
echo "📋 Next steps:"
echo "1. Start Cursor"
echo "2. Open workspace: /Users/nguythe/DevAge"
echo "3. Wait 30 seconds for re-indexing"
echo "4. Try chat again"
echo ""
echo "If still failing, check Cursor settings:"
echo "  - Settings → Features → Cursor Tab → Make sure it's enabled"
echo "  - Try switching AI model in chat settings"

