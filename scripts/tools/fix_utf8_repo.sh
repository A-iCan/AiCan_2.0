#!/usr/bin/env bash
set -euo pipefail
# Use find instead of globstar for better compatibility
files=()
while IFS= read -r -d '' f; do
  files+=("$f")
done < <(find . -type f \( -name "*.sh" -o -name "*.md" -o -name "*.ts" -o -name "*.tsx" -o -name "*.json" \) -print0 2>/dev/null)
for f in "${files[@]}"; do
  [ -f "$f" ] || continue
  python3 scripts/tools/utf8_sanitize.py < "$f" > "$f.tmp" && mv "$f.tmp" "$f"
done
echo "UTF-8 sanitation completed."