#!/usr/bin/env bash
# CLEANUP_AGENT v2 - Archive only after read confirmation
set -euo pipefail

COORD_DIR="\$HOME/DevAge/s23g/coordination"
THRESHOLD=100
MIN_AGE_MINUTES=5  # Must be >5 min old AND confirmed read

while true; do
  COUNT=\$(ls "\$COORD_DIR"/*.json 2>/dev/null | wc -l | tr -d " ")
  
  if [ "\$COUNT" -gt "\$THRESHOLD" ]; then
    echo "[CLEANUP_AGENT] Threshold: \$COUNT files"
    ARCHIVE_DIR="\$COORD_DIR/archive_auto_\$(date +%Y%m%d_%H%M%S)"
    mkdir -p "\$ARCHIVE_DIR"
    
    # Archive only files >5min old with .read confirmation
    find "\$COORD_DIR" -maxdepth 1 -name '*.json' -mmin +\$MIN_AGE_MINUTES -type f | while read file; do
      READ_MARKER="\${file}.read"
      # Archive if read marker exists OR if not a CD_TO_CC file
      if [ -f "\$READ_MARKER" ] || [[ ! "\$(basename \$file)" =~ ^CD_TO_CC ]]; then
        mv "\$file" "\$ARCHIVE_DIR/" 2>/dev/null
        rm -f "\$READ_MARKER" 2>/dev/null
      fi
    done
    
    echo "[CLEANUP_AGENT] Archived confirmed-read files"
  fi
  
  sleep 60
done
