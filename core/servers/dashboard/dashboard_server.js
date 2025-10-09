#!/usr/bin/env node
const WebSocket = require('ws');
const chokidar = require('chokidar');
const fs = require('fs');

const PORT = 9000;
const BASE_PATH = '/Users/nguythe/DevAge/s23g';
const wss = new WebSocket.Server({ port: PORT });

console.log('[DASHBOARD] Running on ws://localhost:' + PORT);

function broadcast(data) {
  wss.clients.forEach(client => {
    if (client.readyState === WebSocket.OPEN) {
      client.send(JSON.stringify(data));
    }
  });
}

chokidar.watch(BASE_PATH + '/coordination/*.json', {
  persistent: true,
  ignoreInitial: true
}).on('add', path => {
  try {
    const data = JSON.parse(fs.readFileSync(path, 'utf8'));
    broadcast(data);
    console.log('[COORD] ' + data.from + '→' + data.to);
  } catch (e) {}
});

function pollAgents() {
  try {
    if (fs.existsSync(BASE_PATH + '/agent_registry_live.json')) {
      const reg = JSON.parse(fs.readFileSync(BASE_PATH + '/agent_registry_live.json', 'utf8'));
      broadcast({
        schema: 'v2',
        type: 'STATUS',
        from: 'DASHBOARD_SERVER',
        to: 'USER',
        payload: {
          agents: reg.agents || [],
          golden_signals: reg.golden_signals || {}
        }
      });
      console.log('[POLL] Agents: ' + (reg.agents ? reg.agents.length : 0));
    }
  } catch (e) {}
}

setInterval(pollAgents, 10000);
wss.on('connection', ws => {
  console.log('[CLIENT] Connected');
  pollAgents();
});
pollAgents();
