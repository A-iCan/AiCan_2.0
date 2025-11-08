#!/bin/bash
# QUICK TEST SCRIPT
# Runs all automated validations before browser testing

set -e

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🧪 QUICK TEST SUITE (Pre-Browser Validation)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$ROOT_DIR"

# Test 1: Syntax validation
echo "📝 Test 1: Syntax Validation"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
node --check background.js && echo "✅ background.js" || exit 1
node --check content.js && echo "✅ content.js" || exit 1
node --check popup.js && echo "✅ popup.js" || exit 1
node --check src/textExtractor.js && echo "✅ textExtractor.js" || exit 1
node --check src/dynamicWait.js && echo "✅ dynamicWait.js" || exit 1
node --check src/audioDuration.js && echo "✅ audioDuration.js" || exit 1
echo ""

# Test 2: JSON validation
echo "📋 Test 2: JSON Validation"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
jq empty manifest.json && echo "✅ manifest.json" || exit 1
echo ""

# Test 3: Unit tests
echo "🧪 Test 3: Automated Unit Tests"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
node test/test-modules.mjs && echo "✅ All unit tests passed" || exit 1
echo ""

# Test 4: Manifest version check
echo "🔢 Test 4: Version Check"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
MANIFEST_VERSION=$(jq -r '.version' manifest.json)
echo "Extension version: $MANIFEST_VERSION"

if [ "$MANIFEST_VERSION" = "2.5.1" ]; then
  echo "✅ Version is 2.5.1 (MergeProof)"
else
  echo "⚠️  Version is $MANIFEST_VERSION (expected 2.5.1)"
fi
echo ""

# Test 5: File structure
echo "📁 Test 5: File Structure"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
REQUIRED_FILES=(
  "background.js"
  "content.js"
  "popup.js"
  "popup.html"
  "manifest.json"
  "src/textExtractor.js"
  "src/dynamicWait.js"
  "src/audioDuration.js"
  "README.md"
  "CHANGELOG.md"
)

for file in "${REQUIRED_FILES[@]}"; do
  if [ -f "$file" ]; then
    echo "✅ $file"
  else
    echo "❌ Missing: $file"
    exit 1
  fi
done
echo ""

# Test 6: Documentation presence
echo "📚 Test 6: Documentation Check"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
DOCS=(
  "END_TO_END_TEST_GUIDE.md"
  "YOUTUBE_SRT_VALIDATION.md"
  "MERGEPROOF_REMEDIATION_P0.md"
  "CRITICAL_CODE_PATCHES.md"
)

for doc in "${DOCS[@]}"; do
  if [ -f "$doc" ]; then
    echo "✅ $doc"
  else
    echo "⚠️  Missing: $doc (optional)"
  fi
done
echo ""

# Summary
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ ALL AUTOMATED TESTS PASSED"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "🎯 READY FOR BROWSER TESTING"
echo ""
echo "Next steps:"
echo "1. Load extension in Chrome (chrome://extensions)"
echo "2. Navigate to Gemini storybook URL"
echo "3. Click 'Start Capture'"
echo "4. Validate output with: node scripts/validate-manifest.mjs <path-to-manifest.json>"
echo ""

