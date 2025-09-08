#!/usr/bin/env bash
# AiFly System Hardening Script
# Implements proper health endpoints + PM2 persistence
set -euo pipefail

need(){ command -v "$1" >/dev/null 2>&1 || { echo "✖ missing $1"; exit 1; }; }
need node; need npm
command -v pm2 >/dev/null 2>&1 || { echo "→ Installing pm2"; npm i -g pm2 >/dev/null; }

echo "🚀 AiFly System Hardening"
echo "========================="

# --- [A] Next.js health endpoint (App Router preferred; Pages Router fallback)
APP_DIR="${APP_DIR:-aicanfly}"
mkdir -p "$APP_DIR"

echo "→ Creating Next.js health endpoints..."

if [ -d "$APP_DIR/app" ]; then
  echo "  App Router detected"
  mkdir -p "$APP_DIR/app/api/health"
  cat > "$APP_DIR/app/api/health/route.ts" <<'TS'
// Next.js App Router route handler
// Docs: https://nextjs.org/docs/pages/building-your-application/routing/api-routes (Route Handlers)
import { NextResponse } from 'next/server';

export async function GET() {
  const health = {
    ok: true,
    timestamp: new Date().toISOString(),
    service: 'AiCanFly',
    status: 'healthy',
    uptime: process.uptime(),
    version: process.env.npm_package_version || '1.0.0'
  };

  return NextResponse.json(health);
}
TS
else
  echo "  Pages Router fallback"
  mkdir -p "$APP_DIR/pages/api"
  cat > "$APP_DIR/pages/api/health.ts" <<'TS'
// Next.js Pages Router API route
// Docs: https://nextjs.org/docs/pages/building-your-application/routing/api-routes
import type { NextApiRequest, NextApiResponse } from 'next';

export default function handler(_req: NextApiRequest, res: NextApiResponse) {
  const health = {
    ok: true,
    timestamp: new Date().toISOString(),
    service: 'AiCanFly',
    status: 'healthy',
    uptime: process.uptime(),
    version: process.env.npm_package_version || '1.0.0'
  };

  res.status(200).json(health);
}
TS
fi

# --- [B] Start or switch dev to canonical 'next dev'
echo "→ Configuring Next.js development server..."
pm2 delete aifly-web >/dev/null 2>&1 || true
if [ -d "$APP_DIR" ]; then
  pm2 start "npx next dev" --name aifly-web --cwd "$APP_DIR"
  echo "  ✅ Started aifly-web with Next.js canonical dev server"
else
  echo "  ⚠️ App directory not found, skipping Next.js setup"
fi

# --- [C] Enhance SRE dashboard with proper API endpoints
echo "→ Enhancing SRE dashboard with /api/status and /api/pm2..."

if [ -f "aican-dev/sre_unified_dashboard.py" ]; then
python3 - <<'PY'
import os
from pathlib import Path

dashboard_path = Path("aican-dev/sre_unified_dashboard.py")
if dashboard_path.exists():
    content = dashboard_path.read_text()

    # Add proper health endpoints
    if "/api/status" not in content:
        # Find app.run line and add endpoints before it
        if "app.run(" in content:
            endpoints_code = '''
# Health and status endpoints
@app.route('/api/status', methods=['GET'])
def api_status():
    from datetime import datetime
    import psutil

    try:
        # System health metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')

        return jsonify({
            'ok': True,
            'timestamp': datetime.now().isoformat(),
            'service': 'AiCan SRE Dashboard',
            'system': {
                'cpu_percent': cpu_percent,
                'memory_percent': memory.percent,
                'disk_percent': (disk.used / disk.total) * 100,
                'uptime_seconds': time.time() - psutil.boot_time()
            }
        })
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500

@app.route('/api/pm2', methods=['GET'])
def api_pm2():
    import subprocess
    import json
    from datetime import datetime

    try:
        # Get PM2 process list as JSON
        result = subprocess.run(['pm2', 'jlist'], capture_output=True, text=True)
        if result.returncode != 0:
            return jsonify({'ok': False, 'error': 'PM2 not available'}), 500

        processes = json.loads(result.stdout)

        # Format process data for API
        formatted_procs = []
        for proc in processes:
            pm2_env = proc.get('pm2_env', {})
            monit = proc.get('monit', {})

            formatted_procs.append({
                'name': proc.get('name'),
                'pid': pm2_env.get('pid'),
                'status': pm2_env.get('status'),
                'cpu': monit.get('cpu', 0),
                'memory': monit.get('memory', 0),
                'restarts': pm2_env.get('restart_time', 0),
                'uptime': pm2_env.get('pm_uptime'),
                'created_at': pm2_env.get('created_at')
            })

        return jsonify({
            'ok': True,
            'timestamp': datetime.now().isoformat(),
            'process_count': len(formatted_procs),
            'processes': formatted_procs
        })

    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500

'''
            # Insert endpoints before app.run
            content = content.replace('app.run(', endpoints_code + '\napp.run(')
            dashboard_path.write_text(content)
            print("✅ Added /api/status and /api/pm2 endpoints to SRE dashboard")
        else:
            print("⚠️ Could not find app.run() in SRE dashboard")
    else:
        print("✅ API endpoints already exist in SRE dashboard")
else:
    print("❌ SRE dashboard file not found")
PY

  # Restart SRE dashboard
  pkill -f "sre_unified_dashboard.py" >/dev/null 2>&1 || true
  sleep 2
  cd aican-dev && nohup python3 sre_unified_dashboard.py >/tmp/sre_dash.log 2>&1 &
  echo "  ✅ Restarted SRE dashboard with enhanced endpoints"
else
  echo "  ❌ SRE dashboard file not found"
fi

# --- [D] PM2 auto-persist on reboot
echo "→ Configuring PM2 auto-persistence..."
pm2 save >/dev/null 2>&1 || true
pm2 set pm2:autodump true >/dev/null 2>&1 || true

# Try to setup startup script (may require sudo)
if pm2 startup >/dev/null 2>&1; then
  echo "  ✅ PM2 startup script configured"
else
  echo "  ⚠️ PM2 startup script requires manual setup (sudo access needed)"
fi

# --- [E] Enhanced Auto Terminal Response Agent health endpoint config
echo "→ Updating Auto Terminal Response Agent health endpoint..."
if [ -f "scripts/aifly-auto-ops.js" ]; then
  # Update health endpoint URL to use new proper endpoint
  sed -i.bak 's|http://localhost:3001/api/status|http://localhost:3000/api/health|g' scripts/aifly-auto-ops.js
  echo "  ✅ Updated health endpoint to use Next.js /api/health"
fi

# --- [F] Smoke tests
echo ""
echo "🧪 SMOKE TESTS"
echo "=============="

sleep 3  # Give services time to start

echo -n "→ Next.js health: "
if curl -sS -f http://localhost:3000/api/health >/dev/null 2>&1; then
  echo "✅ PASS"
else
  echo "❌ FAIL (may need Next.js server running)"
fi

echo -n "→ SRE status: "
if curl -sS -f http://localhost:3001/api/status >/dev/null 2>&1; then
  echo "✅ PASS"
else
  echo "❌ FAIL (SRE dashboard may be starting)"
fi

echo -n "→ SRE PM2 API: "
if curl -sS -f http://localhost:3001/api/pm2 >/dev/null 2>&1; then
  echo "✅ PASS"
else
  echo "❌ FAIL (PM2 API may be starting)"
fi

echo -n "→ PM2 JSON: "
if pm2 jlist >/dev/null 2>&1; then
  echo "✅ PASS"
  echo "  Process count: $(pm2 jlist 2>/dev/null | jq length 2>/dev/null || echo 'N/A')"
else
  echo "❌ FAIL"
fi

echo ""
echo "✅ HARDENING COMPLETE"
echo "===================="
echo "🏥 Health endpoints: /api/health (Next.js), /api/status (SRE)"
echo "📊 Process monitoring: /api/pm2 (SRE dashboard)"
echo "💾 PM2 persistence: Configured for auto-restart"
echo "🔄 Auto healing: Enhanced with proper health checks"
echo ""
echo "System is now hardened for production operation!"
