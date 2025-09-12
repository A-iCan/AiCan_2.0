#!/usr/bin/env bash
set -Eeuo pipefail

echo "🚀 [T1] Starting full S² automation pipeline..."

# Step 1: Health check relay
echo "1/4 Health checking relay service..."
if curl -f http://localhost:8000/health >/dev/null 2>&1; then
  echo "✅ Relay healthy"
else
  echo "❌ Relay not responding - starting..."
  # Auto-start relay if not running
  if [[ -f "$HOME/.aican/relay/relay.py" ]]; then
    cd "$HOME/.aican/relay" && python relay.py &
    sleep 3
  fi
fi

# Step 2: Process prompts queue
echo "2/4 Processing prompt queue..."
if [[ -d "prompts/queue" ]]; then
  for prompt_file in prompts/queue/*.txt; do
    [[ -f "$prompt_file" ]] || continue
    echo "Processing: $prompt_file"
    
    # T2: Plan
    source scripts/lib/devarch.sh
    app_name="$(basename "$prompt_file" .txt)"
    devapp_plan "$app_name"
    
    # T3: Generate  
    source scripts/lib/devage.sh
    devage_generate "blueprints/${app_name}.json"
    
    # T4: Queue for CI (move to processed)
    mkdir -p prompts/processed
    mv "$prompt_file" prompts/processed/
    
    echo "✅ Pipeline complete for $app_name"
  done
else
  echo "No prompts/queue directory found"
fi

# Step 3: Auto-commit and trigger CI
echo "3/4 Auto-commit changes..."
if git status --porcelain | grep -q .; then
  git add .
  git commit -m "chore: automated S² pipeline updates

Generated apps and blueprints via T1→T2→T3 automation.

Co-Authored-By: S² Platform <noreply@s2platform.dev>"
  
  echo "✅ Changes committed - push to trigger T4 CI"
else
  echo "No changes to commit"
fi

# Step 4: Health summary
echo "4/4 System health summary..."
echo "T1 Relay: $(curl -s http://localhost:8000/health 2>/dev/null | jq -r .status || echo 'unavailable')"
echo "T2 Blueprints: $(ls blueprints/*.json 2>/dev/null | wc -l || echo '0') files"  
echo "T3 Evidence: $(ls receipts/*.jsonl 2>/dev/null | wc -l || echo '0') receipt files"
echo "T4 CI: $(ls .github/workflows/*.yml 2>/dev/null | wc -l || echo '0') workflow files"

echo "🎯 Full automation cycle complete!"
