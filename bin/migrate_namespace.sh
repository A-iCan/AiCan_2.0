#!/usr/bin/env bash
# bin/migrate_namespace.sh - Migrate from AIOKE to AICAN namespace
set -euo pipefail

echo "🔄 Migrating from AIOKE to AICAN namespace..."

# Create new AICAN sessions directory
mkdir -p ~/.aican_sessions

# Migrate existing aioke sessions if they exist
if [[ -d ~/.aioke_sessions ]]; then
  echo "📁 Migrating ~/.aioke_sessions to ~/.aican_sessions..."

  # Copy logs with namespace transformation
  if [[ -f ~/.aioke_sessions/enhanced.log ]]; then
    # Transform AIOKE references to AICAN in the logs
    sed 's/AIOKE_SESSION_ID/AICAN_SESSION_ID/g; s/AIOKE/AICAN/g' ~/.aioke_sessions/enhanced.log \
      >> ~/.aican_sessions/enhanced.log
    echo "✅ Migrated enhanced.log with namespace corrections"
  fi

  # Copy other session files
  for file in ~/.aioke_sessions/*; do
    if [[ -f "$file" && "$file" != *"enhanced.log" ]]; then
      filename=$(basename "$file")
      cp "$file" ~/.aican_sessions/"$filename"
      echo "✅ Copied $filename"
    fi
  done

  # Archive old directory (don't delete in case of issues)
  mv ~/.aioke_sessions ~/.aioke_sessions.bak.$(date +%Y%m%d_%H%M%S)
  echo "✅ Archived old ~/.aioke_sessions"
else
  echo "ℹ️  No ~/.aioke_sessions directory found - starting fresh"
fi

# Initialize new AICAN session log
export AICAN_SESSION_ID="AICAN_MIGRATION_$(date +%s)"
export GPS_CONTEXT="AICAN_DEVAPP"

echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) MIGRATION_COMPLETE $AICAN_SESSION_ID CONTEXT=$GPS_CONTEXT" \
  >> ~/.aican_sessions/enhanced.log

echo "✅ Migration complete!"
echo "   📂 New location: ~/.aican_sessions/"
echo "   🆔 Session: $AICAN_SESSION_ID"
echo "   🛰 GPS Context: $GPS_CONTEXT"

# Show recent logs to verify
if [[ -f ~/.aican_sessions/enhanced.log ]]; then
  echo ""
  echo "📊 Recent session log entries:"
  tail -n 5 ~/.aican_sessions/enhanced.log | sed 's/^/   /'
fi
