// Mint a short-lived installation access token for the AiCan-Orchestrator App
// Inputs: env ORCHESTRATOR_APP_ID, ORCHESTRATOR_PRIVATE_KEY, GITHUB_REPOSITORY
// Output to GITHUB_OUTPUT: GITHUB_APP_TOKEN=<token>

import jwt from 'jsonwebtoken';
import fs from 'fs';

const appId = process.env.ORCHESTRATOR_APP_ID;
const pk = process.env.ORCHESTRATOR_PRIVATE_KEY;
const repoFull = process.env.GITHUB_REPOSITORY; // owner/repo
const ghApi = 'https://api.github.com';

if (!appId || !pk || !repoFull) {
  console.error('Missing env: ORCHESTRATOR_APP_ID / ORCHESTRATOR_PRIVATE_KEY / GITHUB_REPOSITORY');
  process.exit(1);
}

const now = Math.floor(Date.now() / 1000);
const appJwt = jwt.sign({ iat: now - 60, exp: now + 9 * 60, iss: appId }, pk, { algorithm: 'RS256' });

const headers = {
  'Authorization': `Bearer ${appJwt}`,
  'Accept': 'application/vnd.github+json',
  'X-GitHub-Api-Version': '2022-11-28'
};

const installationResp = await fetch(`${ghApi}/repos/${repoFull}/installation`, { headers });
if (!installationResp.ok) {
  const txt = await installationResp.text();
  console.error('Failed to get installation id:', installationResp.status, txt);
  process.exit(1);
}
const installation = await installationResp.json();
const instId = installation.id;

const tokenResp = await fetch(`${ghApi}/app/installations/${instId}/access_tokens`, { method: 'POST', headers });
if (!tokenResp.ok) {
  const txt = await tokenResp.text();
  console.error('Failed to mint installation token:', tokenResp.status, txt);
  process.exit(1);
}
const tokenJson = await tokenResp.json();
const token = tokenJson.token;

const out = process.env.GITHUB_OUTPUT;
if (!out) {
  console.log(`GITHUB_APP_TOKEN=${token}`);
} else {
  fs.appendFileSync(out, `GITHUB_APP_TOKEN=${token}\n`);
}
console.log('Minted GitHub App installation token');

