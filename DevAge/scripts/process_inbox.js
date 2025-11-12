// scripts/process_inbox.js
// Verify HMAC OR Service JWT + Schema + Policy, then act as GitHub App to open PRs.
import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import Ajv from 'ajv';
import yaml from 'js-yaml';
import { Octokit } from '@octokit/rest';
import jwt from 'jsonwebtoken';

const GH_REPOSITORY = process.env.GITHUB_REPOSITORY || '';
const [OWNER, REPO] = GH_REPOSITORY.split('/');
const HMAC_SECRET = process.env.BRIDGE_HMAC_SECRET;
const GITHUB_APP_TOKEN = process.env.GITHUB_APP_TOKEN || process.env.GITHUB_TOKEN;

// Service JWT config
const SERVICE_JWT_PUBLIC_KEY = process.env.SERVICE_JWT_PUBLIC_KEY || null; // PEM
const SERVICE_JWKS_URL = process.env.SERVICE_JWKS_URL || null; // optional JWKS
const SERVICE_JWT_AUD = process.env.SERVICE_JWT_AUD || 'aican-bridge';
const SERVICE_JWT_ISS = process.env.SERVICE_JWT_ISS || null; // optional issuer
const SERVICE_JWT_ALLOWLIST = (process.env.SERVICE_JWT_ALLOWLIST || '')
  .split(',')
  .map(s => s.trim())
  .filter(Boolean);

if (!OWNER || !REPO || !GITHUB_APP_TOKEN) {
  console.error('Missing required env: GITHUB_REPOSITORY / (GITHUB_APP_TOKEN|GITHUB_TOKEN)');
  process.exit(1);
}

const octo = new Octokit({ auth: GITHUB_APP_TOKEN });
const args = process.argv.slice(2);
if (args.length === 0) {
  console.log('No inbox files supplied. Nothing to do.');
  process.exit(0);
}

const schema = JSON.parse(fs.readFileSync('schemas/directive.schema.json', 'utf-8'));
const ajv = new Ajv({ allErrors: true, strict: false });
const validate = ajv.compile(schema);

const policy = yaml.load(fs.readFileSync('config/bridge_policy.yml', 'utf-8'));
const allowPrefixes = policy.allow_prefixes || [];
const forbidPrefixes = policy.forbidden_prefixes || [];
const labels = policy.labels || [];
const baseBranch = policy.default_base_branch || 'main';

function canonical(obj) {
  return JSON.stringify(obj, Object.keys(obj).sort(), 0).replace(/\s+/g, '');
}

function verifyHmac(message) {
  const sig = message.signature;
  if (!sig || sig.alg !== 'HMAC-SHA256' || !sig.hmac_hex) return false;
  const clone = JSON.parse(JSON.stringify(message));
  delete clone.signature;
  const mac = crypto.createHmac('sha256', HMAC_SECRET).update(canonical(clone)).digest('hex');
  try {
    return crypto.timingSafeEqual(Buffer.from(sig.hmac_hex, 'hex'), Buffer.from(mac, 'hex'));
  } catch (e) {
    return false;
  }
}

async function verifyServiceJwt(authHeader) {
  // Expects Authorization: Bearer <jwt>
  if (!authHeader) return { ok: false };
  const parts = authHeader.split(' ');
  if (parts.length !== 2 || parts[0] !== 'Bearer') return { ok: false };
  const token = parts[1];

  try {
    let publicKey = SERVICE_JWT_PUBLIC_KEY;
    if (!publicKey) {
      console.warn('No SERVICE_JWT_PUBLIC_KEY configured; service JWT validation disabled');
      return { ok: false };
    }

    const opts = { algorithms: ['RS256'], audience: SERVICE_JWT_AUD };
    if (SERVICE_JWT_ISS) opts.issuer = SERVICE_JWT_ISS;

    const decoded = jwt.verify(token, publicKey, opts);

    const agentId = decoded.sub || decoded.client_id || decoded.iss || null;
    if (!agentId) return { ok: false };

    if (SERVICE_JWT_ALLOWLIST.length > 0 && !SERVICE_JWT_ALLOWLIST.includes(agentId)) {
      console.warn(`Service JWT subject ${agentId} not in allowlist`);
      return { ok: false };
    }

    return { ok: true, agentId, decoded };
  } catch (e) {
    console.warn('Service JWT verification failed:', e.message || e);
    return { ok: false };
  }
}

function pathAllowed(targetPath) {
  for (const bad of forbidPrefixes) if (targetPath.startsWith(bad)) return false;
  if (allowPrefixes.length === 0) return true; // allow all if not specified
  return allowPrefixes.some(p => targetPath.startsWith(p));
}

function b64(s) { return Buffer.from(s, 'utf-8').toString('base64'); }

async function getRefSha(ref) {
  const { data } = await octo.git.getRef({ owner: OWNER, repo: REPO, ref: `heads/${ref}` });
  return data.object.sha;
}

async function ensureBranch(fromRef, newRef) {
  let sha = await getRefSha(fromRef);
  try {
    await octo.git.createRef({ owner: OWNER, repo: REPO, ref: `refs/heads/${newRef}`, sha });
    return newRef;
  } catch (e) {
    if (e.status === 422) { // already exists, append suffix
      const suffixed = `${newRef}-${Date.now()}`;
      await octo.git.createRef({ owner: OWNER, repo: REPO, ref: `refs/heads/${suffixed}`, sha });
      return suffixed;
    }
    throw e;
  }
}

async function putFile(branch, filePath, content, message) {
  await octo.repos.createOrUpdateFileContents({
    owner: OWNER, repo: REPO, path: filePath, branch,
    message, content: b64(content)
  });
}

async function openPr(branch, title, body) {
  const { data: pr } = await octo.pulls.create({ owner: OWNER, repo: REPO, head: branch, base: baseBranch, title, body });
  if (labels.length) {
    await octo.issues.addLabels({ owner: OWNER, repo: REPO, issue_number: pr.number, labels });
  }
  return pr.number;
}

async function processInboxFile(inboxPath) {
  console.log(`Processing inbox file: ${inboxPath}`);
  const raw = fs.readFileSync(inboxPath, 'utf-8');
  let msg;
  try { msg = JSON.parse(raw); } catch (e) { console.error('Invalid JSON:', e.message); process.exitCode = 1; return; }

  // Extract Authorization header if present in envelope (optional) or from environment (for Action-run simulated headers)
  // For GitHub Actions we may pass AGENT_AUTH_HEADER as env for testing a service JWT flow.
  const agentAuthHeader = process.env.AGENT_AUTH_HEADER || '';

  // Validate schema
  if (!validate(msg)) { console.error('Schema validation failed:', validate.errors); process.exitCode = 1; return; }

  // First: allow if the message is from a trusted service JWT
  let trusted = false;
  let agentIdentity = null;
  if (agentAuthHeader) {
    const v = await verifyServiceJwt(agentAuthHeader);
    if (v.ok) { trusted = true; agentIdentity = v.agentId; }
  }

  // Second: if not trusted by JWT, fall back to HMAC signature verification
  if (!trusted) {
    if (!HMAC_SECRET) { console.error('No HMAC secret configured; rejecting unsigned message'); process.exitCode = 1; return; }
    if (!verifyHmac(msg)) { console.error('HMAC verification failed'); process.exitCode = 1; return; }
    // Optionally check signature.signed_at freshness here
    trusted = true;
  }

  if (!trusted) { console.error('Message not authenticated'); process.exitCode = 1; return; }

  const targetPath = msg.target_path;
  if (!pathAllowed(targetPath)) { console.error(`Policy violation: target_path ${targetPath} not allowed`); process.exitCode = 1; return; }

  // Prepare branch and commits
  const cid = msg.correlation_id.replace(/[^a-zA-Z0-9._-]/g, '-');
  const branch = await ensureBranch(baseBranch, `bridge/${cid}`);

  // Materialize directive body as files
  let files = msg.body.files || [];
  if (!files.length) {
    files = [{ path: targetPath, encoding: 'utf-8', content: JSON.stringify(msg, null, 2) }];
  }

  for (const f of files) {
    const content = f.encoding === 'base64' ? Buffer.from(f.content, 'base64').toString('utf-8') : f.content;
    await putFile(branch, f.path, content, `bridge: commit from ${msg.from} ${cid}`);
  }

  const title = `SOPv17: ${msg.type} — ${cid}`;
  const body = `Automated directive from **${msg.from}** (SOP ${msg.sop}).\n\n**Summary:**\n${msg.body.summary}\n\nTarget: \`${targetPath}\``;
  const prNumber = await openPr(branch, title, body);
  console.log(`Opened PR #${prNumber} for ${cid}`);
}

(async function main() {
  for (const inboxPath of args) {
    try { await processInboxFile(inboxPath); } catch (e) { console.error('Error processing', inboxPath, e); }
  }
})();
