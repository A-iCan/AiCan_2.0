#!/usr/bin/env bash
ROOT=~/DevAge
COORD_DIR=$ROOT/s23g/coordination
LOG_HISTORY=$ROOT/s23g/logs/relay_history
mkdir -p $LOG_HISTORY

echo "▶ Real-time relay monitor: $COORD_DIR"

if ! command -v fswatch &>/dev/null; then
  echo "Installing fswatch..."
  brew install fswatch
fi

fswatch -0 "$COORD_DIR" | while read -d '' file; do
  [[ $file == *.json ]] || continue
  fname=$(basename "$file")
  summary=$(jq -r 'if .timestamp then (.timestamp + " | " + (.from_agent//"?") + "→" + (.to_agent//"?") + " | " + (.coordination_type//"update")) else empty end' "$file" 2>/dev/null)
  [[ -n $summary ]] && echo "⌁ $fname: $summary" | tee -a "$LOG_HISTORY/relay.log"
done
