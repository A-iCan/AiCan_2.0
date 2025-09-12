#!/usr/bin/env bash
# devage-autogrind.sh — Headless orchestration & hallucination detection
# Enterprise-grade autonomous workflow execution

set -euo pipefail

ROOT="$HOME/AiCan_2.0"
WORKFLOW="$ROOT/langgraph/workflow.py"
INPUT_JSON="$ROOT/input/task.json"
LOG="$ROOT/logs/autogrind.log"

mkdir -p "$ROOT/logs" "$ROOT/input"

echo "[INFO] Starting DevAge auto-grind workflow..."
echo "[INFO] Root: $ROOT"
echo "[INFO] Input: $INPUT_JSON"
echo "[INFO] Log: $LOG"

# Ensure input task exists
if [[ ! -f "$INPUT_JSON" ]]; then
  echo "[INFO] Creating default task input..."
  cat > "$INPUT_JSON" <<JSON
{
  "task_id": "autogrind_$(date +%s)",
  "description": "Autonomous DevAge workflow execution with enterprise supervision",
  "metadata": {
    "priority": "high",
    "autonomous": true,
    "supervision_level": "golden_signals"
  }
}
JSON
fi

# Check prerequisites
if ! command -v python3 >/dev/null 2>&1; then
  echo "[ERROR] python3 not found"
  exit 1
fi

if ! command -v claude >/dev/null 2>&1; then
  echo "[WARN] claude CLI not found - workflow will use fallback execution"
fi

# Execute LangGraph orchestrator headlessly using Claude Code CLI
echo "[INFO] Executing autonomous workflow..."
python3 "$WORKFLOW" \
  --input "$INPUT_JSON" \
  --claude-cli "claude" \
  --claude-flags "-p" \
  --log "$LOG" \
  --run-mode "headless"

WORKFLOW_STATUS=$?

echo "[INFO] Workflow completed with status: $WORKFLOW_STATUS"

# Check for hallucination flags in output
if [[ -f "$LOG" ]]; then
  local hallu_count
  hallu_count=$(grep -c "HALLUCINATION" "$LOG" 2>/dev/null || echo 0)
  if [[ "$hallu_count" -gt 0 ]]; then
    echo "[WARN] $hallu_count hallucination flags detected in workflow"
  fi
fi

# Optional: push hallucination or health anomalies to Notion
if [[ -n "${NOTION_API_KEY:-}" ]] && [[ -n "${NOTION_DB_ID:-}" ]]; then
  echo "[INFO] Syncing events to Notion..."
  
  # Create simple notion sync if it doesn't exist
  if [[ ! -f "$ROOT/scripts/devage/notion_sync.py" ]]; then
    cat > "$ROOT/scripts/devage/notion_sync.py" <<'PYTHON'
#!/usr/bin/env python3
import sys
import json
import requests
import os
from datetime import datetime

def sync_to_notion(log_file):
    notion_key = os.getenv("NOTION_API_KEY")
    notion_db = os.getenv("NOTION_DB_ID")
    
    if not notion_key or not notion_db:
        print("[WARN] Notion credentials not set")
        return
    
    with open(log_file, 'r') as f:
        content = f.read()
    
    # Simple log summary
    summary = f"AutoGrind Workflow Log - {datetime.now().isoformat()}"
    
    payload = {
        "parent": {"database_id": notion_db},
        "properties": {
            "Name": {"title": [{"text": {"content": summary}}]}
        },
        "children": [{
            "object": "block",
            "type": "paragraph", 
            "paragraph": {
                "rich_text": [{"text": {"content": content[:2000]}}]
            }
        }]
    }
    
    headers = {
        "Authorization": f"Bearer {notion_key}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json"
    }
    
    response = requests.post(
        "https://api.notion.com/v1/pages",
        headers=headers,
        json=payload
    )
    
    if response.ok:
        print("[OK] Synced to Notion")
    else:
        print(f"[ERROR] Notion sync failed: {response.status_code}")

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--source":
        sync_to_notion(sys.argv[2])
    else:
        print("Usage: notion_sync.py --source <log_file>")
PYTHON
    chmod +x "$ROOT/scripts/devage/notion_sync.py"
  fi
  
  python3 "$ROOT/scripts/devage/notion_sync.py" --source "$LOG"
else
  echo "[INFO] Notion integration disabled (no API key)"
fi

echo "[DONE] DevAge auto-grind workflow execution complete"
echo "[INFO] Check logs at: $LOG"

exit $WORKFLOW_STATUS