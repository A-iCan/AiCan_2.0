#!/usr/bin/env node
const WebSocket = require('ws');
const chokidar = require('chokidar');
const fs = require('fs');
const { exec } = require('child_process');

const PORT = 9000;
const BASE_PATH = '/Users/nguythe/DevAge/s23g';

const wss = new WebSocket.Server({ port: PORT });
console.log('[DASHBOARD] WebSocket server v2 running on ws://localhost:' + PORT);

function broadcast(data) {
  wss.clients.forEach(client => {
    if (client.readyState === WebSocket.OPEN) {
      client.send(JSON.stringify(data));
    }
  });
}

const coordWatcher = chokidar.watch(BASE_PATH + '/coordination/*.json', {
  persistent: true,
  ignoreInitial: true
});

coordWatcher.on('add', path => {
  try {
    const data = JSON.parse(fs.readFileSync(path, 'utf8'));
    broadcast(data);
    console.log('[COORD] ' + data.from + '→' + data.to);
  } catch (e) {}
});

function pollSystemStatus() {
  try {
    let payload = {
      agents: [],
      golden_signals: {
        latency_p95_ms: 0,
        error_rate: 0,
        throughput: 0,
        saturation_cpu: 0
      }
    };
    
    if (fs.existsSync(BASE_PATH + '/agent_registry_live.json')) {
      const liveData = JSON.parse(fs.readFileSync(BASE_PATH + '/agent_registry_live.json', 'utf8'));
      payload.agents = liveData.agents || [];
      payload.golden_signals = liveData.golden_signals || payload.golden_signals;
    }
    
    broadcast({
      schema: 'v2',
      type: 'STATUS',
      from: 'DASHBOARD_SERVER',
      to: 'USER',
      priority: 'P3_LOW',
      payload: payload
    });
  } catch (e) {}
}

setInterval(pollSystemStatus, 10000);

wss.on('connection', ws => {
  console.log('[CLIENT] Connected');
  pollSystemStatus();
});

pollSystemStatus();
