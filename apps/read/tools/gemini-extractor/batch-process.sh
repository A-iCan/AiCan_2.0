#!/bin/bash
# BATCH PROCESSOR
# Process multiple Gemini storybook URLs
# Run: ./batch-process.sh <urls-file> OR pass URLs as arguments

set -e

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🎬 BATCH YOUTUBE GENERATOR"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BATCH_DIR="./batch_output_$TIMESTAMP"
mkdir -p "$BATCH_DIR"

# Get URLs
URLS=()

if [ -f "$1" ]; then
  # Read from file
  echo "📄 Reading URLs from: $1"
  while IFS= read -r line; do
    [[ -z "$line" || "$line" =~ ^# ]] && continue
    URLS+=("$line")
  done < "$1"
else
  # Read from arguments
  URLS=("$@")
fi

if [ ${#URLS[@]} -eq 0 ]; then
  echo "❌ No URLs provided"
  echo ""
  echo "Usage:"
  echo "  $0 <url1> <url2> <url3> ..."
  echo "  $0 urls.txt"
  echo ""
  exit 1
fi

echo "📋 Processing ${#URLS[@]} URLs"
echo ""

# Process each URL
SUCCESS=0
FAILED=0

for i in "${!URLS[@]}"; do
  URL="${URLS[$i]}"
  NUM=$((i + 1))
  
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "🎯 URL $NUM/${#URLS[@]}: $URL"
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  
  # Extract ID from URL
  ID=$(echo "$URL" | grep -oE '[a-f0-9]{16}' | head -1)
  if [ -z "$ID" ]; then
    echo "⚠️  Could not extract ID from URL, using index"
    ID=$(printf "%03d" $NUM)
  fi
  
  OUTPUT_SUBDIR="$BATCH_DIR/storybook_$ID"
  
  # Run pipeline
  if ./youtube-pipeline.sh "$URL"; then
    SUCCESS=$((SUCCESS + 1))
    
    # Move output to batch directory
    if [ -d "COMPLETE-PACKAGE-FINAL" ]; then
      mv COMPLETE-PACKAGE-FINAL "$OUTPUT_SUBDIR"
      echo "✅ Saved to: $OUTPUT_SUBDIR"
      
      # Create quick reference
      ls -lh "$OUTPUT_SUBDIR"/*.mp4 "$OUTPUT_SUBDIR"/*.srt 2>/dev/null | \
        awk '{printf "   📹 %-40s %s\n", $9, $5}'
    fi
    
    echo "✅ SUCCESS: $URL"
  else
    FAILED=$((FAILED + 1))
    echo "❌ FAILED: $URL"
    
    # Save error log
    mkdir -p "$OUTPUT_SUBDIR"
    echo "URL: $URL" > "$OUTPUT_SUBDIR/ERROR.txt"
    echo "Failed at: $(date)" >> "$OUTPUT_SUBDIR/ERROR.txt"
  fi
  
  echo ""
done

# Summary
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 BATCH PROCESSING COMPLETE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Total URLs: ${#URLS[@]}"
echo "✅ Success: $SUCCESS"
echo "❌ Failed: $FAILED"
echo "📁 Output: $BATCH_DIR"
echo ""

if [ $SUCCESS -gt 0 ]; then
  echo "🎯 YOUTUBE-READY VIDEOS:"
  find "$BATCH_DIR" -name "output.mp4" -exec sh -c 'echo "  📹 {}"' \;
  echo ""
  echo "🎯 CAPTIONS:"
  find "$BATCH_DIR" -name "captions.srt" -exec sh -c 'echo "  📄 {}"' \;
  echo ""
fi

echo "Success rate: $(echo "scale=1; $SUCCESS*100/${#URLS[@]}" | bc)%"
echo ""

