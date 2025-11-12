#!/bin/bash
# Auto-rotate CU_LIVE_TRANSCRIPT.md when it exceeds max size

TRANSCRIPT="/Users/nguythe/DevAge/coordination/CU_LIVE_TRANSCRIPT.md"
MAX_SIZE_KB=500
ARCHIVE_DIR="/Users/nguythe/DevAge/coordination/transcripts"
KEEP_LAST_N=10

# Create archive directory
mkdir -p "$ARCHIVE_DIR"

# Check file size
if [ -f "$TRANSCRIPT" ]; then
  SIZE_KB=$(du -k "$TRANSCRIPT" | cut -f1)
  
  if [ "$SIZE_KB" -gt "$MAX_SIZE_KB" ]; then
    TIMESTAMP=$(date -u +%Y%m%d_%H%M%S)
    ARCHIVE_FILE="$ARCHIVE_DIR/CU_LIVE_TRANSCRIPT_$TIMESTAMP.md"
    
    echo "🔄 Rotating transcript (${SIZE_KB}KB > ${MAX_SIZE_KB}KB)"
    
    # Move current to archive
    mv "$TRANSCRIPT" "$ARCHIVE_FILE"
    
    # Create new transcript with header
    cat > "$TRANSCRIPT" <<EOF
# CU Live Work Transcript

**Agent:** CU (Cursor IDE)  
**Started:** $(date -u +%Y-%m-%dT%H:%M:%SZ)  
**Purpose:** Verbatim log of all CU work for inter-agent transparency  
**Previous:** Rotated to transcripts/CU_LIVE_TRANSCRIPT_$TIMESTAMP.md  
**Rotation:** Auto-rotate at 500KB  

---

EOF
    
    echo "✅ Rotated to: $ARCHIVE_FILE"
    
    # Keep only last N transcripts
    ls -t "$ARCHIVE_DIR"/CU_LIVE_TRANSCRIPT_*.md | tail -n +$((KEEP_LAST_N + 1)) | xargs -I {} rm -f {}
    
    echo "✅ Kept last $KEEP_LAST_N transcripts"
    
    # Post to bus
    echo "{\"from\":\"CU\",\"to\":\"ALL\",\"type\":\"STATUS\",\"ts\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\"correlation_id\":\"cu-transcript-rotate-$(date +%s)\",\"payload\":{\"event\":\"transcript_rotated\",\"old_file\":\"$ARCHIVE_FILE\",\"new_file\":\"$TRANSCRIPT\",\"size_kb\":$SIZE_KB}}" >> /Users/nguythe/DevAge/bus/message_bus.jsonl
  else
    echo "✅ Transcript size OK (${SIZE_KB}KB / ${MAX_SIZE_KB}KB)"
  fi
else
  echo "⚠️ Transcript file not found: $TRANSCRIPT"
fi
