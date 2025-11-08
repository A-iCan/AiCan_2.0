#!/bin/bash
# System Cleanup and Google Drive Archive Script
# Archives large files/directories to Google Drive and cleans up local copies

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
ARCHIVE_SCRIPT="$SCRIPT_DIR/archive_to_gdrive.py"

echo "╔══════════════════════════════════════════════════════════╗"
echo "║     🧹 SYSTEM CLEANUP & GOOGLE DRIVE ARCHIVE              ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Check disk space
echo "📊 Current disk usage:"
df -h "$PROJECT_ROOT" | tail -1
echo ""

# Large directories to archive
ARCHIVE_TARGETS=(
    "bus:DevAge Archive/bus"
    "projects:DevAge Archive/projects"
    "archive:DevAge Archive/archive"
)

# Check for rclone or pydrive
if command -v rclone &> /dev/null; then
    echo "✅ rclone found"
    UPLOAD_METHOD="rclone"
elif python3 -c "import pydrive2" 2>/dev/null; then
    echo "✅ PyDrive2 found"
    UPLOAD_METHOD="pydrive"
else
    echo "❌ No Google Drive upload method found"
    echo ""
    echo "Install one of:"
    echo "  • rclone: brew install rclone && rclone config"
    echo "  • PyDrive2: pip install PyDrive2"
    exit 1
fi

echo ""
echo "📋 Archive targets:"
for target in "${ARCHIVE_TARGETS[@]}"; do
    IFS=':' read -r source dest <<< "$target"
    source_path="$PROJECT_ROOT/$source"
    if [ -d "$source_path" ] || [ -f "$source_path" ]; then
        size=$(du -sh "$source_path" 2>/dev/null | cut -f1)
        echo "   • $source → $dest ($size)"
    fi
done

echo ""
read -p "Continue with archive? (y/N): " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Cancelled."
    exit 0
fi

# Archive each target
for target in "${ARCHIVE_TARGETS[@]}"; do
    IFS=':' read -r source dest <<< "$target"
    source_path="$PROJECT_ROOT/$source"
    
    if [ ! -d "$source_path" ] && [ ! -f "$source_path" ]; then
        echo "⚠️  Skipping $source (not found)"
        continue
    fi
    
    echo ""
    echo "📦 Archiving: $source"
    python3 "$ARCHIVE_SCRIPT" \
        --source "$source_path" \
        --target "$dest" \
        --method "$UPLOAD_METHOD" \
        --keep-archive || echo "⚠️  Archive failed for $source"
done

echo ""
echo "✅ Cleanup complete!"
echo ""
echo "📊 Final disk usage:"
df -h "$PROJECT_ROOT" | tail -1

