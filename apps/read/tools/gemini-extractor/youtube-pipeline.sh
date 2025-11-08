#!/bin/bash
# COMPLETE YOUTUBE PIPELINE
# Gemini Storybook → YouTube (One Command)
# Run: ./youtube-pipeline.sh <gemini-url>

set -e

URL="${1:-https://gemini.google.com/share/b3c73940a8ed}"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🚀 COMPLETE YOUTUBE PIPELINE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📌 URL: $URL"
echo ""

# Phase 1: Extract (Playwright)
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📦 PHASE 1: Extraction (Playwright)"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ ! -f "./extract-audio-from-network.mjs" ]; then
  echo "❌ Extractor not found"
  exit 1
fi

# Check if already extracted
if [ -d "COMPLETE-PACKAGE-FINAL/assets" ] && [ "$(ls -A COMPLETE-PACKAGE-FINAL/assets 2>/dev/null | wc -l)" -gt 20 ]; then
  echo "✅ Assets already extracted (skipping)"
else
  echo "🎯 Extracting from Gemini..."
  node extract-audio-from-network.mjs "$URL" || exit 1
fi

# Phase 2: Convert to OpenStoryManifest
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔄 PHASE 2: OpenStoryManifest Conversion"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

node convert-to-openstory.mjs || exit 1

# Phase 3: Generate SRT
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📝 PHASE 3: SRT Caption Generation"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

node generate-srt.mjs || exit 1

# Phase 4: Render MP4
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎬 PHASE 4: MP4 Video Rendering"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if ! command -v ffmpeg &> /dev/null; then
  echo "❌ ffmpeg not found. Install with: brew install ffmpeg"
  echo "⚠️  Skipping MP4 rendering"
else
  ./render-mp4.sh || exit 1
fi

# Summary
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ PIPELINE COMPLETE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📦 Generated Files:"
ls -lh COMPLETE-PACKAGE-FINAL/openstory-manifest.json 2>/dev/null && echo "  ✅ openstory-manifest.json"
ls -lh COMPLETE-PACKAGE-FINAL/captions.srt 2>/dev/null && echo "  ✅ captions.srt"
ls -lh COMPLETE-PACKAGE-FINAL/output.mp4 2>/dev/null && echo "  ✅ output.mp4" || echo "  ⚠️  output.mp4 (ffmpeg required)"
echo ""
echo "🎯 READY FOR YOUTUBE"
echo ""
echo "Manual upload:"
echo "  1. Go to: https://studio.youtube.com"
echo "  2. Click: Create → Upload video"
echo "  3. Select: COMPLETE-PACKAGE-FINAL/output.mp4"
echo "  4. Add captions: Upload → captions.srt"
echo "  5. Set to Private (testing)"
echo "  6. Publish!"
echo ""

