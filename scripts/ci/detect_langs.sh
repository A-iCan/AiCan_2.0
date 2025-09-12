#!/usr/bin/env bash
set -euo pipefail
if compgen -G "blueprints/*.json" > /dev/null; then
  langs=$(jq -r '.parameters.language' blueprints/*.json 2>/dev/null | sort -u | tr '\n' ',' | sed 's/,$//')
else
  langs=""
fi
echo "langs=$langs" >> "$GITHUB_OUTPUT"