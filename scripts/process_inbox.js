#!/usr/bin/env node
/**
 * Dual-Auth Inbox Processor
 * 
 * Processes directives from either:
 * 1. JWT RS256 lane (server-side agents with allowlist)
 * 2. HMAC SHA256 lane (browser/sandbox agents)
 * 
 * Creates PRs via repository_dispatch based on authenticated directives.
 * 
 * Correlation: zero-relay-comms-20251026
 * SOP: v14.0
 */

const crypto = require('crypto');
const fs = require('fs');
const jwt = require('jsonwebtoken');

// Configuration from environment
const SERVICE_JWT_PUBLIC_KEY = process.env.SERVICE_JWT_PUBLIC_KEY || '';
const AGENT_ALLOWLIST = process.env.AGENT_ALLOWLIST || 'CG,GG,CC,CD';
const BRIDGE_HMAC_SECRET = process.env.BRIDGE_HMAC_SECRET || '';
const GITHUB_TOKEN = process.env.GITHUB_TOKEN || '';
const GITHUB_REPOSITORY = process.env.GITHUB_REPOSITORY || '';
const TEST_MODE = process.env.TEST_MODE === 'true';

const ALLOWED_WRITE_PREFIX = 'DevAge/coordination/';
const FORBIDDEN_PATHS = ['.github/', 'workflows/', 'secrets/', 'scripts/'];

// Parse directive payload
let directive;
try {
  directive = JSON.parse(process.env.DIRECTIVE_PAYLOAD || '{}');
} catch (e) {
  console.error('Failed to parse DIRECTIVE_PAYLOAD:', e.message);
  process.exit(1);
}

/**
 * Verify JWT RS256 signature for server-side agents
 */
function verifyJWT(token) {
  if (!SERVICE_JWT_PUBLIC_KEY) {
    console.log('JWT verification disabled: SERVICE_JWT_PUBLIC_KEY not set');
    return null;
  }

  try {
    // Decode public key (could be base64 or PEM)
    let publicKey = SERVICE_JWT_PUBLIC_KEY;
    if (!publicKey.includes('BEGIN PUBLIC KEY')) {
      publicKey = Buffer.from(publicKey, 'base64').toString('utf8');
    }

    const decoded = jwt.verify(token, publicKey, {
      algorithms: ['RS256'],
      issuer: 'aican-orchestrator',
    });

    // Check if agent is allowlisted
    const allowlist = AGENT_ALLOWLIST.split(',').map(a => a.trim());
    if (!allowlist.includes(decoded.agent_id)) {
      console.error(`Agent ${decoded.agent_id} not in allowlist: ${allowlist.join(', ')}`);
      return null;
    }

    return decoded;
  } catch (e) {
    console.error('JWT verification failed:', e.message);
    return null;
  }
}

/**
 * Verify HMAC SHA256 signature for browser agents
 */
function verifyHMAC(payload, signature) {
  if (!BRIDGE_HMAC_SECRET) {
    console.log('HMAC verification disabled: BRIDGE_HMAC_SECRET not set');
    return false;
  }

  const expectedSignature = crypto
    .createHmac('sha256', BRIDGE_HMAC_SECRET)
    .update(JSON.stringify(payload))
    .digest('hex');

  return crypto.timingSafeEqual(
    Buffer.from(`sha256=${expectedSignature}`),
    Buffer.from(signature)
  );
}

/**
 * Validate file paths are within allowed boundaries
 */
function validatePaths(files) {
  for (const file of files) {
    const path = file.path || '';

    // Must start with allowed prefix
    if (!path.startsWith(ALLOWED_WRITE_PREFIX)) {
      return {
        valid: false,
        error: `Path '${path}' not in allowed prefix '${ALLOWED_WRITE_PREFIX}'`
      };
    }

    // Must not contain forbidden paths
    for (const forbidden of FORBIDDEN_PATHS) {
      if (path.includes(forbidden)) {
        return {
          valid: false,
          error: `Path '${path}' contains forbidden directory '${forbidden}'`
        };
      }
    }
  }

  return { valid: true };
}

/**
 * Check AGENT_META for auto-merge gating
 */
function shouldAutoMerge(agentMeta) {
  if (!agentMeta) {
    return false;
  }

  // Require specific criteria for auto-merge
  const criteria = {
    svc_score: agentMeta.svc_score >= 0.95,  // Service quality ≥ 95%
    tests_passing: agentMeta.tests_passing === true,
    security_scan: agentMeta.security_scan === 'passed',
    governance_approved: agentMeta.governance_approved === true
  };

  const allMet = Object.values(criteria).every(v => v === true);
  
  console.log('Auto-merge criteria check:', JSON.stringify(criteria, null, 2));
  console.log('Auto-merge decision:', allMet ? 'ALLOWED' : 'DRY-RUN');

  // For now, keep in dry-run mode as per issue
  return false;
}

/**
 * Create branch and PR via GitHub API
 */
async function createPR(directive) {
  const { branch_name, files, pr_title, pr_body, base_branch = 'main', agent_meta } = directive;

  if (!GITHUB_TOKEN) {
    throw new Error('GITHUB_TOKEN not available');
  }

  const [owner, repo] = GITHUB_REPOSITORY.split('/');
  const headers = {
    'Authorization': `token ${GITHUB_TOKEN}`,
    'Accept': 'application/vnd.github.v3+json',
    'User-Agent': 'AiCan-Bridge-Processor'
  };

  // Get base branch SHA
  const baseRef = await fetch(
    `https://api.github.com/repos/${owner}/${repo}/git/refs/heads/${base_branch}`,
    { headers }
  );
  
  if (!baseRef.ok) {
    throw new Error(`Failed to get base branch: ${await baseRef.text()}`);
  }

  const baseSha = (await baseRef.json()).object.sha;

  // Create new branch
  const createBranch = await fetch(
    `https://api.github.com/repos/${owner}/${repo}/git/refs`,
    {
      method: 'POST',
      headers,
      body: JSON.stringify({
        ref: `refs/heads/${branch_name}`,
        sha: baseSha
      })
    }
  );

  if (!createBranch.ok) {
    const error = await createBranch.text();
    if (!error.includes('already exists')) {
      throw new Error(`Failed to create branch: ${error}`);
    }
  }

  // Create/update files
  for (const file of files) {
    const { path, content } = file;

    // Get current file SHA if exists
    let fileSha = null;
    try {
      const getFile = await fetch(
        `https://api.github.com/repos/${owner}/${repo}/contents/${path}?ref=${branch_name}`,
        { headers }
      );
      if (getFile.ok) {
        fileSha = (await getFile.json()).sha;
      }
    } catch (e) {
      // File doesn't exist, will create new
    }

    // Update or create file
    const contentBase64 = Buffer.from(content).toString('base64');
    const updateFile = await fetch(
      `https://api.github.com/repos/${owner}/${repo}/contents/${path}`,
      {
        method: 'PUT',
        headers,
        body: JSON.stringify({
          message: `Add/update ${path}`,
          content: contentBase64,
          branch: branch_name,
          ...(fileSha && { sha: fileSha })
        })
      }
    );

    if (!updateFile.ok) {
      throw new Error(`Failed to update file ${path}: ${await updateFile.text()}`);
    }
  }

  // Create pull request
  const createPull = await fetch(
    `https://api.github.com/repos/${owner}/${repo}/pulls`,
    {
      method: 'POST',
      headers,
      body: JSON.stringify({
        title: pr_title,
        body: pr_body + `\n\n---\n**Auto-merge:** ${shouldAutoMerge(agent_meta) ? 'Enabled' : 'Dry-run mode'}`,
        head: branch_name,
        base: base_branch
      })
    }
  );

  if (!createPull.ok) {
    const error = await createPull.text();
    // If PR already exists, that's ok
    if (!error.includes('already exists')) {
      throw new Error(`Failed to create PR: ${error}`);
    }
    return { pr_url: `https://github.com/${owner}/${repo}/pulls` };
  }

  const pr = await createPull.json();
  return { pr_url: pr.html_url, pr_number: pr.number };
}

/**
 * Main processing logic
 */
async function main() {
  console.log('Processing directive with dual-auth...');
  console.log('Test mode:', TEST_MODE);

  // Extract authentication
  const jwtToken = directive.jwt_token;
  const hmacSignature = directive.hmac_signature;
  const action = directive.action || directive.directive?.action;

  // Authenticate via JWT (server-side agents) or HMAC (browser agents)
  let authenticated = false;
  let authMethod = 'none';

  if (jwtToken) {
    const decoded = verifyJWT(jwtToken);
    if (decoded) {
      authenticated = true;
      authMethod = 'jwt';
      console.log(`Authenticated via JWT: agent=${decoded.agent_id}`);
    }
  }

  if (!authenticated && hmacSignature) {
    const verified = verifyHMAC(directive, hmacSignature);
    if (verified) {
      authenticated = true;
      authMethod = 'hmac';
      console.log('Authenticated via HMAC');
    }
  }

  if (!authenticated) {
    console.error('Authentication failed: no valid JWT or HMAC signature');
    process.exit(1);
  }

  // Validate action
  const actualDirective = directive.directive || directive;
  if (actualDirective.action !== 'create_pr') {
    console.error(`Unsupported action: ${actualDirective.action}`);
    process.exit(1);
  }

  // Validate file paths
  const files = actualDirective.files || [];
  const pathValidation = validatePaths(files);
  if (!pathValidation.valid) {
    console.error('Path validation failed:', pathValidation.error);
    process.exit(1);
  }

  if (TEST_MODE) {
    console.log('TEST MODE: Would create PR with:', JSON.stringify(actualDirective, null, 2));
    console.log('Auth method:', authMethod);
    return;
  }

  // Create PR
  try {
    const result = await createPR(actualDirective);
    console.log('PR created successfully:', result.pr_url);
    
    // Write audit log
    const audit = {
      timestamp: new Date().toISOString(),
      auth_method: authMethod,
      action: actualDirective.action,
      pr_url: result.pr_url,
      correlation_id: directive.correlation_id,
      nonce: directive.nonce
    };
    
    console.log('Audit:', JSON.stringify(audit, null, 2));
  } catch (e) {
    console.error('Failed to create PR:', e.message);
    process.exit(1);
  }
}

main().catch(e => {
  console.error('Fatal error:', e);
  process.exit(1);
});
