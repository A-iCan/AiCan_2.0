/**
 * JWT Lane E2E Test: Agent → Bridge → PR (no user relay)
 * Mints RS256 JWT and POSTs directive to dual-lane bridge
 */
const fs = require('fs');
const jwt = require('jsonwebtoken');
const https = require('https');

const privateKey = fs.readFileSync(process.env.SERVICE_JWT_PRIVATE_KEY_PATH, 'utf8');
const agentId = process.env.AGENT_ID || 'AutonomousCodeImprover';
const audience = process.env.BRIDGE_AUD || 'AiCan-Bridge';
const bridgeURL = process.env.BRIDGE_URL || 'http://localhost:3001/agent';

const now = Math.floor(Date.now()/1000);
const token = jwt.sign({ 
  iss: 'AiCan-Service',
  sub: agentId, 
  aud: audience, 
  agent_id: agentId,
  iat: now, 
  exp: now+300 
}, privateKey, { algorithm: 'RS256' });

const directive = {
  action: "create_pr",
  repo: "teano-uTTu-9788/AiCan_2.0",
  branch: `feat/jwt-e2e-${Date.now()}`,
  files: {
    "docs/JWT_E2E_TEST.md": `# JWT E2E Test\n\n✅ No user relay - Posted by ${agentId}\n\nTimestamp: ${new Date().toISOString()}\n`
  },
  title: `[${agentId}] JWT Lane E2E - No User Relay`,
  body: `This PR validates zero-relay communication:\n\n- Agent: ${agentId}\n- Lane: JWT (server-side)\n- Auth: RS256 signature\n- Timestamp: ${new Date().toISOString()}`,
  installation_id: parseInt(process.env.INSTALLATION_ID || '0')
};

console.log('📤 JWT E2E Test');
console.log(`   Agent: ${agentId}`);
console.log(`   Bridge: ${bridgeURL}`);
console.log(`   Installation ID: ${directive.installation_id}`);

const url = new URL(bridgeURL);
const isHttps = url.protocol === 'https:';
const httpModule = isHttps ? https : require('http');

const data = JSON.stringify(directive);
const opt = { 
  hostname: url.hostname, 
  port: url.port || (isHttps ? 443 : 80), 
  path: url.pathname, 
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json',
    'Content-Length': Buffer.byteLength(data)
  },
  rejectUnauthorized: false 
};

const req = httpModule.request(opt, r => { 
  let d=''; 
  r.on('data', c => d+=c); 
  r.on('end', () => {
    console.log(`\n✅ Response: ${r.statusCode}`);
    try {
      const result = JSON.parse(d);
      console.log(JSON.stringify(result, null, 2));
    } catch(e) {
      console.log(d);
    }
  });
});

req.on('error', e => {
  console.error('❌ Error:', e.message);
  process.exit(1);
});

req.write(data); 
req.end();
