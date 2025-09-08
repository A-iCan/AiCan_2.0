#!/usr/bin/env bash
set -euo pipefail

ROOT="${ROOT:-$(pwd)}"
cd "$ROOT"
echo "→ Repo: $ROOT"

need(){ command -v "$1" >/dev/null 2>&1 || { echo "✖ missing $1"; exit 1; }; }
need node; need npm; need pm2

# --- [0] Ensure tmux (for the cockpit) ---
if ! command -v tmux >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then
    echo "→ Installing tmux via Homebrew…"
    brew install tmux >/dev/null
  else
    echo "⚠️  Homebrew not found; skipping tmux install. You can install later: https://brew.sh"
  fi
fi

# --- [1] Env for Fly (cloud-only; no secrets) ---
export AICAN_PROJECT="AiCanFly"
export NOTION_DB_WORKFLOW="collection://65ed2f9e-2392-4c7e-b4c3-4946749024a3"
export NOTION_DB_BRAND="collection://6bd6fe16-b5a0-4fdd-9b14-2e8cbf17907a"
export NOTION_PHASE_PAGE_ID="AiCanFly — Conversational Flight Booking App"
cat > .env.fly <<EOF
AICAN_PROJECT=$AICAN_PROJECT
NOTION_DB_WORKFLOW=$NOTION_DB_WORKFLOW
NOTION_DB_BRAND=$NOTION_DB_BRAND
NOTION_PHASE_PAGE_ID=$NOTION_PHASE_PAGE_ID
EOF
echo "→ Wrote .env.fly"

# --- [2] PM2 ecosystem for AiCan Fly agents (app-only) ---
cat > ecosystem.fly.config.js <<'EOF'
const fs = require('fs');
const toEnv = () => fs.existsSync('.env.fly')
  ? Object.fromEntries(fs.readFileSync('.env.fly','utf8').trim().split(/\n/).map(l=>l.split('=')))
  : {};
module.exports = {
  apps: [
    { name: 'aicanfly-collab',  script: 'bash', args: ['-lc','while true; do (claude run /fly-collab --project "$AICAN_PROJECT" || claude run collaboration-agent --project "$AICAN_PROJECT"); sleep 60; done'], env: toEnv() },
    { name: 'aicanfly-research',script: 'bash', args: ['-lc','while true; do (claude run /fly-research --project "$AICAN_PROJECT" || claude run research); sleep 120; done'], env: toEnv() },
    { name: 'aicanfly-design',  script: 'bash', args: ['-lc','while true; do (claude run /fly-design --project "$AICAN_PROJECT" || claude run design); sleep 180; done'], env: toEnv() },
    { name: 'aicanfly-dev',     script: 'bash', args: ['-lc','while true; do (claude run /fly-build --project "$AICAN_PROJECT" || claude run build); sleep 90; done'],  env: toEnv() },
    { name: 'aicanfly-qa',      script: 'bash', args: ['-lc','while true; do (claude run /fly-qa --project "$AICAN_PROJECT" || claude run qa); sleep 150; done'],    env: toEnv() },
    { name: 'aicanfly-deploy',  script: 'bash', args: ['-lc','while true; do (claude run /fly-deploy --project "$AICAN_PROJECT" || claude run deploy); sleep 300; done'], env: toEnv() },
    { name: 'aicanfly-brand',   script: 'bash', args: ['-lc','while true; do (claude run /fly-brand --project "$AICAN_PROJECT" || claude run brand); sleep 240; done'],  env: toEnv() }
  ]
}
EOF

echo "→ Starting Fly agents under PM2…"
pm2 start ecosystem.fly.config.js
pm2 save >/dev/null || true

# --- [3] App dev server health (Next.js) ---
if [ -x "$HOME/.aifly/fly_dev.sh" ]; then
  "$HOME/.aifly/fly_dev.sh" start || true
else
  echo "ℹ️  Dev runner ~/.aifly/fly_dev.sh not found; skipping Next.js start."
fi

# --- [4] Patch SRE dashboard to expose /api/pm2 (platform-only, read-only) ---
if [ -f "aican-dev/sre_unified_dashboard.py" ]; then
python3 - <<'PY' || true
from pathlib import Path
import re
p = Path("aican-dev/sre_unified_dashboard.py")
s = p.read_text()

# Add PM2 API endpoint if not exists
if "/api/pm2" not in s and "async def start_server(self)" in s:
    # Add the PM2 API method to the class
    api_method = """
    async def api_pm2(self, request):
        \"\"\"API endpoint for PM2 process monitoring\"\"\"
        import json, subprocess
        try:
            out = subprocess.check_output(['/Users/nguythe/.nvm/versions/node/v24.4.1/bin/pm2','jlist']).decode('utf-8')
            procs = json.loads(out)
            data = [{
                'name': x.get('name'),
                'pid': x.get('pid'),
                'status': x.get('pm2_env',{}).get('status'),
                'uptime': x.get('pm2_env',{}).get('pm_uptime'),
                'restart': x.get('pm2_env',{}).get('restart_time'),
                'cpu': x.get('monit',{}).get('cpu'),
                'mem': x.get('monit',{}).get('memory'),
            } for x in procs]
            return web.json_response({'ok': True, 'procs': data})
        except Exception as e:
            return web.json_response({'ok': False, 'error': str(e)})
"""
    # Insert before start_server method
    s = s.replace("    async def start_server(self):", api_method + "\n    async def start_server(self):")

    # Add route in start_server method
    if "app.router.add_get('/api/status', self.api_status)" in s:
        s = s.replace("app.router.add_get('/api/status', self.api_status)",
                     "app.router.add_get('/api/status', self.api_status)\n        app.router.add_get('/api/pm2', self.api_pm2)")

    p.write_text(s)
    print("→ Added /api/pm2 endpoint to SRE dashboard")
PY
  pkill -f "sre_unified_dashboard.py" >/dev/null 2>&1 || true
  sleep 2
  cd aican-dev
  nohup python3 sre_unified_dashboard.py >/tmp/sre_dash.log 2>&1 &
  cd ..
  echo "→ SRE dashboard restarted with /api/pm2"
else
  echo "ℹ️  No aican-dev/sre_unified_dashboard.py found; skipping dashboard patch."
fi

# --- [5] tmux cockpit (only if tmux exists) ---
if command -v tmux >/dev/null 2>&1; then
  SESS="aifly"
  tmux has-session -t "$SESS" 2>/dev/null || tmux new-session -d -s "$SESS" -n dev
  tmux send-keys -t "$SESS":dev 'pm2 status' C-m

  tmux new-window -t "$SESS" -n logs
  tmux send-keys -t "$SESS":logs 'pm2 logs --lines 50' C-m

  tmux new-window -t "$SESS" -n app
  tmux send-keys -t "$SESS":app 'curl -s http://localhost:3000/api/health || echo "dev not running"' C-m

  tmux new-window -t "$SESS" -n pm2mon
  tmux send-keys -t "$SESS":pm2mon 'pm2 monit' C-m

  echo "→ tmux session ready: tmux attach -t $SESS"
else
  echo "ℹ️  tmux not installed; cockpit skipped."
fi

# --- [6] Quick smoke ---
echo "→ Smoke:"
pm2 list || true
curl -s http://localhost:3001/api/pm2 | (python3 -m json.tool 2>/dev/null || cat) || true
echo "✅ Fly agents are up. Use: pm2 status • pm2 logs aicanfly-dev • tmux attach -t aifly"
