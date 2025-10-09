#!/usr/bin/env bash
set -euo pipefail

# --- Paths & config (adjust as needed) ---
COORD="$HOME/DevAge/s23g/coordination"
LOGDIR="$HOME/DevAge/s23g/logs"
NOTION_TOKEN="${NOTION_TOKEN:-}"  # Will use env var if set
NOTION_PAGE_ID="${NOTION_PAGE_ID:-}"  # Will use env var if set

timestamp() { date -u +'%Y-%m-%dT%H:%M:%SZ'; }

echo "=== Execution Block: $(timestamp) ==="

# 1. Ensure iTerm shell integration is enabled
if [[ ! -f ~/.iterm2_shell_integration.bash ]]; then
  curl -L https://iterm2.com/misc/install_shell_integration.sh | bash
  echo "Installed iTerm shell integration"
else
  echo "iTerm shell integration already present"
fi

# 2. Clean up old daemons, relaunch supervisor
pkill -f dashboard_server || true
pkill -f hardwire_coordination || true
pkill -f broadcast_agent_registry || true
echo "Killed stale services"

# 3. Relaunch core services
bash "$HOME/DevAge/s23g/tools/hardwire_coordination.sh" restart
nohup node "$HOME/DevAge/s23g/monitoring/dashboard_server_v2.js" > "$LOGDIR/dashboard.log" 2>&1 &

echo "Relaunched coordination & dashboard"

# 4. Bridge recent logs / artifacts to Notion
python3 << 'PYCODE'
import os, glob, json, requests
from datetime import datetime

NOTION_TOKEN = os.environ.get("NOTION_TOKEN", "")
PAGE_ID = os.environ.get("NOTION_PAGE_ID", "")

if not NOTION_TOKEN or not PAGE_ID:
    print("WARNING: NOTION_TOKEN or NOTION_PAGE_ID not set, skipping Notion upload")
    exit(0)

HEADERS = {
  "Authorization": f"Bearer {NOTION_TOKEN}",
  "Notion-Version": "2022-02-22",
  "Content-Type": "application/json"
}

def upload_file_to_notion(filepath, page_id):
    filename = os.path.basename(filepath)
    # Use Notion API: create block with file object
    url = "https://api.notion.com/v1/blocks"
    data = {
      "parent": { "page_id": page_id },
      "type": "file",
      "file": { "type": "external", "external": { "url": filepath } }
    }
    r = requests.post("https://api.notion.com/v1/blocks/" + page_id + "/children", headers=HEADERS, json={"children":[data]})
    return r.status_code

# pick recent files (e.g. logs from last 24h)
LOG_DIR = os.path.expanduser("~/DevAge/s23g/logs")
for fname in glob.glob(os.path.join(LOG_DIR, "*.log")):
    mtime = os.path.getmtime(fname)
    if datetime.utcfromtimestamp(mtime).strftime('%Y-%m-%d') == datetime.utcnow().strftime('%Y-%m-%d'):
        res = upload_file_to_notion(fname, PAGE_ID)
        print(f"Uploaded {fname} to Notion status {res}")
PYCODE

echo "Bridged logs to Notion"

# 5. Clean up redundant attachments / duplicates script
# Placeholder: we might run a Python dedupe script
python3 ~/DevAge/s23g/tools/attachment_dedupe.py 2>/dev/null || echo "dedupe script failed or not found"

echo "Attachment dedupe triggered"

echo "=== Completed Execution Block: $(timestamp) ==="
