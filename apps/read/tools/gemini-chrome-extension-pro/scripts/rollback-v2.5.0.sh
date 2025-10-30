#!/bin/bash
# ROLLBACK TO v2.5.0
# Safety script to revert all v2.5.1 changes if needed
# Run: ./scripts/rollback-v2.5.0.sh

set -e

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔄 ROLLBACK TO v2.5.0"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$ROOT_DIR"

# Backup current state
BACKUP_DIR="backups/v2.5.1_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"

echo "📦 Backing up v2.5.1 to $BACKUP_DIR..."
cp -r src/ "$BACKUP_DIR/" 2>/dev/null || echo "  No src/ to backup"
cp manifest.json "$BACKUP_DIR/"
cp content.js "$BACKUP_DIR/"
cp background.js "$BACKUP_DIR/"
echo "✅ Backup complete"
echo ""

# Rollback changes
echo "🔄 Rolling back changes..."

# 1. Update manifest version
echo "  Reverting manifest.json..."
sed -i.bak 's/"version": "2.5.1"/"version": "2.5.0"/' manifest.json
sed -i.bak 's/"Gemini Storybook Extractor v2.5.1 (MergeProof)"/"Gemini Storybook Extractor v2.5 (Professional)"/' manifest.json

# 2. Remove new modules from content_scripts
sed -i.bak '/"src\/textExtractor.js",/d' manifest.json
sed -i.bak '/"src\/dynamicWait.js",/d' manifest.json

# 3. Revert content.js header
sed -i.bak 's/v2.5.1 (MergeProof with Dynamic Waits & Text Extraction)/v2.0 (Optimized with Page Source Analysis)/' content.js
sed -i.bak 's/\[Gemini Extractor v2.5.1\]/[Gemini Extractor v2]/' content.js

# 4. Remove module initialization from content.js
sed -i.bak '/const textExtractor/d' content.js
sed -i.bak '/const dynamicWait/d' content.js
sed -i.bak '/useDynamicWait: true/d' content.js

# 5. Revert background.js version
sed -i.bak 's/extractorVersion: '\''2.5.1'\''/extractorVersion: '\''2.5.0'\''/' background.js

echo "✅ Files reverted"
echo ""

# Remove backup files
rm -f manifest.json.bak content.js.bak background.js.bak

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ ROLLBACK COMPLETE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Extension is now at v2.5.0"
echo ""
echo "To restore v2.5.1:"
echo "  git checkout manifest.json content.js background.js"
echo "  Or restore from: $BACKUP_DIR/"
echo ""

