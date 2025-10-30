#!/bin/bash
# MP4 VIDEO RENDERER
# Renders MP4 from images + audio + captions
# Requires: ffmpeg

set -e

OUTPUT_DIR="./COMPLETE-PACKAGE-FINAL"
MANIFEST="$OUTPUT_DIR/openstory-manifest.json"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎬 MP4 VIDEO RENDERER"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Check ffmpeg
if ! command -v ffmpeg &> /dev/null; then
  echo "❌ ffmpeg not found. Install with: brew install ffmpeg"
  exit 1
fi
echo "✅ ffmpeg found"

# Check manifest
if [ ! -f "$MANIFEST" ]; then
  echo "❌ Manifest not found: $MANIFEST"
  echo "   Run: node convert-to-openstory.mjs first"
  exit 1
fi
echo "✅ Manifest found"

cd "$OUTPUT_DIR"

# Extract slide count
SLIDE_COUNT=$(jq '.slides | length' openstory-manifest.json)
echo "✅ Slides: $SLIDE_COUNT"

# Step 1: Create image concat file
echo ""
echo "📋 Step 1: Preparing image sequence..."
rm -f images.txt

for i in $(seq 1 $SLIDE_COUNT); do
  IMAGE_NUM=$(printf "%02d" $i)
  DURATION=$(jq -r ".slides[$((i-1))].audioDuration // 4.0" openstory-manifest.json)
  
  if [ -f "assets/image_$IMAGE_NUM.png" ]; then
    echo "file 'assets/image_$IMAGE_NUM.png'" >> images.txt
    echo "duration $DURATION" >> images.txt
    echo "  ✅ Image $IMAGE_NUM: ${DURATION}s"
  fi
done

# Add last image again (ffmpeg concat requirement)
LAST_IMAGE=$(printf "%02d" $SLIDE_COUNT)
echo "file 'assets/image_$LAST_IMAGE.png'" >> images.txt

echo "✅ Image sequence ready"

# Step 2: Create audio concat file
echo ""
echo "🔊 Step 2: Concatenating audio..."
rm -f audio.txt

for i in $(seq 1 $SLIDE_COUNT); do
  AUDIO_NUM=$(printf "%02d" $i)
  if [ -f "assets/audio_$AUDIO_NUM.ogg" ]; then
    echo "file 'assets/audio_$AUDIO_NUM.ogg'" >> audio.txt
    echo "  ✅ Audio $AUDIO_NUM"
  fi
done

# Concatenate audio
ffmpeg -f concat -safe 0 -i audio.txt -c copy audio_combined.ogg -y 2>&1 | grep -E "Duration|size=" || true
echo "✅ Audio concatenated"

# Step 3: Create video from images
echo ""
echo "🎬 Step 3: Creating video from images..."

ffmpeg -f concat -safe 0 -i images.txt \
  -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2" \
  -vsync vfr -pix_fmt yuv420p \
  video_silent.mp4 -y 2>&1 | grep -E "Duration|frame=|size=" | tail -3 || true

echo "✅ Silent video created"

# Step 4: Combine video + audio
echo ""
echo "🎵 Step 4: Adding audio to video..."

ffmpeg -i video_silent.mp4 -i audio_combined.ogg \
  -c:v copy -c:a aac -b:a 192k \
  -shortest \
  output.mp4 -y 2>&1 | grep -E "Duration|size=" | tail -2 || true

echo "✅ Final video created"

# Step 5: Add captions (optional - hardcoded into video)
if [ -f "captions.srt" ]; then
  echo ""
  echo "💬 Step 5: Adding captions (hardcoded)..."
  
  ffmpeg -i output.mp4 -vf "subtitles=captions.srt" \
    -c:a copy \
    output_with_captions.mp4 -y 2>&1 | grep -E "Duration|size=" | tail -2 || true
  
  echo "✅ Video with hardcoded captions created"
fi

# Cleanup temp files
rm -f images.txt audio.txt audio_combined.ogg video_silent.mp4

# Summary
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ MP4 RENDERING COMPLETE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if [ -f "output.mp4" ]; then
  SIZE=$(du -h output.mp4 | cut -f1)
  echo "📹 Output: output.mp4 ($SIZE)"
  echo "📄 Captions: captions.srt (separate file)"
  
  if [ -f "output_with_captions.mp4" ]; then
    SIZE_CAP=$(du -h output_with_captions.mp4 | cut -f1)
    echo "📹 With captions: output_with_captions.mp4 ($SIZE_CAP)"
  fi
  
  echo ""
  echo "🎯 READY FOR YOUTUBE UPLOAD"
  echo ""
  echo "Upload files:"
  echo "  1. output.mp4 (video)"
  echo "  2. captions.srt (subtitle file)"
  echo ""
else
  echo "❌ Video rendering failed"
  exit 1
fi

