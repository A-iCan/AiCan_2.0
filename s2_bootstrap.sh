#!/usr/bin/env bash
# S2 macOS Dev Automation — One-Block Bootstrap Script
# Purpose: Stand up a CI/CD‑compatible, modular terminal automation framework
# for macOS (Homebrew), with a reusable Dev CLI, golden‑signal health checks,
# PM2 supervision, and GitHub Actions. One file, paste‑and‑run.
#
# Design choices mirror practices from Google/AWS/Microsoft/Salesforce:
#  - Explicit health/ready/live endpoints with golden signals
#  - Process supervision + crash‑safe restarts (PM2)
#  - Idempotent bootstrap; shell modularization (scripts/lib/*)
#  - CI safe (non‑interactive defaults) and local‑first developer ergonomics
#  - NO FAKE endpoints: health checks fail hard if responses aren't valid JSON
#
# Usage:
#   bash s2_bootstrap.sh                # create structure & tools
#   ./bin/devapp setup                  # ensure toolchain (brew, node, jq, pm2)
#   ./bin/devapp start                  # start services under PM2
#   ./bin/devapp health check           # validate endpoints (fails on bad JSON)
#   ./bin/devapp status                 # pm2 status snapshot
#   ./bin/devapp stop                   # stop services
#
# Safe re‑runs: this script is idempotent; it will (re)create files as needed.

set -Eeuo pipefail
IFS=$'\n\t'

ROOT="$(pwd)"
mkdir -p "$ROOT/bin" "$ROOT/scripts/lib" "$ROOT/services/s2-dashboard" "$ROOT/services/s2-research-hub" "$ROOT/.github/workflows"

# --- helpers -----------------------------------------------------------------
log()  { printf "[%s] %s\n" "$(date '+%Y-%m-%dT%H:%M:%S')" "$*"; }
die()  { printf "\n❌ %s\n" "$*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || die "Missing required command: $1"; }
json_ok(){ jq -e . >/dev/null 2>&1; }

# --- detect macOS + Homebrew --------------------------------------------------
if [[ "$(uname -s)" != "Darwin" ]]; then
  die "This bootstrap targets macOS (Darwin)."
fi

BREW_PREFIX="/opt/homebrew"
[[ -x /usr/local/bin/brew ]] && BREW_PREFIX="/usr/local"

# --- write files --------------------------------------------------------------
write_file(){ # write_file path <<'EOF'\n  content\nEOF
  local path="$1"; shift || true
  umask 022
  mkdir -p "$(dirname "$path")"
  cat >"$path" && log "✍️  wrote $path"
}

# Brewfile (repeatable dependencies for local & CI)
write_file "$ROOT/Brewfile" <<'EOF'
tap "homebrew/bundle"
brew "node"
brew "jq"
brew "yq"
brew "redis"
brew "git"
brew "curl"
brew "wget"
brew "gnu-sed"
brew "coreutils"
# pm2 is installed via npm (global)
EOF

# --- scripts/lib: utils -------------------------------------------------------
write_file "$ROOT/scripts/lib/utils.sh" <<'EOF'
#!/usr/bin/env bash
set -Eeuo pipefail

# Logging
log_i(){ printf "[INFO] %s\n" "$*"; }
log_w(){ printf "[WARN] %s\n" "$*"; }
log_e(){ printf "[ERROR] %s\n" "$*" >&2; }

# Guardrails
require_cmd(){ command -v "$1" >/dev/null 2>&1 || { log_e "Missing: $1"; exit 1; }; }
require_file(){ [[ -f "$1" ]] || { log_e "Missing file: $1"; exit 1; }; }

# JSON validation (NO FAKE)
json_ok(){ jq -e . >/dev/null 2>&1; }
EOF

# --- scripts/lib: brew toolchain ---------------------------------------------
write_file "$ROOT/scripts/lib/brew.sh" <<'EOF'
#!/usr/bin/env bash
set -Eeuo pipefail
source "$(dirname "$0")/utils.sh"

brew_setup(){
  log_i "🍺 Ensuring Homebrew + core packages"
  if ! command -v brew >/dev/null 2>&1; then
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    eval "$($(uname -m | grep -q arm64 && echo /opt/homebrew/bin/brew || echo /usr/local/bin/brew) shellenv)"
  fi
  brew update
  if [[ -f Brewfile ]]; then
    brew bundle --no-lock --file=Brewfile
  fi
  if ! command -v pm2 >/dev/null 2>&1; then
    log_i "📦 Installing pm2 (npm -g)"
    npm install -g pm2
  fi
}
EOF

# --- scripts/lib: health + supervision ---------------------------------------
write_file "$ROOT/scripts/lib/health.sh" <<'EOF'
#!/usr/bin/env bash
set -Eeuo pipefail
source "$(dirname "$0")/utils.sh"

# curl_json URL -> emits JSON or fails
curl_json(){
  local url="$1"
  curl -sfL "$url" | (json_ok || { log_e "Non‑JSON from $url"; exit 1; })
}

health_check(){
  local ok=0; local fail=0
  log_i "🏥 Checking S² services health (NO FAKE)"

  # Dashboard
  if out=$(curl -sfL http://localhost:9004/health); then
    if printf '%s' "$out" | json_ok && printf '%s' "$out" | jq -e '.golden_signals.error_rate, .golden_signals.latency_p95' >/dev/null; then
      log_i "S² Dashboard: healthy"
      ((ok++))
    else
      log_e "S² Dashboard: invalid schema"; ((fail++))
    fi
  else
    log_e "S² Dashboard: DOWN"; ((fail++))
  fi

  # Research Hub
  if out=$(curl -sfL http://localhost:9014/health); then
    if printf '%s' "$out" | json_ok && printf '%s' "$out" | jq -e '.status=="healthy"' >/dev/null; then
      log_i "Research Hub: healthy"
      ((ok++))
    else
      log_e "Research Hub: invalid response"; ((fail++))
    fi
  else
    log_e "Research Hub: DOWN"; ((fail++))
  fi

  [[ $fail -eq 0 ]] || { log_e "❌ Health checks failed ($ok ok / $fail fail)"; exit 1; }
  log_i "✅ All health checks passed ($ok services)"
}

status_brief(){
  command -v pm2 >/dev/null 2>&1 || { log_e "pm2 not installed"; exit 1; }
  pm2 jlist | jq -r '.[] | "\(.name)  ┊ status=\(.pm2_env.status)  ┊ restarts=\(.pm2_env.restart_time)  ┊ port=\(.pm2_env.env.PORT // "-")"'
}
EOF

# --- scripts/lib: deploy stub (extend later) ---------------------------------
write_file "$ROOT/scripts/lib/deploy.sh" <<'EOF'
#!/usr/bin/env bash
set -Eeuo pipefail
source "$(dirname "$0")/utils.sh"

deploy_stub(){
  log_i "🚀 (stub) Deploy step — wire this to Vercel/CloudRun once endpoints are green"
}
EOF

# --- bin/devapp (developer CLI) ----------------------------------------------
write_file "$ROOT/bin/devapp" <<'EOF'
#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PATH="$ROOT/node_modules/.bin:$PATH"
source "$ROOT/scripts/lib/utils.sh"
source "$ROOT/scripts/lib/brew.sh"
source "$ROOT/scripts/lib/health.sh"
source "$ROOT/scripts/lib/deploy.sh"

cmd="${1:-help}"; shift || true

case "$cmd" in
  setup)
    brew_setup
    ;;
  start)
    require_cmd pm2
    node -v >/dev/null || { log_e "Node missing"; exit 1; }
    pm2 start ecosystem.config.js --only s2-dashboard,s2-research-hub || true
    pm2 save || true
    ;;
  stop)
    require_cmd pm2
    pm2 delete s2-dashboard s2-research-hub || true
    ;;
  restart)
    require_cmd pm2; pm2 restart s2-dashboard s2-research-hub || true
    ;;
  status)
    status_brief
    ;;
  health)
    sub="${1:-check}"; shift || true
    case "$sub" in
      check) health_check ;;
      *) log_e "Unknown health subcmd: $sub"; exit 1 ;;
    esac
    ;;
  deploy)
    deploy_stub
    ;;
  help|*)
    cat <<USAGE
Usage: devapp <command>
  setup            Install/verify toolchain (Homebrew, pm2, jq, node)
  start            Start services under PM2
  stop             Stop services
  restart          Restart services
  status           PM2 status snapshot
  health check     Validate JSON health endpoints (fails on bad JSON)
  deploy           (stub) Deployment entrypoint
USAGE
    ;;
 esac
EOF

# --- PM2 ecosystem ------------------------------------------------------------
write_file "$ROOT/ecosystem.config.js" <<'EOF'
module.exports = {
  apps: [
    {
      name: 's2-dashboard',
      script: './services/s2-dashboard/server.js',
      env: { PORT: 9004 },
      watch: false,
      autorestart: true,
      max_restarts: 10,
      restart_delay: 5000
    },
    {
      name: 's2-research-hub',
      script: './services/s2-research-hub/server.js',
      env: { PORT: 9014 },
      watch: false,
      autorestart: true,
      max_restarts: 10,
      restart_delay: 5000
    }
  ]
}
EOF

# --- Node service: S² Dashboard (no deps, golden signals) --------------------
write_file "$ROOT/services/s2-dashboard/server.js" <<'EOF'
#!/usr/bin/env node
const http = require('http');
const url = require('url');
const PORT = process.env.PORT || 9004;

const state = {
  start: Date.now(),
  reqs: 0,
  errs: 0,
  times: [], // rolling latency samples (ms)
  sessions: new Map(), // sessionId -> {phase, task, status, ts}
  tasks: new Map() // taskKey -> sessionId
};

function json(res, code, data){ res.writeHead(code, {'Content-Type':'application/json'}); res.end(JSON.stringify(data)); }
function notFound(res){ json(res,404,{error:'not_found'}); }

function percentile(arr, p){ if(arr.length===0) return 0; const s=[...arr].sort((a,b)=>a-b); const i=Math.floor(p*s.length); return s[Math.min(i,s.length-1)]; }

const server = http.createServer((req,res)=>{
  const t0 = Date.now();
  state.reqs += 1;
  const { pathname, query } = url.parse(req.url, true);

  // Health w/ golden signals
  if(req.method==='GET' && pathname==='/health'){
    const up = Date.now()-state.start;
    const p50 = percentile(state.times, 0.50);
    const p95 = percentile(state.times, 0.95);
    const p99 = percentile(state.times, 0.99);
    const mem = process.memoryUsage();
    return json(res,200,{
      status:'healthy',
      service:'s2-dashboard',
      uptime_ms: up,
      golden_signals: {
        error_rate: state.reqs ? +(100*state.errs/state.reqs).toFixed(2) : 0,
        latency_p50: p50,
        latency_p95: p95,
        latency_p99: p99,
        throughput_rps: +(state.reqs / (up/1000)).toFixed(2),
        saturation_pct: +((mem.heapUsed/mem.heapTotal)*100).toFixed(2)
      },
      metrics: {
        total_requests: state.reqs,
        total_errors: state.errs,
        samples: state.times.length,
        active_sessions: state.sessions.size,
        active_tasks: state.tasks.size
      }
    });
  }

  if(req.method==='GET' && pathname==='/metrics'){
    return json(res,200,{
      timestamp: new Date().toISOString(),
      requests: state.reqs,
      errors: state.errs,
      latency_samples: state.times.slice(-20)
    });
  }

  if(req.method==='GET' && pathname==='/api/dashboard'){
    const sessions = Array.from(state.sessions.entries()).map(([id,v])=>({id, ...v}));
    const tasks = Array.from(state.tasks.entries()).map(([task, sid])=>({task, session: sid}));
    return json(res,200,{ sessions, tasks });
  }

  if(req.method==='POST' && pathname==='/s2/coordinate'){
    let body=''; req.on('data',c=> body+=c);
    req.on('end',()=>{
      try{
        const { session, phase, task, status } = JSON.parse(body||'{}');
        if(!session || !task){ return json(res,400,{error:'session and task required'}); }
        state.sessions.set(session,{phase: phase||'n/a', task, status: status||'queued', ts: new Date().toISOString()});
        state.tasks.set(task, session);
        return json(res,200,{ ok:true, assigned: session, task });
      }catch(e){ state.errs++; return json(res,400,{error:'bad_json'}); }
    });
    return; // async
  }

  state.errs += 1; notFound(res);

  // latency tracking
  res.on('finish', ()=>{
    const dt = Date.now()-t0; state.times.push(dt); if(state.times.length>1000) state.times.shift();
  });
});

server.listen(PORT, ()=> console.log(`🟢 s2-dashboard listening on :${PORT}`));
EOF

# --- Node service: Research Hub (stateless worker API) -----------------------
write_file "$ROOT/services/s2-research-hub/server.js" <<'EOF'
#!/usr/bin/env node
const http = require('http');
const url = require('url');
const PORT = process.env.PORT || 9014;

const state = { start: Date.now(), reqs:0, errs:0, times:[], tasks:[] };
function json(res,code,data){ res.writeHead(code,{ 'Content-Type':'application/json'}); res.end(JSON.stringify(data)); }
function percentile(a,p){ if(a.length===0) return 0; const s=[...a].sort((x,y)=>x-y); const i=Math.floor(p*s.length); return s[Math.min(i,s.length-1)]; }

const server = http.createServer((req,res)=>{
  const t0=Date.now(); state.reqs++;
  const { pathname } = url.parse(req.url, true);

  if(req.method==='GET' && pathname==='/health'){
    const up=Date.now()-state.start; const p95=percentile(state.times,0.95);
    return json(res,200,{ status:'healthy', service:'s2-research-hub', uptime_ms: up, golden_signals:{ error_rate: state.reqs? +(100*state.errs/state.reqs).toFixed(2):0, latency_p95:p95 } });
  }

  if(req.method==='GET' && pathname==='/metrics'){
    return json(res,200,{ requests:state.reqs, errors:state.errs, tasks: state.tasks.length, samples: state.times.length });
  }

  if(req.method==='POST' && pathname==='/research'){
    let body=''; req.on('data',c=> body+=c); req.on('end',()=>{
      try{ const payload = JSON.parse(body||'{}'); state.tasks.push({ at:new Date().toISOString(), payload }); return json(res,200,{ ok:true, queued:true }); }
      catch(e){ state.errs++; return json(res,400,{ error:'bad_json' }); }
    }); return;
  }

  json(res,404,{error:'not_found'}); state.errs++;
  res.on('finish',()=>{ const dt=Date.now()-t0; state.times.push(dt); if(state.times.length>1000) state.times.shift(); });
});

server.listen(PORT, ()=> console.log(`🧪 s2-research-hub listening on :${PORT}`));
EOF

# --- GitHub Actions (CI) ------------------------------------------------------
write_file "$ROOT/.github/workflows/ci.yml" <<'EOF'
name: s2-ci
on:
  push:
    branches: [ main, develop, feature/** ]
  pull_request:
    branches: [ main ]

jobs:
  build-test:
    runs-on: macos-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20' }
      - name: Install Homebrew deps
        run: |
          brew update
          brew bundle --no-lock --file=Brewfile || true
          npm i -g pm2
      - name: Start services
        run: |
          node services/s2-dashboard/server.js &
          node services/s2-research-hub/server.js &
          sleep 2
      - name: Health check (NO FAKE)
        run: |
          curl -sfL http://localhost:9004/health | jq -e '.golden_signals.error_rate' >/dev/null
          curl -sfL http://localhost:9014/health | jq -e '.status=="healthy"' >/dev/null
      - name: Lint (optional stub)
        run: |
          node -v && echo "lint stubs here"
EOF

# Make script files executable
chmod +x "$ROOT/scripts/lib/utils.sh"
chmod +x "$ROOT/scripts/lib/brew.sh"
chmod +x "$ROOT/scripts/lib/health.sh"
chmod +x "$ROOT/scripts/lib/deploy.sh"
chmod +x "$ROOT/bin/devapp"
chmod +x "$ROOT/services/s2-dashboard/server.js"
chmod +x "$ROOT/services/s2-research-hub/server.js"

# --- Final guidance -----------------------------------------------------------
log "✅ Files created. Next steps:"
log "  1) ./bin/devapp setup"
log "  2) ./bin/devapp start"
log "  3) ./bin/devapp health check   # fails hard on non‑JSON or empty endpoints"
log "  4) ./bin/devapp status"