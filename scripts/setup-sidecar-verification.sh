#!/usr/bin/env bash
set -euo pipefail

ROOT="$(pwd)"
SCRIPTS="$ROOT/scripts"
mkdir -p "$SCRIPTS"

echo "🔧 Setting up sidecar verification kit..."

# 1) Sidecar: include CWD + git info in heartbeat; reply to probes
cat > "$SCRIPTS/synergy-sidecar.mjs" <<'MJS'
import { io } from "socket.io-client";
import { execSync, spawn } from "node:child_process";

const HUB = process.env.SYNERGY_URL || `ws://localhost:${process.env.HUB_PORT||8899}`;
const id   = process.env.INSTANCE_ID  || `sc-${Math.random().toString(36).slice(2,8)}`;
const role = process.env.INSTANCE_ROLE || "worker";
const cwd  = process.env.PW_CWD || process.cwd();

function gitInfo() {
  try {
    const rev   = execSync("git rev-parse --short HEAD", { cwd, stdio: ["ignore","pipe","ignore"] }).toString().trim();
    const dirty = !!execSync("git status --porcelain", { cwd, stdio: ["ignore","pipe","ignore"] }).toString().trim();
    return { rev, dirty };
  } catch { return { rev: "(no git)", dirty: false }; }
}

const sock = io(HUB, { transports:["websocket"] });
function beat(){ sock.emit('aaa/heartbeat',{ id, role, host: process.env.HOSTNAME||'local', cwd, git: gitInfo() }); }

sock.on('connect', ()=>{ beat(); setInterval(beat, 5000); console.log(`❤️  ${id} → ${HUB} @ ${cwd}`); });

sock.on('aaa/task', t=>{
  if (t?.name === 'e2e:pw-shard' && typeof t?.cmd === 'string') {
    console.log(`▶️  ${id} ${t.cmd}`); spawn(t.cmd, { shell:true, cwd, stdio:'inherit' });
  }
});

sock.on('aaa/probe', ()=> {
  sock.emit('aaa/report', { id, role, host: process.env.HOSTNAME||'local', cwd, git: gitInfo(), ts: Date.now() });
});
MJS

# 2) Orchestrator: probe and print a table
cat > "$SCRIPTS/synergy-probe.mjs" <<'MJS'
import { io } from "socket.io-client";
const HUB = process.env.SYNERGY_URL || `ws://localhost:${process.env.HUB_PORT||8899}`;
const sock = io(HUB, { transports:["websocket"] });
const rows = [];
sock.on('connect', ()=>{ console.log(`🧠 Probe → ${HUB}`); sock.emit('aaa/probe'); setTimeout(done, 2500); });
sock.on('aaa/report', r=> rows.push(r));
function done(){
  const uniq = (arr, sel)=>[...new Set(arr.map(sel))];
  console.log("\nID\tHOST\tROLE\tCWD\tREV\tDIRTY");
  for (const r of rows) console.log(`${r.id}\t${r.host}\t${r.role}\t${r.cwd}\t${r.git.rev}\t${r.git.dirty}`);
  const hosts = uniq(rows, r=>r.host), paths = uniq(rows, r=>r.cwd), revs = uniq(rows, r=>r.git.rev), dirtys = uniq(rows, r=>r.git.dirty);
  console.log("\nSummary:", { hosts, paths, revs, dirtys });
  if (hosts.length>1) console.log("⚠️ Multiple hosts detected — uncommitted changes won't propagate automatically.");
  if (paths.length>1) console.log("⚠️ Mixed working directories — set PW_CWD or restart sidecars from repo root.");
  if (dirtys.includes(true) && revs.length>1) console.log("⚠️ Mixed git revs AND dirty state — commit or sync before distributed runs.");
  process.exit(0);
}
MJS

# 3) Optional: rsync helper to push current tree to other servers (no git)
cat > "$SCRIPTS/sync-remote.sh" <<'BASH'
#!/usr/bin/env bash
set -euo pipefail
# Edit REMOTE_TARGETS with your list (user@host:/abs/path/to/repo)
REMOTE_TARGETS=(
  # example:
  # "ubuntu@10.0.0.12:/home/ubuntu/aican-repo"
)
SRC="${1:-$(pwd)}"
for T in "${REMOTE_TARGETS[@]}"; do
  echo "➡️  rsync to $T"
  rsync -az --delete --exclude .git --exclude node_modules "$SRC"/ "$T"/
done
BASH
chmod +x "$SCRIPTS/sync-remote.sh"

echo "✅ Sidecar & probe ready."
echo "Next:"
echo "  1) Ensure PM2 is running sidecars (or restart them) so the new sidecar code loads."
echo "  2) Probe: node scripts/synergy-probe.mjs"
echo "  3) If multiple hosts, either git push/pull OR edit scripts/sync-remote.sh and run it."
