// Verify HMAC + Schema + Policy, then act as GitHub App to open PRs.
import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import Ajv from 'ajv';
import yaml from 'js-yaml';
import { Octokit } from '@octokit/rest';

const GH_REPOSITORY = process.env.GITHUB_REPOSITORY || '';
const [OWNER, REPO] = GH_REPOSITORY.split('/');
const HMAC_SECRET = process.env.BRIDGE_HMAC_SECRET;
const GITHUB_APP_TOKEN = process.env.GITHUB_APP_TOKEN || process.env.GITHUB_TOKEN;

if (!OWNER || !REPO || !HMAC_SECRET || !GITHUB_APP_TOKEN) {
  console.error('Missing required env: GITHUB_REPOSITORY / BRIDGE_HMAC_SECRET / (GITHUB_APP_TOKEN|GITHUB_TOKEN)');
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
  return crypto.timingSafeEqual(Buffer.from(sig.hmac_hex, 'hex'), Buffer.from(mac, 'hex'));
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

for (const inboxPath of args) {
  console.log(`Processing inbox file: ${inboxPath}`);
  const raw = fs.readFileSync(inboxPath, 'utf-8');
  let msg;
  try {
    msg = JSON.parse(raw);
  } catch (e) {
    console.error('Invalid JSON:', e.message);
    process.exitCode = 1; continue;
  }

  if (!validate(msg)) {
    console.error('Schema validation failed:', validate.errors);
    process.exitCode = 1; continue;
  }

  if (!verifyHmac(msg)) {
    console.error('HMAC verification failed');
    process.exitCode = 1; continue;
  }

  const targetPath = msg.target_path;
  if (!pathAllowed(targetPath)) {
    console.error(`Policy violation: target_path ${targetPath} not allowed`);
    process.exitCode = 1; continue;
  }

  // Prepare branch and commits
  const cid = msg.correlation_id.replace(/[^a-zA-Z0-9._-]/g, '-');
  const branch = await ensureBranch(baseBranch, `bridge/${cid}`);

  // Materialize directive body as files
  let files = msg.body.files || [];
  if (!files.length) {
    // default: write the directive envelope itself for auditability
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

