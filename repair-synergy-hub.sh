#!/usr/bin/env bash
set -euo pipefail

echo "🔧 Repairing Synergy Hub & aligning PM2 names"

ROOT="$(pwd)"
SCRIPTS="$ROOT/scripts"
APP_DIR="$ROOT/apps/aican-fly"
HUB_PORT="${HUB_PORT:-8899}"
WEB_PORT="${WEB_PORT:-3000}"

mkdir -p "$SCRIPTS" "$ROOT/.reports"

# 0) Tooling
node -v >/dev/null 2>&1 || { echo "❌ Need Node.js"; exit 10; }
command -v pm2 >/dev/null 2>&1 || { echo "ℹ️ Installing PM2…"; npm i -g pm2 >/dev/null 2>&1; }

# 1) Make sure hub script exists (overwrite-safe)
cat > "$SCRIPTS/synergy-hub.js" <<'JS'
import http from 'http'; import { Server } from 'socket.io';
const port = Number(process.env.HUB_PORT || 8899);
const server = http.createServer((_,res)=>{ res.writeHead(200,{'Content-Type':'text/plain'}); res.end('AiCan Hub'); });
const io = new Server(server,{ cors:{ origin:"*" } });
const agents = new Map(); const TTL=20000;
io.on('connection', s=>{
  s.on('aaa/heartbeat', ({id,role,host})=>{
    if(!id) return; const ts=Date.now();
    agents.set(id,{role,host,ts}); io.emit('aaa/broadcast',{type:'heartbeat',id,role,host,ts});
  });
  s.on('aaa/task', t=> io.emit('aaa/task', t));
});
setInterval(()=>{ const now=Date.now(); for(const [k,v] of agents) if(now-v.ts>TTL) agents.delete(k); }, 5000);
server.listen(port, ()=> console.log(`🔌 AiCan Hub http://localhost:${port} ws://localhost:${port}`));
JS

# 2) Sidecar & Collab agents (overwrite-safe)
cat > "$SCRIPTS/synergy-sidecar.mjs" <<'MJS'
import { io } from "socket.io-client";
const HUB = process.env.SYNERGY_URL || `ws://localhost:${process.env.HUB_PORT||8899}`;
const id   = process.env.INSTANCE_ID  || `sc-${Math.random().toString(36).slice(2,8)}`;
const role = process.env.INSTANCE_ROLE || "worker";
const sock = io(HUB, { transports:["websocket"] });
function beat(){ sock.emit('aaa/heartbeat',{ id, role, host: process.env.HOSTNAME||'local' }); }
sock.on('connect', ()=>{ beat(); setInterval(beat,5000); console.log(`❤️  ${id} → ${HUB}`); });
sock.on('aaa/task', t=>{ console.log(`🧩 ${id} task:`, t?.name||t); /* shard handlers can execute here */ });
MJS

cat > "$SCRIPTS/collab-agent.mjs" <<'MJS'
import { io } from "socket.io-client";
const HUB = process.env.SYNERGY_URL || `ws://localhost:${process.env.HUB_PORT||8899}`;
const sock = io(HUB, { transports:["websocket"] });
let beats = new Map();
sock.on('connect', ()=> console.log('🧠 Collaboration Agent connected'));
sock.on('aaa/broadcast', (m)=>{ if(m?.type==='heartbeat'){ beats.set(m.id,m); prune(); } });
function prune(){ const now=Date.now(); for(const [k,v] of beats) if(now-v.ts>20000) beats.delete(k); }
setInterval(()=>{ prune(); console.log(`Agents online: ${beats.size}/9`); }, 4000);
MJS

# 3) Kill stale ports
for p in ${HUB_PORT}; do PIDS=$(lsof -ti :$p || true); [ -n "$PIDS" ] && kill -9 $PIDS || true; done

# 4) Clean up wrong PM2 app names
pm2 delete aican-hub >/dev/null 2>&1 || true
pm2 delete ecosystem.hub.keepalive >/dev/null 2>&1 || true

# 5) Proper ecosystem with correct names
cat > "$ROOT/ecosystem.synergy.core.js" <<JS
module.exports = { apps: [
  { name: "aican-hub",    script: "node", args: "scripts/synergy-hub.js", env: { HUB_PORT: "${HUB_PORT}" }, watch: ["scripts/synergy-hub.js"], autorestart:true, max_restarts:50, restart_delay:5000, time:true, out_file:".reports/aican-hub.out.log", err_file:".reports/aican-hub.err.log" },
  { name: "aican-sidecar-1", script: "node", args: "scripts/synergy-sidecar.mjs", env: { HUB_PORT: "${HUB_PORT}", INSTANCE_ID: "sc-1", INSTANCE_ROLE: "worker" } },
  { name: "aican-sidecar-2", script: "node", args: "scripts/synergy-sidecar.mjs", env: { HUB_PORT: "${HUB_PORT}", INSTANCE_ID: "sc-2", INSTANCE_ROLE: "worker" } },
  { name: "aican-sidecar-3", script: "node", args: "scripts/synergy-sidecar.mjs", env: { HUB_PORT: "${HUB_PORT}", INSTANCE_ID: "sc-3", INSTANCE_ROLE: "worker" } },
  { name: "aican-sidecar-4", script: "node", args: "scripts/synergy-sidecar.mjs", env: { HUB_PORT: "${HUB_PORT}", INSTANCE_ID: "sc-4", INSTANCE_ROLE: "worker" } },
  { name: "aican-sidecar-5", script: "node", args: "scripts/synergy-sidecar.mjs", env: { HUB_PORT: "${HUB_PORT}", INSTANCE_ID: "sc-5", INSTANCE_ROLE: "worker" } },
  { name: "aican-sidecar-6", script: "node", args: "scripts/synergy-sidecar.mjs", env: { HUB_PORT: "${HUB_PORT}", INSTANCE_ID: "sc-6", INSTANCE_ROLE: "worker" } },
  { name: "aican-sidecar-7", script: "node", args: "scripts/synergy-sidecar.mjs", env: { HUB_PORT: "${HUB_PORT}", INSTANCE_ID: "sc-7", INSTANCE_ROLE: "worker" } },
  { name: "aican-sidecar-8", script: "node", args: "scripts/synergy-sidecar.mjs", env: { HUB_PORT: "${HUB_PORT}", INSTANCE_ID: "sc-8", INSTANCE_ROLE: "worker" } },
  { name: "aican-sidecar-9", script: "node", args: "scripts/synergy-sidecar.mjs", env: { HUB_PORT: "${HUB_PORT}", INSTANCE_ID: "sc-9", INSTANCE_ROLE: "worker" } },
  { name: "aican-collab", script: "node", args: "scripts/collab-agent.mjs", env: { HUB_PORT: "${HUB_PORT}" } }
] };
JS

pm2 start "$ROOT/ecosystem.synergy.core.js"
pm2 save >/dev/null || true

# 6) Boot persistence (run the printed command once if needed), then save
pm2 startup || true
pm2 save >/dev/null || true

# 7) Health probes
echo "🩺 Hub probe → http://localhost:${HUB_PORT}"
curl -fsS "http://localhost:${HUB_PORT}" | grep -q "AiCan Hub" || { echo "❌ Hub not responding"; pm2 logs aican-hub --lines 120; exit 12; }

# 8) Status
pm2 ls | grep -E "aican-(hub|collab|sidecar-)" || true

cat <<MSG

✅ Synergy is up with correct PM2 names.

Next (Mode A local tests, no commit/push needed if same machine/path):
  BASE_URL=http://localhost:${WEB_PORT} claude run /dev/test-all

If you see multiple hosts/cwds in the fleet, run:
  node scripts/synergy-probe.mjs

If 'pm2 startup' printed a system command, run it once, then:
  pm2 save
MSG
