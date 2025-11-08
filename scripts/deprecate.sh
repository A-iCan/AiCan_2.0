#!/bin/bash
# deprecate.sh - Move files to .deprecated with manifest
# Usage: ./scripts/deprecate.sh <file> <reason>

set -euo pipefail

if [ $# -lt 2 ]; then
    echo "Usage: $0 <file> <reason>"
    echo "Example: $0 old_script.py '90 days inactive'"
    exit 1
fi

FILE=$1
REASON=$2
DEPRECATED_DIR=".deprecated/$(date +%Y%m%d)"

# Create deprecated directory
mkdir -p "$DEPRECATED_DIR"

# Check if file exists
if [ ! -f "$FILE" ]; then
    echo "Error: File not found: $FILE"
    exit 1
fi

# Move file
echo "Deprecating: $FILE"
echo "Reason: $REASON"
echo "Destination: $DEPRECATED_DIR/"

mv "$FILE" "$DEPRECATED_DIR/"

# Update manifest
echo "$(date -Iseconds) | $FILE | $REASON" >> .deprecated/MANIFEST.txt

# Git operations
git rm "$FILE" 2>/dev/null || echo "File not in git, skipped git rm"
git add .deprecated/MANIFEST.txt 2>/dev/null || echo "Manifest not tracked yet"

echo "✅ File deprecated successfully"

