#!/usr/bin/env bash
# T1 Relay Health Patch - Fix missing /health endpoint and automate n8n flow
set -Eeuo pipefail

echo "==> [T1 Tu] Patching relay health endpoints and automation..."

# 1. Fix relay health endpoint
RELAY_PATH="$HOME/.aican/relay/relay.py"
if [[ -f "$RELAY_PATH" ]]; then
  echo "🔧 Patching FastAPI relay health endpoints..."
  
  # Backup original
  cp "$RELAY_PATH" "${RELAY_PATH}.backup"
  
  # Add health endpoints
  cat >> "$RELAY_PATH" <<'PYTHON'

# Health and readiness endpoints for monitoring
@app.get("/health")
async def health():
    """Health check endpoint for load balancers"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/ready")  
async def ready():
    """Readiness check endpoint for orchestration"""
    try:
        # Verify tmux is available
        result = subprocess.run(["tmux", "list-sessions"], capture_output=True, timeout=5)
        tmux_ready = result.returncode == 0
        
        return {
            "status": "ready" if tmux_ready else "not_ready",
            "services": {
                "tmux": "available" if tmux_ready else "unavailable"
            },
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "not_ready", 
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

@app.get("/metrics")
async def metrics():
    """Basic metrics endpoint for observability"""
    try:
        # Get basic system metrics
        import psutil
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        
        return {
            "system": {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "disk_usage": psutil.disk_usage('/').percent
            },
            "app": {
                "uptime": "unknown",  # Could track app start time
                "requests_total": "unknown"  # Could add request counter
            },
            "timestamp": datetime.now().isoformat()
        }
    except ImportError:
        return {"error": "psutil not available", "timestamp": datetime.now().isoformat()}
    except Exception as e:
        return {"error": str(e), "timestamp": datetime.now().isoformat()}
PYTHON

  echo "✅ Health endpoints added to relay"
else
  echo "⚠️  Relay not found at $RELAY_PATH - will need manual setup"
fi

# 2. Create full automation script
mkdir -p scripts/orch
cat > scripts/orch/full-automation.sh <<'SH'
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
SH
chmod +x scripts/orch/full-automation.sh

# 3. Create cron-style scheduler
cat > scripts/orch/scheduler.sh <<'SH'
#!/usr/bin/env bash
# S² Platform Scheduler - runs every 5 minutes via launchd
set -Eeuo pipefail

LOG_FILE="$HOME/.aican/scheduler.log"
echo "[$(date -Iseconds)] Scheduler check..." >> "$LOG_FILE"

# Only run if prompts queue has files
if [[ -d "prompts/queue" ]] && ls prompts/queue/*.txt >/dev/null 2>&1; then
  echo "[$(date -Iseconds)] Found queued prompts - starting automation..." >> "$LOG_FILE"
  scripts/orch/full-automation.sh >> "$LOG_FILE" 2>&1
else
  echo "[$(date -Iseconds)] No queued prompts - skipping..." >> "$LOG_FILE"
fi
SH
chmod +x scripts/orch/scheduler.sh

echo "✅ [T1] Relay health patch and automation complete!"
echo ""
echo "🎯 Next steps:"
echo "  1. Restart relay: cd ~/.aican/relay && python relay.py"
echo "  2. Test health: curl http://localhost:8000/health"  
echo "  3. Queue prompt: echo 'Build API' > prompts/queue/test-api.txt"
echo "  4. Run automation: scripts/orch/full-automation.sh"