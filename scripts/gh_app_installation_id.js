/**
 * Prints installation id for repo using GitHub App JWT creds from env:
 * ORCHESTRATOR_APP_ID, ORCHESTRATOR_PRIVATE_KEY, TARGET_REPO
 */
const jwt = require('jsonwebtoken');
const https = require('https');

const appId = process.env.ORCHESTRATOR_APP_ID;
const pk = (process.env.ORCHESTRATOR_PRIVATE_KEY || '').replace(/\\n/g, '\n');
const repo = process.env.TARGET_REPO || 'teano-uTTu-9788/AiCan_2.0';

if (!appId || !pk) { 
  console.error('Missing ORCHESTRATOR_APP_ID or ORCHESTRATOR_PRIVATE_KEY'); 
  process.exit(2); 
}

const now = Math.floor(Date.now()/1000);
const appJwt = jwt.sign({ iat: now-60, exp: now+9*60, iss: appId }, pk, { algorithm: 'RS256' });

function get(path) {
  return new Promise((res, rej) => {
    const req = https.request({
      hostname: 'api.github.com',
      path,
      method: 'GET',
      headers: { 
        'Authorization': `Bearer ${appJwt}`, 
        'Accept':'application/vnd.github+json', 
        'User-Agent':'AiCan-Orchestrator' 
      }
    }, r => {
      let d=''; 
      r.on('data',c=>d+=c); 
      r.on('end',()=> res({status:r.statusCode,body:d}));
    });
    req.on('error', rej); 
    req.end();
  });
}

(async () => {
  const path = `/repos/${repo}/installation`;
  const { status, body } = await get(path);
  if (status !== 200) { 
    console.error('Failed:', status, body); 
    process.exit(1); 
  }
  const j = JSON.parse(body);
  console.log(j.id);
})();
