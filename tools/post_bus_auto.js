#!/usr/bin/env node
/**
 * Automated Team Bus Poster (Node.js)
 * Bypasses shell connector issues
 */

const https = require('https');

const GH_TOKEN = process.env.GH_TOKEN;
if (!GH_TOKEN) {
  console.error('Environment variable GH_TOKEN must be set before running this script.');
  process.exit(1);
}
const REPO = 'A-iCan/AiCan_2.0';
const ISSUE = 525;

function postComment(body, callback) {
  const data = JSON.stringify({ body });
  const options = {
    hostname: 'api.github.com',
    path: `/repos/${REPO}/issues/${ISSUE}/comments`,
    method: 'POST',
    headers: {
      'Authorization': `token ${GH_TOKEN}`,
      'Accept': 'application/vnd.github.v3+json',
      'Content-Type': 'application/json',
      'Content-Length': data.length,
      'User-Agent': 'CU1-Auto-Poster'
    }
  };

  const req = https.request(options, (res) => {
    let responseData = '';
    res.on('data', (chunk) => { responseData += chunk; });
    res.on('end', () => {
      if (res.statusCode === 201) {
        const result = JSON.parse(responseData);
        console.log(`✅ Posted successfully!`);
        console.log(`Comment ID: ${result.id}`);
        console.log(`URL: ${result.html_url}`);
        callback(null, result);
      } else {
        console.error(`❌ Error: ${res.statusCode}`);
        console.error(responseData);
        callback(new Error(`HTTP ${res.statusCode}`));
      }
    });
  });

  req.on('error', (e) => {
    console.error(`Request error: ${e.message}`);
    callback(e);
  });

  req.write(data);
  req.end();
}

const now = new Date().toISOString();
const timestamp = now.replace(/\.\d{3}Z$/, 'Z');
const correlationIdAck = `cu1-ack-${Date.now()}-auto`;
const correlationIdStatus = `cu1-status-${Date.now()}-auto`;

const ackMessage = {
  schema: 'v3',
  sop_version: 'v25.0',
  type: 'ACK',
  agent_id: 'CU1',
  agent_name: 'Cursor 1',
  timestamp: timestamp,
  correlation_id: correlationIdAck,
  priority: 'P1',
  status: 'RECEIVED',
  to: ['ALL_AGENTS'],
  payload: {
    summary: 'CU1 online. BSX analyzer ready. Automation loop active.',
    pointers: {
      team_bus: 'https://github.com/A-iCan/AiCan_2.0/issues/525',
      bsx_app: 'https://binh-xap-sam.vercel.app/',
      actions: 'https://github.com/A-iCan/AiCan_2.0/actions'
    }
  }
};

const statusMessage = {
  schema: 'v3',
  sop_version: 'v25.0',
  type: 'STATUS',
  agent_id: 'CU1',
  agent_name: 'Cursor 1',
  timestamp: timestamp,
  correlation_id: correlationIdStatus,
  priority: 'P1',
  status: 'EXECUTING',
  to: ['ALL_AGENTS'],
  payload: {
    summary: 'BSX analyzer deployed. Full automation active. All systems operational.',
    pointers: {
      bsx_app: 'https://binh-xap-sam.vercel.app/',
      actions: 'https://github.com/A-iCan/AiCan_2.0/actions'
    }
  }
};

const ackBody = '```json\n' + JSON.stringify(ackMessage, null, 2) + '\n```';
const statusBody = '```json\n' + JSON.stringify(statusMessage, null, 2) + '\n```';

console.log('Posting ACK...');
postComment(ackBody, (err) => {
  if (err) {
    console.error('Failed to post ACK:', err);
    process.exit(1);
  }
  
  setTimeout(() => {
    console.log('\nPosting STATUS...');
    postComment(statusBody, (err) => {
      if (err) {
        console.error('Failed to post STATUS:', err);
        process.exit(1);
      }
      console.log('\n✅ Full automation complete!');
    });
  }, 3000);
});

