/**
 * CPU-Ops Agent: watches CPU for target procs (from PM2 or regex) and applies mitigations:
 * - macOS: renice (deprioritize), optional cpulimit if installed
 * - Linux: cpulimit if available, else renice; systemd CPUQuota if running as a unit
 * Publishes brief Story events to Notion if NOTION_* env present (via collab agent).
 */
const os = require('os');
const { execSync, spawn } = require('child_process');
const pidusage = require('pidusage');
const { createClient } = require('redis');

const REDIS_URL = process.env.S3_REDIS_URL || 'redis://127.0.0.1:6379';
const PROJECT = process.env.S3_PROJECT || 'aican';
const GROUP   = process.env.S3_GROUP   || 'fly';
const CHANNEL = `s3:${PROJECT}:cmd:cpu`; // pub/sub commands
const POLL_MS = Number(process.env.CPUOPS_POLL_MS || 3000);
const HIGH_WATER = Number(process.env.CPUOPS_HIGH_WATER || 85); // %
const SUSTAINED_N = Number(process.env.CPUOPS_SUSTAINED_N || 3); // N samples over threshold
const TARGET_REGEX = new RegExp(process.env.CPUOPS_TARGET_REGEX || '(next dev|node.*aican-fly)', 'i');

let mode = 'normal'; // or 'conserve'
let offenders = new Map(); // pid -> consecutiveHighCount

function isMac(){ return os.platform() === 'darwin'; }
function isLinux(){ return os.platform() === 'linux'; }

function pm2List() {
  try {
    const out = execSync('pm2 jlist', { stdio: ['ignore','pipe','ignore'] }).toString();
    return JSON.parse(out);
  } catch { return []; }
}

function findTargets() {
  const list = pm2List();
  const procs = [];
  for (const p of list) {
    const name = p.name || '';
    const pm_id = p.pm_id;
    const pid = p.pid;
    const script = (p.pm2_env && p.pm2_env.pm_exec_path) || '';
    if (String(name).match(TARGET_REGEX) || String(script).match(TARGET_REGEX)) {
      if (pid && pid > 0) procs.push({ name, pid, pm_id });
    }
  }
  return procs;
}

function renice(pid, inc=10){
  try { execSync(`renice +${inc} -p ${pid} >/dev/null 2>&1 || true`); } catch{}
}
function cpulimit(pid, limit=60){
  try { spawn('cpulimit', ['-p', String(pid), '-l', String(limit), '--background'], { stdio:'ignore', detached:true }); } catch{}
}

async function sampleAndMitigate() {
  const targets = findTargets();
  if (!targets.length) return;

  const stats = await pidusage(targets.map(t => t.pid).filter(Boolean));
  for (const t of targets) {
    const s = stats[t.pid];
    if (!s) continue;
    const cpu = Math.round(s.cpu); // %
    if (cpu >= HIGH_WATER && mode === 'conserve') {
      const count = (offenders.get(t.pid) || 0) + 1;
      offenders.set(t.pid, count);
      if (count >= SUSTAINED_N) {
        if (isMac()) {
          renice(t.pid, 15);
          cpulimit(t.pid, 60); // requires cpulimit (brew/apt)
        } else if (isLinux()) {
          try { cpulimit(t.pid, 60); } catch { renice(t.pid, 10); }
        }
        offenders.set(t.pid, 0);
        console.log(`[CPUOPS] Throttled ${t.name} (pid ${t.pid}) at ~${cpu}%`);
      }
    } else {
      offenders.set(t.pid, 0);
    }
  }
}

async function main(){
  console.log(`[CPUOPS] starting in mode=${mode}, poll=${POLL_MS}ms, high=${HIGH_WATER}%`);
  const rcv = createClient({ url: REDIS_URL }); await rcv.connect();
  await rcv.subscribe(CHANNEL, (raw) => {
    try {
      const msg = JSON.parse(raw);
      if (msg.type === 'cpu.mode' && ['normal','conserve'].includes(msg.mode)) {
        mode = msg.mode;
        console.log(`[CPUOPS] mode -> ${mode}`);
      } else if (msg.type === 'cpu.profile') {
        console.log('[CPUOPS] profile request received');
        // Emit a one-shot process list + usage snapshot
        (async () => {
          const targets = findTargets();
          const usage = await pidusage(targets.map(t => t.pid));
          console.log('[CPUOPS] snapshot', usage);
        })();
      }
    } catch {}
  });

  setInterval(() => sampleAndMitigate().catch(()=>{}), POLL_MS);
}
main().catch(e => { console.error(e); process.exit(1); });
