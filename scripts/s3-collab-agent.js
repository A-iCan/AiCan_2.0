#!/usr/bin/env node
const { createClient } = require('redis');
const { spawn } = require('cross-spawn');
const http = require('http');

const NOTION_WEBHOOK_URL = process.env.NOTION_WEBHOOK_URL || "";

function log(...args) {
  console.log(new Date().toISOString(), '[S3-COLLAB]', ...args);
}

async function notion(message) {
  if (!NOTION_WEBHOOK_URL) return;
  try {
    const url = new URL(NOTION_WEBHOOK_URL);
    const body = JSON.stringify({ message, source: 's3-collab-agent' });
    const opts = { method: 'POST', headers: { 'Content-Type': 'application/json' } };

    // Using node-fetch style but with native fetch if available
    if (typeof fetch !== 'undefined') {
      await fetch(url, { ...opts, body });
    } else {
      // Fallback for older Node versions
      const https = require('https');
      const req = https.request(url, opts, (res) => res.resume());
      req.write(body);
      req.end();
    }
    log('📝 Posted to Notion:', message.slice(0, 50) + '...');
  } catch (e) {
    log('❌ Notion webhook failed:', e.message);
  }
}

async function curl(url, timeout = 2500) {
  return new Promise((resolve) => {
    const req = http.get(url, res => {
      res.resume();
      resolve(res.statusCode);
    });
    req.setTimeout(timeout, () => {
      req.destroy();
      resolve(0);
    });
    req.on('error', () => resolve(0));
  });
}

function sh(cmd, args = [], opts = {}) {
  return new Promise((resolve, reject) => {
    log('🔧 Running:', cmd, args.join(' '));
    const p = spawn(cmd, args, { stdio: 'inherit', shell: false, ...opts });
    p.on('close', code => code === 0 ? resolve(0) : reject(code));
  });
}

const GROUP = process.env.S3_GROUP || "fly";
const PROJECT = process.env.S3_PROJECT || "aican";
function redisGet(key){ return require('child_process').execSync(`redis-cli GET ${key} | sed '1d'`,{encoding:'utf8'}); }

async function handle(msg) {
  const { type, payload, group, project } = msg;
  if ((project||PROJECT)!==PROJECT || (group||GROUP)!==GROUP) {
    return log(`Ignore task for ${project}/${group}; this agent is ${PROJECT}/${GROUP}`);
  }
  log('🎯 Handling:', type, payload ? JSON.stringify(payload).slice(0, 100) : '');

  switch (type) {
    case 'health.check': {
      const ports = [3000, 3001, 8081];
      let ok = 0;

      for (const p of ports) {
        const code = await curl(`http://localhost:${p}/api/health`);
        if (code === 200) ok++;
        log(`Port ${p}: ${code === 200 ? '✅' : '❌'} (${code})`);
      }

      const status = `S³ Health: ${ok}/${ports.length} OK`;
      log(status);
      await notion(status);
      break;
    }

    case 'deploy.vercel': {
      log('🚀 Starting Vercel deployment...');
      await notion('🚀 S³ Deploy: Starting Vercel deployment...');

      try {
        await sh('bash', ['-lc', 'cd ~/AiCan_2.0/aicanfly && npx vercel --prod']);
        const status = '✅ S³ Deploy: Vercel --prod complete';
        log(status);
        await notion(status);
      } catch (e) {
        const status = `❌ S³ Deploy: Failed with code ${e}`;
        log(status);
        await notion(status);
      }
      break;
    }

    case 'tmux.list': {
      await sh('bash', ['-lc', 'tmux list-sessions || echo "No sessions"']);
      break;
    }

    case 'tmux.run': {
      const role = (payload && payload.role) || 'web';
      const json = redisGet(`s3:${PROJECT}:group:${GROUP}:role:${role}`);
      let addr=""; try { addr = JSON.parse(json).pane_addr || ""; } catch {}
      if(!addr){ log('No pane_addr for role', role); break; }
      const keys = (payload && payload.keys) || 'C-c';
      await sh('bash',['-lc',`tmux send-keys -t ${addr} ${JSON.stringify(keys)} C-m`]);
      log(`📺 Sent to registry-resolved ${addr} (role: ${role}):`, keys);
      break;
    }

    case 'bridge.task': {
      // forward to the other group (e.g., dev->fly or fly->dev)
      const targetGroup = (payload && payload.targetGroup) || (GROUP==='fly'?'dev':'fly');
      await pub({ ...payload.inner, project: PROJECT, group: targetGroup });
      break;
    }

    case 'notion.post': {
      const text = (payload && payload.text) || 'S³ Synergy Bus ping';
      await notion(text);
      log('📝 Manual Notion post:', text);
      break;
    }

    case 'system.status': {
      const status = `S³ System: Redis connected, Collab Agent active`;
      log(status);
      await notion(status);
      break;
    }

    default:
      log('❓ Unknown message type:', type);
      await notion(`❓ S³ Unknown: ${type}`);
  }
}

async function main() {
  log('🤖 Starting S³ Collab Agent...');

  const client = createClient();
  await client.connect();

  const sub = client.duplicate();
  await sub.connect();

  await sub.subscribe('s3.tasks', (raw) => {
    try {
      const msg = JSON.parse(raw);
      handle(msg).catch(err => log('❌ Handler error:', err));
    } catch {
      log('❌ Bad message:', raw);
    }
  });

  log('✅ S³ Collab Agent ready on channel s3.tasks');
  await notion('🤖 S³ Collab Agent: Online and monitoring bus');

  // Graceful shutdown
  process.on('SIGINT', async () => {
    log('🛑 Shutting down S³ Collab Agent...');
    await notion('🛑 S³ Collab Agent: Shutting down');
    await sub.quit();
    await client.quit();
    process.exit(0);
  });
}

if (require.main === module) {
  main().catch(err => {
    console.error('💥 S³ Collab Agent crashed:', err);
    process.exit(1);
  });
}
