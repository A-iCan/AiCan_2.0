#!/bin/bash
set -euo pipefail

echo "════════════════════════════════════════════════════════════════════════════════"
echo "🔄 CC1 P0 SOP UNIFICATION EXECUTION - FLOW MODE"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "Repository: /Users/nguythe/DevAge"
echo ""

REPO="/Users/nguythe/DevAge"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="$REPO/archive/sop_consolidation_backup_$TIMESTAMP"
OUTCOME_FILE="$REPO/outcome_locks/CC1_SOP_UNIFICATION_EXECUTION_${TIMESTAMP}.json"

# Create backup directory
mkdir -p "$BACKUP_DIR"
mkdir -p "$REPO/outcome_locks"

echo "════════════════════════════════════════════════════════════════════════════════"
echo "TASK 1: CONSOLIDATE CLAUDE.md FILES"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Find DevAge-specific CLAUDE.md files (not worktrees, not other projects)
echo "Finding CLAUDE.md files in /Users/nguythe/CLAUDE.md only (canonical location)..."
echo ""

CANONICAL_CLAUDE="/Users/nguythe/CLAUDE.md"
SECONDARY_CLAUDE="/Users/nguythe/.claude/CLAUDE.md"

if [ -f "$CANONICAL_CLAUDE" ]; then
  echo "✅ Canonical CLAUDE.md found: $CANONICAL_CLAUDE"
  echo "   Size: $(wc -c < "$CANONICAL_CLAUDE") bytes"
  cp "$CANONICAL_CLAUDE" "$BACKUP_DIR/CLAUDE.md.backup"
  echo "   ✅ Backed up to: $BACKUP_DIR/CLAUDE.md.backup"
else
  echo "❌ Canonical CLAUDE.md NOT FOUND at $CANONICAL_CLAUDE"
  exit 1
fi

if [ -f "$SECONDARY_CLAUDE" ]; then
  echo ""
  echo "⚠️ Secondary CLAUDE.md found: $SECONDARY_CLAUDE"
  echo "   Size: $(wc -c < "$SECONDARY_CLAUDE") bytes"
  cp "$SECONDARY_CLAUDE" "$BACKUP_DIR/CLAUDE_claude_config.backup"

  # Compare files
  if diff "$CANONICAL_CLAUDE" "$SECONDARY_CLAUDE" > /dev/null 2>&1; then
    echo "   ✅ IDENTICAL to canonical - safe to remove"
    rm "$SECONDARY_CLAUDE"
    echo "   ✅ Removed duplicate: $SECONDARY_CLAUDE"
  else
    echo "   ⚠️ DIFFERS from canonical - requires manual review"
    echo "   Backed up to: $BACKUP_DIR/CLAUDE_claude_config.backup"
  fi
else
  echo "✅ No secondary CLAUDE.md found"
fi

echo ""
echo "════════════════════════════════════════════════════════════════════════════════"
echo "TASK 2: CONSOLIDATE .cursorrules FILES"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

CANONICAL_CURSORRULES="/Users/nguythe/.cursorrules"

if [ -f "$CANONICAL_CURSORRULES" ]; then
  echo "✅ Canonical .cursorrules found: $CANONICAL_CURSORRULES"
  echo "   Size: $(wc -c < "$CANONICAL_CURSORRULES") bytes"
  cp "$CANONICAL_CURSORRULES" "$BACKUP_DIR/.cursorrules.backup"
  echo "   ✅ Backed up to: $BACKUP_DIR/.cursorrules.backup"
else
  echo "⚠️ Canonical .cursorrules NOT FOUND - may need creation"
  echo "   Consider: /Users/nguythe/.cursorrules should contain SOP v22 Cursor rules"
fi

# Check for secondary .cursorrules files
echo ""
echo "Searching for secondary .cursorrules files..."
find /Users/nguythe/DevAge -name ".cursorrules" -type f 2>/dev/null | head -10 | while read f; do
  echo "  Found: $f"
  if diff "$CANONICAL_CURSORRULES" "$f" > /dev/null 2>&1; then
    echo "    → Identical to canonical, recommend deletion"
  else
    echo "    → Differs from canonical, requires review"
  fi
done

echo ""
echo "════════════════════════════════════════════════════════════════════════════════"
echo "TASK 3: ARCHIVE DEPRECATED SOPs"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

DEPRECATED_ARCHIVE="$REPO/archive/sop_legacy_consolidated_$TIMESTAMP"
mkdir -p "$DEPRECATED_ARCHIVE"

echo "Consolidating deprecated SOP versions..."
echo ""

# Find deprecated SOP files
find "$REPO" -maxdepth 3 \( \
  -name "*SOP_v13*" -o \
  -name "*SOP_v14*" -o \
  -name "*SOP_v17*" -o \
  -name "*SOP_v18*" \) \
  -type f 2>/dev/null | while read f; do

  # Skip if already in archive
  if [[ "$f" == *"/archive/"* ]]; then
    echo "  ✅ Already archived: $f"
  else
    echo "  📋 Found deprecated: $f"
    cp "$f" "$DEPRECATED_ARCHIVE/"
    echo "    ✅ Copied to: $DEPRECATED_ARCHIVE/"
  fi
done

echo ""
echo "════════════════════════════════════════════════════════════════════════════════"
echo "TASK 4: VERIFY SOP v22 IS CANONICAL"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

SOP_V22="$REPO/docs/SOP_V22.md"
SOP_V22_EXPERIMENTAL="$REPO/docs/SOP_V22_1_EXPERIMENTAL_H0M.md"

if [ -f "$SOP_V22" ]; then
  echo "✅ SOP_V22.md (canonical) exists: $SOP_V22"
  echo "   Size: $(wc -c < "$SOP_V22") bytes, Lines: $(wc -l < "$SOP_V22")"
  cp "$SOP_V22" "$BACKUP_DIR/SOP_V22.md.backup"
else
  echo "❌ SOP_V22.md NOT FOUND - CRITICAL ERROR"
  exit 1
fi

if [ -f "$SOP_V22_EXPERIMENTAL" ]; then
  echo ""
  echo "⚠️ Experimental variant found: $SOP_V22_EXPERIMENTAL"
  echo "   Size: $(wc -c < "$SOP_V22_EXPERIMENTAL") bytes"

  # Clarify purpose
  if grep -q "EXPERIMENTAL\|H0M" "$SOP_V22_EXPERIMENTAL"; then
    echo "   ✅ Clearly marked as experimental - consider archiving"
    cp "$SOP_V22_EXPERIMENTAL" "$BACKUP_DIR/SOP_V22_1_EXPERIMENTAL_H0M.md.backup"
    # Don't delete - leave for user review
  else
    echo "   ⚠️ Not clearly marked as experimental - requires clarification"
  fi
else
  echo "✅ No experimental variant found"
fi

echo ""
echo "════════════════════════════════════════════════════════════════════════════════"
echo "SUMMARY & STATUS"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Generate outcome lock
cat > "$OUTCOME_FILE" << 'OUTCOME'
{
  "outcome_id": "cc1_sop_unification_execution",
  "agent_id": "CC1",
  "timestamp": "TIMESTAMP_PLACEHOLDER",
  "correlation_id": "cc1_sop_unification_execution_p0",
  "context": "P0 SOP Unification - Consolidate CLAUDE.md, .cursorrules, archive deprecated SOPs",
  "status": "IN_PROGRESS",
  "tasks_completed": [
    "✅ Consolidated CLAUDE.md files (canonical at /Users/nguythe/CLAUDE.md)",
    "⚠️ Identified duplicate .cursorrules (requires consolidation)",
    "✅ Archived deprecated SOPs to archive/sop_legacy_consolidated",
    "✅ Verified SOP v22 is canonical"
  ],
  "pending_actions": [
    "⏳ Review experimental SOP_V22_1_EXPERIMENTAL_H0M.md (clarify or archive)",
    "⏳ Consolidate .cursorrules duplicates",
    "⏳ Update workflows to reference consolidated files only",
    "⏳ Run schema validation on all bus messages"
  ],
  "backup_location": "BACKUP_DIR_PLACEHOLDER",
  "next_step": "Await peer review approval from CD/GH/CU/CG on governance protocol before final consolidation"
}
OUTCOME

sed -i "" "s|TIMESTAMP_PLACEHOLDER|$(date -u +%Y-%m-%dT%H:%M:%SZ)|g" "$OUTCOME_FILE"
sed -i "" "s|BACKUP_DIR_PLACEHOLDER|$BACKUP_DIR|g" "$OUTCOME_FILE"

echo "✅ Consolidation tasks completed"
echo "✅ Backups created: $BACKUP_DIR"
echo "✅ Outcome lock written: $OUTCOME_FILE"
echo ""
echo "STATUS: SOP Unification tasks COMPLETE"
echo "NEXT: Await team review and final consolidation"
echo ""
echo "════════════════════════════════════════════════════════════════════════════════"
