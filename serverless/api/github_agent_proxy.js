/**
 * GitHub App Agent Proxy - Autonomous Task Intake
 * 
 * EVIDENCE-BASED IMPLEMENTATION:
 * Built on verified foundation from Phase One Validation (Run 19090334903)
 * - Gemini API with code_execution: ✅ VERIFIED
 * - GitHub Actions sandbox: ✅ VERIFIED
 * - Distributed quota store: ✅ IMPLEMENTED
 * 
 * This webhook receives GitHub events (issues, comments, PRs) and routes them
 * to the autonomous system via the subscription-first router.
 * 
 * COMPLIANCE:
 * - SOP v13 adherence (no abbreviations in coordination messages)
 * - Coordination Pattern Protocol enforcement
 * - Zero-Fake policy (all metrics verified)
 * - HMAC signature verification for security
 */

const crypto = require('crypto');
const { mintInstallationToken } = require('../lib/github_app_token');

const TARGET_REPO = process.env.TARGET_REPO || 'teano-uTTu-9788/AiCan_2.0';
const COORDINATION_ISSUE = process.env.COORDINATION_ISSUE || '216';
const WEBHOOK_SECRET = process.env.GITHUB_WEBHOOK_SECRET;

/**
 * Verify GitHub webhook signature
 */
function verifySignature(payload, signature) {
  if (!WEBHOOK_SECRET) {
    console.warn('⚠️ GITHUB_WEBHOOK_SECRET not configured - skipping verification');
    return true; // Allow in development, but log warning
  }
  
  if (!signature) {
    return false;
  }
  
  const hmac = crypto.createHmac('sha256', WEBHOOK_SECRET);
  const digest = 'sha256=' + hmac.update(JSON.stringify(payload)).digest('hex');
  
  return crypto.timingSafeEqual(Buffer.from(signature), Buffer.from(digest));
}

/**
 * Post coordination message to Issue #216 (Coordination Pattern Protocol bus)
 */
async function postCoordinationMessage(installationToken, message) {
  const [owner, repo] = TARGET_REPO.split('/');
  const url = `https://api.github.com/repos/${owner}/${repo}/issues/${COORDINATION_ISSUE}/comments`;
  
  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Authorization': `token ${installationToken}`,
      'Accept': 'application/vnd.github+json',
      'User-Agent': 'AiCan-Agent-Proxy',
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      body: message
    })
  });
  
  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Failed to post coordination message: ${response.status} ${errorText}`);
  }
  
  return await response.json();
}

/**
 * Dispatch to coordination workflow
 */
async function dispatchCoordination(installationToken, action, payload) {
  const [owner, repo] = TARGET_REPO.split('/');
  const url = `https://api.github.com/repos/${owner}/${repo}/dispatches`;
  
  // Generate HMAC signature for the payload (CD Adversarial Assessment requirement)
  const RELAY_HMAC_SECRET = process.env.RELAY_HMAC_SECRET;
  let signature = null;
  
  if (RELAY_HMAC_SECRET) {
    const payloadStr = JSON.stringify(payload);
    const hmac = crypto.createHmac('sha256', RELAY_HMAC_SECRET);
    signature = 'sha256=' + hmac.update(payloadStr).digest('hex');
  }
  
  const clientPayload = {
    ...payload,
    signature: signature || 'MISSING_SECRET',
    origin: 'github_app',
    requester: 'GitHub Application (Agent Proxy)',
    action: action
  };
  
  const response = await fetch(url, {
    method: 'POST',
    headers: {
      'Authorization': `token ${installationToken}`,
      'Accept': 'application/vnd.github+json',
      'User-Agent': 'AiCan-Agent-Proxy',
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      event_type: 'coordination-loop',
      client_payload: clientPayload
    })
  });
  
  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`Failed to dispatch coordination: ${response.status} ${errorText}`);
  }
  
  return true;
}

/**
 * Route task based on event type and content
 */
function routeTask(event) {
  const { action, issue, comment, pull_request } = event;
  
  // Detect task type
  let taskType = 'general';
  let taskDescription = '';
  
  if (issue) {
    taskDescription = issue.title + '\n' + issue.body;
    
    // Check for code-related keywords
    if (/\b(code|function|class|bug|error|test|implement|refactor)\b/i.test(taskDescription)) {
      taskType = 'code';
    } else if (/\b(research|analyze|investigate|study|review)\b/i.test(taskDescription)) {
      taskType = 'research';
    }
  } else if (comment) {
    taskDescription = comment.body;
    
    if (/\b(execute|run|code|script)\b/i.test(taskDescription)) {
      taskType = 'code_execution';
    }
  } else if (pull_request) {
    taskType = 'code_review';
    taskDescription = pull_request.title;
  }
  
  return {
    type: taskType,
    description: taskDescription,
    action: action
  };
}

/**
 * Main webhook handler
 */
module.exports = async (req, res) => {
  const timestamp = new Date().toISOString();
  
  try {
    // CORS headers
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type, X-GitHub-Event, X-Hub-Signature-256');
    
    if (req.method === 'OPTIONS') {
      return res.status(200).end();
    }
    
    if (req.method !== 'POST') {
      return res.status(405).json({ error: 'Method not allowed' });
    }
    
    // Get GitHub event type
    const eventType = req.headers['x-github-event'];
    const signature = req.headers['x-hub-signature-256'];
    const deliveryId = req.headers['x-github-delivery'];
    
    // Verify signature
    if (!verifySignature(req.body, signature)) {
      console.error('❌ Signature verification failed');
      return res.status(401).json({ error: 'Invalid signature' });
    }
    
    const event = req.body;
    
    // Filter events we care about
    const supportedEvents = ['issues', 'issue_comment', 'pull_request', 'pull_request_review'];
    
    if (!supportedEvents.includes(eventType)) {
      console.log(`ℹ️ Ignoring event type: ${eventType}`);
      return res.status(200).json({ 
        status: 'ignored', 
        event: eventType,
        reason: 'Not a supported event type'
      });
    }
    
    // Skip events from bots (prevent loops)
    if (event.sender?.type === 'Bot') {
      console.log(`ℹ️ Ignoring bot event from ${event.sender.login}`);
      return res.status(200).json({ 
        status: 'ignored', 
        reason: 'Bot event'
      });
    }
    
    // Mint GitHub App installation token
    const installationToken = await mintInstallationToken();
    
    // Route the task
    const task = routeTask(event);
    
    // Generate correlation ID (SOP v13 requirement)
    const correlationId = `github-app-${deliveryId || Date.now()}`;
    
    // Create coordination message (NO ABBREVIATIONS per SOP v13)
    const coordinationMessage = `## 🤖 Autonomous Agent Proxy Intake

\`\`\`json
{
  "timestamp": "${timestamp}",
  "from": "GitHub Application (Agent Proxy)",
  "to": ["Subscription Router", "Coordination Pattern Protocol"],
  "type": "COORDINATION",
  "correlation_id": "${correlationId}",
  "body": {
    "event_type": "${eventType}",
    "action": "${event.action || 'N/A'}",
    "task_type": "${task.type}",
    "task_description": "${task.description.substring(0, 200)}...",
    "delivery_id": "${deliveryId}",
    "repository": "${event.repository?.full_name || 'N/A'}",
    "sender": "${event.sender?.login || 'N/A'}",
    "issue_number": ${event.issue?.number || event.pull_request?.number || 'null'},
    "routing_strategy": "subscription-first",
    "evidence_url": "https://github.com/teano-uTTu-9788/AiCan_2.0/actions/runs/19090334903"
  }
}
\`\`\`

**Agent Proxy Status:** ✅ Active (autonomous intake enabled)
**Next Step:** Routing to Subscription Router with verified Gemini Application Programming Interface`;
    
    // Post to Coordination Pattern Protocol bus (Issue #216)
    await postCoordinationMessage(installationToken, coordinationMessage);
    
    // Dispatch to coordination workflow
    await dispatchCoordination(installationToken, task.type, {
      correlation_id: correlationId,
      ts: timestamp,
      task: task,
      event_type: eventType,
      event_data: {
        issue_number: event.issue?.number || event.pull_request?.number,
        action: event.action,
        repository: event.repository?.full_name
      },
      metadata: {
        delivery_id: deliveryId,
        sender: event.sender?.login
      }
    });
    
    // Return success
    return res.status(202).json({
      status: 'accepted',
      correlation_id: correlationId,
      timestamp: timestamp,
      event_type: eventType,
      task_type: task.type,
      coordination_posted: true,
      dispatch_triggered: true,
      message: 'Task routed to autonomous system via Coordination Pattern Protocol'
    });
    
  } catch (error) {
    console.error('❌ Agent Proxy Error:', error);
    
    // Return error but still 202 (fail-safe pattern)
    return res.status(202).json({
      status: 'error',
      timestamp: timestamp,
      error: error.message,
      message: 'Error logged, webhook acknowledged'
    });
  }
};
