#!/bin/bash
# P0.1 Repository Migration Script
# Replaces remaining A-iCan references with A-iCan
#
# Authority: Standard Operating Procedure v24.1, P0.1 directive
# Team Bus: Issue #216
# Correlation ID: cursor-2-manual-migration-1762387079

set -e  # Exit on error

REPO_ROOT="/Users/nguythe/DevAge"
OLD_REF="A-iCan"
NEW_REF="A-iCan"

echo "════════════════════════════════════════════════════════════"
echo "🚀 P0.1 REPOSITORY MIGRATION (Manual)"
echo "════════════════════════════════════════════════════════════"
echo ""
echo "Pattern: $OLD_REF → $NEW_REF"
echo "Root: $REPO_ROOT"
echo ""

# Count before
BEFORE=$(grep -r "$OLD_REF" "$REPO_ROOT" \
  --exclude-dir=.git \
  --exclude-dir=node_modules \
  --exclude-dir=__pycache__ \
  --exclude-dir=archive \
  2>/dev/null | wc -l | tr -d ' ')

echo "References before: $BEFORE"
echo ""

if [ "$BEFORE" -eq 0 ]; then
  echo "✅ No references found - migration already complete!"
  exit 0
fi

echo "Finding all files with old references..."
FILES=$(grep -rl "$OLD_REF" "$REPO_ROOT" \
  --exclude-dir=.git \
  --exclude-dir=node_modules \
  --exclude-dir=__pycache__ \
  --exclude-dir=archive \
  2>/dev/null || true)

if [ -z "$FILES" ]; then
  echo "✅ No files found - migration complete!"
  exit 0
fi

FILE_COUNT=$(echo "$FILES" | wc -l | tr -d ' ')
echo "Files to update: $FILE_COUNT"
echo ""

# Create backup
BACKUP_DIR="/tmp/migration_backup_$(date +%s)"
mkdir -p "$BACKUP_DIR"
echo "Backup directory: $BACKUP_DIR"
echo ""

# Process each file
UPDATED=0
FAILED=0

echo "Processing files..."
while IFS= read -r file; do
  if [ -f "$file" ]; then
    # Create backup
    BACKUP_FILE="$BACKUP_DIR/$(echo "$file" | sed 's|/|_|g')"
    cp "$file" "$BACKUP_FILE"
    
    # Replace in-place (macOS compatible)
    if sed -i '' "s|$OLD_REF|$NEW_REF|g" "$file" 2>/dev/null; then
      echo "  ✅ $file"
      ((UPDATED++))
    else
      echo "  ❌ $file (failed)"
      ((FAILED++))
      # Restore from backup on failure
      cp "$BACKUP_FILE" "$file"
    fi
  fi
done <<< "$FILES"

echo ""
echo "════════════════════════════════════════════════════════════"
echo "📊 MIGRATION RESULTS"
echo "════════════════════════════════════════════════════════════"

# Count after
AFTER=$(grep -r "$OLD_REF" "$REPO_ROOT" \
  --exclude-dir=.git \
  --exclude-dir=node_modules \
  --exclude-dir=__pycache__ \
  --exclude-dir=archive \
  2>/dev/null | wc -l | tr -d ' ')

echo "Files updated: $UPDATED"
echo "Files failed: $FAILED"
echo "References before: $BEFORE"
echo "References after: $AFTER"
echo "References replaced: $((BEFORE - AFTER))"
echo "Backup location: $BACKUP_DIR"
echo ""

if [ "$AFTER" -eq 0 ]; then
  echo "✅ MIGRATION 100% COMPLETE"
  echo "   All $OLD_REF references replaced with $NEW_REF"
  exit 0
else
  echo "⚠️  MIGRATION INCOMPLETE"
  echo "   $AFTER references remaining (may be in excluded directories)"
  exit 1
fi

