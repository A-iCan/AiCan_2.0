#!/usr/bin/env bash
set -Eeuo pipefail
# iTerm2 logging configuration for Tu sessions
configure_iterm_logging(){
  echo "🖥️  iTerm2 Auto-Logging Configuration:"
  echo "1. Open iTerm2 → Preferences → Profiles → Session"
  echo "2. Enable: \"Automatically log session input to files...\""
  echo "3. Set log directory: ~/.aican/logs/terminals/"
  echo "4. Set filename pattern: %Y%m%d_%H%M%S_\$(session.name).log"
  echo "5. This creates logs like: 20250910_134500_Fly.log"
  echo ""
  echo "Log directory will be: $HOME/.aican/logs/terminals/"
  mkdir -p "$HOME/.aican/logs/terminals/"
  echo "✅ Log directory created"
}
