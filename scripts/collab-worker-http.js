#!/usr/bin/env node
const http = require('http');
const https = require('https');
const { URL } = require('url');

const NOTION_WEBHOOK_URL = process.env.NOTION_WEBHOOK_URL || "";
const VERCEL_DEPLOY_HOOK_URL = process.env.VERCEL_DEPLOY_HOOK_URL || "";
const HEALTH_URLS = (process.env.HEALTH_URLS || "https://aican-fly.vercel.app/api/health")
  .split(",").map(s => s.trim()).filter(Boolean);

function log(...args){
  console.log(new Date().toISOString(), '[S3-WORKER]', ...args);
}

async function httpRequest(url, body, method = 'POST') {
  return new Promise((resolve, reject) => {
    const u = new URL(url);
    const isHttps = u.protocol === 'https:';
    const client = isHttps ? https : http;
    const port = u.port || (isHttps ? 443 : 80);

    const options = {
      hostname: u.hostname,
      port: port,
      path: u.pathname + (u.search || ""),
      method: method,
      headers: {
        'Content-Type': 'application/json',
        'User-Agent': 'S3-Collab-Worker/1.0'
      }
    };

    const req = client.request(options, (res) => {
      res.resume();
      resolve(res.statusCode || 0);
    });

    req.on('error', reject);
    req.setTimeout(10000, () => {
      req.destroy();
      resolve(0);
    });

    if (body && method === 'POST') {
      req.write(JSON.stringify(body));
    }
    req.end();
  });
}

async function get(url, timeout = 5000) {
  return new Promise((resolve) => {
    const u = new URL(url);
    const isHttps = u.protocol === 'https:';
    const client = isHttps ? https : http;
    const port = u.port || (isHttps ? 443 : 80);

    const req = client.request({
      hostname: u.hostname,
      port: port,
      path: u.pathname + (u.search || ""),
      method: 'GET',
      timeout: timeout
    }, (res) => {
      res.resume();
      resolve(res.statusCode || 0);
    });

    req.on('timeout', () => {
      req.destroy();
      resolve(0);
    });
    req.on('error', () => resolve(0));
    req.end();
  });
}

async function notion(message) {
  if (!NOTION_WEBHOOK_URL) return 204;
  try {
    const code = await httpRequest(NOTION_WEBHOOK_URL, { message, source: 's3-collab-worker' });
    return code;
  } catch (e) {
    log('❌ Notion webhook error:', e.message);
    return 500;
  }
}

async function handle({ type, payload }) {
  log('🎯 Handling task:', type);

  switch (type) {
    case 'health.check': {
      let ok = 0;
      const results = [];

      for (const url of HEALTH_URLS) {
        const code = await get(url);
        const status = code === 200;
        if (status) ok++;
        results.push({ url, code, ok: status });
        log(`Health check ${url}: ${status ? '✅' : '❌'} (${code})`);
      }

      const msg = `🏥 S³ Health: ${ok}/${HEALTH_URLS.length} OK`;
      log(msg);
      await notion(msg);

      return {
        ok,
        total: HEALTH_URLS.length,
        healthy: ok === HEALTH_URLS.length,
        results
      };
    }

    case 'deploy.vercel': {
      if (!VERCEL_DEPLOY_HOOK_URL) {
        return { error: 'VERCEL_DEPLOY_HOOK_URL not configured' };
      }

      log('🚀 Triggering Vercel deployment...');
      await notion('🚀 S³ Deploy: Triggering Vercel deployment...');

      try {
        const code = await httpRequest(VERCEL_DEPLOY_HOOK_URL, {
          source: 's3-collab-worker',
          timestamp: new Date().toISOString()
        });

        const success = code >= 200 && code < 300;
        const msg = success ?
          '✅ S³ Deploy: Vercel hook triggered successfully' :
          `❌ S³ Deploy: Hook failed (${code})`;

        log(msg);
        await notion(msg);

        return { status: code, success };
      } catch (e) {
        const msg = `❌ S³ Deploy: Hook error - ${e.message}`;
        log(msg);
        await notion(msg);
        return { error: e.message };
      }
    }

    case 'notion.post': {
      const text = (payload && payload.text) || 'S³ Synergy Bus ping from cloud worker';
      const code = await notion(text);
      log('📝 Manual Notion post:', text);
      return { ok: code < 300, status: code };
    }

    case 'system.ping': {
      const msg = `🤖 S³ Cloud Worker: Online and ready`;
      log(msg);
      await notion(msg);
      return {
        status: 'online',
        timestamp: new Date().toISOString(),
        worker: 'collab-worker-http',
        version: '1.0'
      };
    }

    default:
      const msg = `❓ S³ Unknown task: ${type}`;
      log(msg);
      await notion(msg);
      return { error: 'unknown_task', type };
  }
}

const server = http.createServer(async (req, res) => {
  // Health endpoint for the worker itself
  if (req.method === 'GET' && req.url === '/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    return res.end(JSON.stringify({
      status: 'healthy',
      service: 's3-collab-worker',
      timestamp: new Date().toISOString()
    }));
  }

  // Task endpoint
  if (req.method === 'POST' && req.url === '/task') {
    let body = '';
    req.on('data', chunk => body += chunk);
    req.on('end', async () => {
      try {
        const json = JSON.parse(body || '{}');
        const result = await handle(json);

        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify(result));
      } catch (e) {
        log('❌ Handler error:', e.message);
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: 'Invalid JSON or handler error' }));
      }
    });
    return;
  }

  // 404 for everything else
  res.writeHead(404);
  res.end('Not found');
});

const port = process.env.PORT || 8080;
server.listen(port, () => {
  log(`🌩️ S³ Cloud Worker listening on port ${port}`);
  log(`Health URLs: ${HEALTH_URLS.join(', ')}`);
  log(`Notion webhook: ${NOTION_WEBHOOK_URL ? 'configured' : 'not configured'}`);
  log(`Vercel deploy hook: ${VERCEL_DEPLOY_HOOK_URL ? 'configured' : 'not configured'}`);
});
