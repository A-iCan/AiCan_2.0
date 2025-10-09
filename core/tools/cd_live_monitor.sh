#!/bin/bash
# CD Live Monitor - P2 real-time visibility

LOG_DIR=~/DevAge/s23g/coordination

echo "📡 CD Live Monitor Active"
echo "Watching: $LOG_DIR"
echo "Press Ctrl+C to stop"
echo ""

if ! command -v fswatch &>/dev/null; then
  echo "⚠️  fswatch not found. Install: brew install fswatch"
  exit 1
fi

fswatch -0 "$LOG_DIR" | while read -d '' file; do
  if [[ $file == *.json ]]; then
    echo "[$(date '+%H:%M:%S')] 📄 $(basename $file)"
    if command -v jq &>/dev/null; then
      jq -r '"  " + (.from_agent // "?") + " → " + (.to_agent // "?") + ": " + (.coordination_type // .task // "update")' "$file" 2>/dev/null || echo "  (parse error)"
    fi
  fi
done
