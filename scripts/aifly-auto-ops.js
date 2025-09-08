#!/usr/bin/env node
/**
 * AiFly Auto Terminal Response Agent
 * - Watches PM2 bus for aicanfly-* / aifly-web
 * - Restarts on stop/exit/errored
 * - Polls /api/health and restarts dev when down
 * - Spot-fixes common log issues (brew EACCES tmp; Next "run dev" miss)
 *
 * Requires: Node >=18 (global fetch), pm2, chokidar
 */
const pm2 = require('pm2');
const { exec } = require('node:child_process');
const { join, basename } = require('node:path');
const os = require('node:os');
const fs = require('node:fs');
const chokidar = require('chokidar');

const AIFLY_PROCS = [
  'aicanfly-collab','aicanfly-research','aicanfly-design',
  'aicanfly-dev','aicanfly-qa','aicanfly-deploy','aicanfly-brand',
  'aifly-web', 'sre-unified-dashboard', 'pm2-agent-manager'
];

const APP_DIR = process.env.AIFLY_APP_DIR || join(process.env.HOME, 'AiCan_2.0', 'aican-dev');
const DEV_SCRIPT = process.env.AIFLY_DEV_SCRIPT || `${process.env.HOME}/.aifly/fly_dev.sh start`;
const HEALTH = process.env.AIFLY_HEALTH || 'http://localhost:3000/api/health';
const PM2_LOG_DIR = process.env.PM2_LOG_DIR || join(os.homedir(), '.pm2', 'logs');
const POLL_MS = parseInt(process.env.AIFLY_HEALTH_EVERY_MS || '15000', 10);

// SRE Dashboard integration
const SRE_ENDPOINT = 'http://localhost:3001/api/pm2';

function sh(cmd, opts = {}) {
  return new Promise(res => exec(cmd, { shell: '/bin/bash', ...opts }, (_e, stdout, stderr) => {
    if (stdout?.trim()) console.log(stdout.trim());
    if (stderr?.trim()) console.warn(stderr.trim());
    res({ stdout, stderr });
  }));
}

async function ensureDevUp() {
  try {
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), 3500);
    const r = await fetch(HEALTH, { signal: ctrl.signal });
    clearTimeout(t);
    if (r.ok) {
      console.log('✅ Health check passed');
      return true;
    }
  } catch (e) {
    console.log(`⚠️  Health check failed: ${e.message}`);
  }

  console.log('🔄 Health failed; attempting recovery...');

  // Try to restart SRE dashboard
  await sh('pkill -f "sre_unified_dashboard.py" || true');
  await sh(`cd "${APP_DIR}" && nohup python3 sre_unified_dashboard.py &`);

  // Alternative: try PM2 restart
  try {
    await sh('pm2 restart sre-unified-dashboard || true');
  } catch (e) {
    console.log('PM2 restart fallback failed');
  }

  return false;
}

// Auto-fix: brew EACCES on /private/tmp → use HOMEBREW_TEMP
async function brewTmpFix() {
  const tmp = `${os.homedir()}/Library/Caches/Homebrew/Temp`;
  await sh(`mkdir -p "${tmp}" && export HOMEBREW_TEMP="${tmp}"`);

  // Update ~/.zshrc if not already present
  const zshrc = join(os.homedir(), '.zshrc');
  if (fs.existsSync(zshrc)) {
    const content = fs.readFileSync(zshrc, 'utf8');
    if (!content.includes('HOMEBREW_TEMP')) {
      fs.appendFileSync(zshrc, `\nexport HOMEBREW_TEMP="${tmp}"\n`);
    }
  }

  console.log(`✅ Set HOMEBREW_TEMP=${tmp}. Re-run brew command.`);
}

// Auto-fix: Next "Unknown command: run dev" → start via next CLI
async function nextDevFallback() {
  await sh(`bash -lc 'cd "${APP_DIR}" && pm2 delete aifly-web >/dev/null 2>&1 || true && pm2 start "npx next dev" --name aifly-web --cwd "${APP_DIR}"'`);
  console.log('✅ Switched aifly-web to Next CLI (next dev).');
}

// SRE Dashboard notification
async function notifySRE(event, processName, status = 'recovered') {
  try {
    const payload = {
      timestamp: new Date().toISOString(),
      event: event,
      process: processName,
      status: status,
      agent: 'aifly-auto-ops'
    };

    const response = await fetch(`${SRE_ENDPOINT}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (response.ok) {
      console.log(`📊 SRE notified: ${event} for ${processName}`);
    }
  } catch (e) {
    // Silent fail for SRE notifications
  }
}

function watchLogs() {
  const glob = join(PM2_LOG_DIR, '*.log');
  console.log(`📜 Watching logs in ${PM2_LOG_DIR}`);

  if (!fs.existsSync(PM2_LOG_DIR)) {
    console.log('⚠️  PM2 log directory not found, creating...');
    fs.mkdirSync(PM2_LOG_DIR, { recursive: true });
  }

  const w = chokidar.watch(glob, {
    ignoreInitial: true,
    awaitWriteFinish: { stabilityThreshold: 500 }
  });

  w.on('change', (file) => {
    const name = basename(file);
    fs.readFile(file, 'utf8', async (err, data) => {
      if (err) return;

      const tail = data.slice(-1200); // last chunk

      // Detect and fix brew EACCES issue
      if (/Permission denied .*\/private\/tmp/.test(tail) && /Homebrew|brew/.test(tail)) {
        console.log(`🧯 Detected brew EACCES in ${name} → applying HOMEBREW_TEMP fix`);
        await brewTmpFix();
        await notifySRE('brew_fix_applied', name);
      }

      // Detect and fix Next.js "run dev" issue
      if (/Unknown command:\s*"run dev"/.test(tail)) {
        console.log(`🧰 Detected "Unknown command: run dev" in ${name} → switching to next dev`);
        await nextDevFallback();
        await notifySRE('next_dev_fix_applied', name);
      }

      // Detect critical errors
      if (/EADDRINUSE|port.*already in use/i.test(tail)) {
        console.log(`🚨 Port conflict detected in ${name}`);
        await notifySRE('port_conflict_detected', name, 'warning');
      }

      // Detect memory issues
      if (/out of memory|ENOMEM|heap out of memory/i.test(tail)) {
        console.log(`💾 Memory issue detected in ${name}`);
        await notifySRE('memory_issue_detected', name, 'critical');
      }
    });
  });

  w.on('error', (error) => {
    console.error('Log watcher error:', error.message);
  });
}

function onBus(bus) {
  bus.on('process:event', async (p) => {
    const ev = p?.event;
    const name = p?.process?.name;
    const pid = p?.process?.pid;

    if (!name) return;

    // Monitor all processes, not just AIFLY_PROCS for better observability
    const isAiFlyProcess = AIFLY_PROCS.some(proc => name.includes(proc));

    if (['exit','stopped','errored','restart overlimit','online','start'].includes(ev)) {
      console.log(`🛰  ${name} (${pid}) → ${ev}`);
      await notifySRE(`pm2_${ev}`, name, ev);
    }

    // Auto-restart critical AiFly processes
    if (isAiFlyProcess && ['exit','stopped','errored','restart overlimit'].includes(ev)) {
      console.log(`↻ Auto-restarting critical process: ${name}`);

      pm2.restart(name, async (err) => {
        if (err) {
          console.error('PM2 restart error:', err?.message);
          await notifySRE('restart_failed', name, 'error');
        } else {
          console.log(`✅ Successfully restarted ${name}`);
          await notifySRE('auto_restart_success', name, 'recovered');
        }
      });
    }
  });

  // Handle bus errors
  bus.on('error', (error) => {
    console.error('PM2 bus error:', error.message);
  });
}

// Graceful shutdown
process.on('SIGTERM', () => {
  console.log('🛑 SIGTERM received, shutting down gracefully...');
  pm2.disconnect();
  process.exit(0);
});

process.on('SIGINT', () => {
  console.log('🛑 SIGINT received, shutting down gracefully...');
  pm2.disconnect();
  process.exit(0);
});

// Main execution
(async () => {
  console.log('🤖 AiFly Auto Terminal Response Agent starting...');
  console.log(`📍 APP_DIR: ${APP_DIR}`);
  console.log(`🏥 HEALTH: ${HEALTH}`);
  console.log(`📊 SRE: ${SRE_ENDPOINT}`);
  console.log(`⏱️  Poll interval: ${POLL_MS}ms`);

  // Initial system check
  await notifySRE('agent_started', 'aifly-auto-ops', 'online');

  // Kick off health polling
  const healthInterval = setInterval(ensureDevUp, POLL_MS);
  await ensureDevUp();

  // Start log watcher
  try {
    watchLogs();
    console.log('📜 Log watcher started');
  } catch (e) {
    console.error('Failed to start log watcher:', e.message);
  }

  // Connect to PM2 bus
  pm2.connect((err) => {
    if (err) {
      console.error('PM2 connect error:', err.message);
      process.exit(2);
    }

    console.log('🔌 Connected to PM2');

    pm2.launchBus((e, bus) => {
      if (e) {
        console.error('PM2 bus error:', e.message);
        return;
      }
      console.log('🧭 PM2 bus connected - monitoring events');
      onBus(bus);
    });
  });

  // Keep alive
  console.log('✅ AiFly Auto Terminal Response Agent is now active');
  console.log('📊 Monitoring PM2 processes and health endpoints');
  console.log('🔄 Auto-healing enabled for all AiFly services');

})().catch((error) => {
  console.error('🚨 Fatal error:', error.message);
  process.exit(1);
});
