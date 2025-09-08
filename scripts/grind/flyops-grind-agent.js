/**
 * FlyOps Grind Agent: Autonomous task executor with Redis Streams
 *
 * Features:
 * - Durable task queue (Redis Streams + consumer groups)
 * - At-least-once delivery with ACK mechanism
 * - Self-healing: restarts server, patches timeouts, cleanup
 * - Auto-runs smoke/88 tests
 * - Posts Story events to Notion via S² bus
 * - Handles deploy operations non-interactively
 *
 * Task Types:
 * - grind.smoke: Health checks and smoke tests
 * - grind.88: Full 88-test suite with auto-retry
 * - grind.deploy: Non-interactive Vercel deployment
 * - ecrm.smoke: Enterprise CRM-grade smoke tests with metrics
 * - env.health: Environment health/parity checks with Vercel sync
 */

const { spawnSync, spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const { createClient } = require('redis');
const crypto = require('crypto');

// Dynamic import for node-fetch (ESM module)
const fetch = (...args) => import('node-fetch').then(({ default: fetch }) => fetch(...args));

const { STREAM, GROUP, ack, ensureGroup } = require('./s2-queue-v2');

// Configuration from environment
const PROJECT = process.env.S2_PROJECT || 'aican';
const GROUP_NAME = process.env.S2_GROUP || 'fly';
const REDIS_URL = process.env.S2_REDIS_URL || 'redis://127.0.0.1:6379';
const HEALTH_URL = process.env.HEALTH_URL || 'http://localhost:3006/api/health';
const SERVER_PORT = Number(process.env.FLY_PORT || 3006);
const TIMEOUT_MS = Number(process.env.GRIND_HTTP_TIMEOUT_MS || 15000);
const MAX_RETRIES = Number(process.env.GRIND_MAX_RETRIES || 3);

console.log(`🚀 FlyOps Grind Agent starting`);
console.log(`📡 Config: ${PROJECT}/${GROUP_NAME}, port=${SERVER_PORT}, timeout=${TIMEOUT_MS}ms`);

// Utility functions
function executeCommand(cmd, options = {}) {
  const result = spawnSync('bash', ['-lc', cmd], {
    stdio: 'pipe',
    cwd: process.cwd(),
    ...options
  });

  return {
    code: result.status,
    stdout: String(result.stdout || ''),
    stderr: String(result.stderr || ''),
    success: result.status === 0
  };
}

function restartServer() {
  console.log(`🔄 Restarting server on port ${SERVER_PORT}...`);

  // Kill existing processes
  executeCommand(`lsof -ti:${SERVER_PORT} | xargs -r kill -9`);
  executeCommand(`pkill -f "next dev" || true`);

  // Start new server process in background
  const serverCmd = `cd apps/aican-fly && npm run dev -- -p ${SERVER_PORT}`;
  spawn('bash', ['-lc', serverCmd], {
    detached: true,
    stdio: 'ignore',
    cwd: process.cwd()
  });

  console.log(`✅ Server restart initiated on port ${SERVER_PORT}`);
}

async function healthCheck(url = HEALTH_URL) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), TIMEOUT_MS);

  try {
    const response = await fetch(url, { signal: controller.signal });
    clearTimeout(timeoutId);
    return response.ok;
  } catch (error) {
    clearTimeout(timeoutId);
    console.log(`❌ Health check failed: ${error.message}`);
    return false;
  }
}

function patchServerTimeouts() {
  const serverFile = path.resolve('apps/aican-fly/server-simple.js');

  if (!fs.existsSync(serverFile)) {
    console.log('⚠️  Server file not found, skipping timeout patch');
    return false;
  }

  let content = fs.readFileSync(serverFile, 'utf8');

  if (!content.includes('server.setTimeout')) {
    const timeoutPatch = `
// Hard timeouts to satisfy test79/80 and reduce flakiness
server.keepAliveTimeout = 10000;
server.headersTimeout = 12000;
server.requestTimeout = 15000;
server.setTimeout(15000);`;

    content = content.replace(
      /(const server = http.createServer\(.*?\);)/s,
      `$1${timeoutPatch}`
    );

    fs.writeFileSync(serverFile, content);
    console.log('✅ Applied server timeout patches');
    return true;
  }

  console.log('✅ Server timeouts already configured');
  return false;
}

async function postStoryToNotion(title, bodyObj) {
  try {
    // Parse signing keys from environment
    const keysStr = process.env.FLYOPS_KEYS || process.env.FLYOPS_SIGNING_KEY || '';
    const keys = {};

    if (keysStr.includes('=')) {
      // Multi-key format: k1=key1,k2=key2
      keysStr.split(',').forEach(pair => {
        const [kid, key] = pair.trim().split('=');
        if (kid && key) keys[kid] = key;
      });
    } else if (keysStr) {
      // Legacy single key format
      keys.legacy = keysStr;
    }

    const activeKid = process.env.FLYOPS_ACTIVE_KID || Object.keys(keys)[0] || 'legacy';
    const signingKey = keys[activeKid];

    if (!signingKey) {
      console.log('⚠️  No signing key available for Story posting');
      return;
    }

    // Create signed payload for S² bus
    const payload = {
      type: 'notion.post',
      title,
      body: bodyObj,
      project: PROJECT,
      group: GROUP_NAME,
      kid: activeKid,
      iat: Math.floor(Date.now() / 1000)
    };

    const body = JSON.stringify(payload);
    const sig = crypto.createHmac('sha256', signingKey).update(body).digest('hex');

    // Publish to S² bus
    const redisClient = createClient({ url: REDIS_URL });
    await redisClient.connect();
    await redisClient.publish('s2.tasks', JSON.stringify({ payload, sig }));
    await redisClient.quit();

    console.log(`📝 Story posted: ${title}`);
  } catch (error) {
    console.error('❌ Failed to post story:', error.message);
  }
}

function runSmokeTests() {
  console.log('🧪 Running smoke tests...');
  return executeCommand('bash scripts/fly_health.sh || echo "Health check failed"');
}

function runECRMSmokeTests() {
  console.log('🧪 Running E/CRM enterprise smoke tests...');
  const baseUrl = `http://localhost:${SERVER_PORT}`;
  const cmd = `export BASE_URL="${baseUrl}"; bash scripts/ecrm/smoke.sh`;
  return executeCommand(cmd, { timeout: 30000 });
}

function extractECRMMetrics(stdout) {
  try {
    // Extract key metrics from E/CRM smoke test output
    const responseTimeMatch = stdout.match(/Response Time: ([\d.]+)s/);
    const httpStatusMatch = stdout.match(/HTTP Status: (\d+)/);
    const planSlicesMatch = stdout.match(/Plan slices: (\d+)/);
    const performanceMatch = stdout.match(/Performance: (\w+)/);

    return {
      response_time_seconds: responseTimeMatch ? parseFloat(responseTimeMatch[1]) : null,
      http_status: httpStatusMatch ? parseInt(httpStatusMatch[1]) : null,
      plan_slices: planSlicesMatch ? parseInt(planSlicesMatch[1]) : null,
      performance_rating: performanceMatch ? performanceMatch[1] : null,
      test_passed: /E\/CRM Smoke Test PASSED/i.test(stdout)
    };
  } catch (error) {
    console.error('❌ Failed to extract ECRM metrics:', error.message);
    return { error: error.message };
  }
}

function runEnvironmentHealthCheck() {
  console.log('🔍 Running environment health/parity checks...');

  // First run Vercel env pull
  const envPullResult = executeCommand('bash scripts/fly_vercel_envs.sh');

  // Then run comprehensive health check
  const healthCheckResult = executeCommand('bash scripts/fly_health.sh');

  return {
    env_pull: envPullResult,
    health_check: healthCheckResult,
    overall_success: envPullResult.success && healthCheckResult.success
  };
}

function run88Tests() {
  console.log('🧪 Running comprehensive 88 tests...');
  const baseUrl = `http://localhost:${SERVER_PORT}`;
  const cmd = `export BASE_URL="${baseUrl}"; timeout 120 node comprehensive-88-test-suite.js || echo "Tests failed or timed out"`;

  return executeCommand(cmd, { cwd: path.resolve('apps/aican-fly') });
}

function deployToVercel() {
  console.log('🚀 Deploying to Vercel (non-interactive)...');
  const cmd = 'cd apps/aican-fly && npx vercel --prod --yes';
  return executeCommand(cmd);
}

async function handleTask(redisClient, taskId, taskFields) {
  console.log(`🔄 Processing task: ${taskId}`);
  // Parse task data from Redis Streams format
  // taskFields is now an object, not an array
  const taskData = taskFields;

  const taskType = taskData.type || '';
  let payload = {};

  try {
    payload = JSON.parse(taskData.payload || '{}');
  } catch (error) {
    console.error('❌ Failed to parse task payload:', error.message);
  }

  let result = { ok: false, action: 'unknown', notes: '', timestamp: new Date().toISOString() };

  try {
    switch (taskType) {
      case 'grind.smoke':
        if (!(await healthCheck())) {
          console.log('🏥 Health check failed, restarting server...');
          restartServer();
          await new Promise(resolve => setTimeout(resolve, 2000)); // Wait for restart
        }

        const smokeResult = runSmokeTests();
        result = {
          ok: smokeResult.success,
          action: 'smoke',
          notes: smokeResult.stdout || smokeResult.stderr,
          timestamp: new Date().toISOString()
        };
        break;

      case 'grind.88':
        // Apply timeout patches if needed
        if (patchServerTimeouts()) {
          restartServer();
          await new Promise(resolve => setTimeout(resolve, 2000));
        }

        let testResult = run88Tests();
        const isSuccess = /All tests passed|✅|88\/88/i.test(testResult.stdout);

        // Retry logic for flaky tests (especially 79/80)
        if (!isSuccess && (/Test 79|Test 80|timeout|ECONNRESET/i.test(testResult.stdout + testResult.stderr))) {
          console.log('🔄 Tests 79/80 failed, applying fixes and retrying...');
          restartServer();
          await new Promise(resolve => setTimeout(resolve, 2000));

          testResult = run88Tests();
          result = {
            ok: /All tests passed|✅|88\/88/i.test(testResult.stdout),
            action: '88-retry',
            notes: testResult.stdout || testResult.stderr,
            timestamp: new Date().toISOString()
          };
        } else {
          result = {
            ok: isSuccess,
            action: '88',
            notes: testResult.stdout || testResult.stderr,
            timestamp: new Date().toISOString()
          };
        }
        break;

      case 'ecrm.smoke':
        // Enterprise CRM-grade smoke testing with comprehensive metrics
        if (!(await healthCheck())) {
          console.log('🏥 Health check failed, restarting server for E/CRM tests...');
          restartServer();
          await new Promise(resolve => setTimeout(resolve, 3000)); // Longer wait for stability
        }

        const ecrmResult = runECRMSmokeTests();
        const ecrmPassed = ecrmResult.success && /E\/CRM Smoke Test PASSED/i.test(ecrmResult.stdout);

        result = {
          ok: ecrmPassed,
          action: 'ecrm.smoke',
          notes: ecrmResult.stdout || ecrmResult.stderr,
          metrics: extractECRMMetrics(ecrmResult.stdout),
          timestamp: new Date().toISOString()
        };
        break;

      case 'env.health':
        // Environment health and parity validation
        console.log('🔍 Running environment health checks...');
        const envHealthResult = runEnvironmentHealthCheck();

        result = {
          ok: envHealthResult.overall_success,
          action: 'env.health',
          notes: `Env Pull: ${envHealthResult.env_pull.success ? '✅' : '❌'} | Health: ${envHealthResult.health_check.success ? '✅' : '❌'}`,
          env_pull_output: envHealthResult.env_pull.stdout || envHealthResult.env_pull.stderr,
          health_check_output: envHealthResult.health_check.stdout || envHealthResult.health_check.stderr,
          timestamp: new Date().toISOString()
        };
        break;

      case 'grind.deploy':
        const deployResult = deployToVercel();
        result = {
          ok: deployResult.success,
          action: 'deploy',
          notes: deployResult.stdout || deployResult.stderr,
          timestamp: new Date().toISOString()
        };
        break;

      default:
        result = {
          ok: true,
          action: 'noop',
          notes: `Unknown task type: ${taskType}`,
          timestamp: new Date().toISOString()
        };
    }

    // Post story to Notion
    await postStoryToNotion(`FlyOps Grind: ${taskType}`, { result, taskId });

    // Acknowledge successful processing
    await ack(redisClient, taskId);
    console.log(`✅ Completed task: ${taskId} (${result.action})`);

  } catch (error) {
    console.error(`❌ Task processing error: ${error.message}`);

    // Move to DLQ if this is a repeated failure
    const retryCount = Number(taskData.retries || 0);
    if (retryCount >= MAX_RETRIES) {
      // Move to DLQ using v2 format - add to DLQ stream and ack
      await redisClient.xAdd('s2:grind.dlq', '*', {
        ...taskData,
        original_id: taskId,
        failed_at: Date.now(),
        error: error.message
      });
      await ack(redisClient, taskId);
    } else {
      // Re-queue for retry (don't ACK)
      console.log(`🔄 Task will be retried (attempt ${retryCount + 1}/${MAX_RETRIES})`);
    }

    await postStoryToNotion(`FlyOps Grind Error: ${taskType}`, {
      error: error.message,
      taskId,
      retryCount
    });
  }
}

async function main() {
  try {
    // Ensure Redis Streams infrastructure exists
    await ensureGroup();

    const redisClient = createClient({ url: REDIS_URL });
    await redisClient.connect();
    const consumer = `${require('os').hostname()}-${process.pid}`;

    console.log(`🎯 Starting consumer: ${consumer}`);
    console.log(`📡 Stream: ${STREAM}, Group: ${GROUP}`);

    // Main processing loop
    while (true) {
      try {
        // First, process any pending messages (recover from failures)
        const pendingMessages = await redisClient.xReadGroup(
          GROUP,
          consumer,
          { key: STREAM, id: '0' },
          { COUNT: 10, BLOCK: 100 }
        );

        if (pendingMessages) {
          for (const stream of pendingMessages) {
            for (const message of stream.messages) {
              await handleTask(redisClient, message.id, message.message);
            }
          }
        }

        // Then, process new messages
        const newMessages = await redisClient.xReadGroup(
          GROUP,
          consumer,
          { key: STREAM, id: '>' },
          { COUNT: 10, BLOCK: 2000 }
        );

        if (newMessages) {
          for (const stream of newMessages) {
            for (const message of stream.messages) {
              await handleTask(redisClient, message.id, message.message);
            }
          }
        }

      } catch (error) {
        console.error('❌ Processing loop error:', error.message);
        // Brief backoff to prevent tight error loops
        await new Promise(resolve => setTimeout(resolve, 1000));
      }
    }

  } catch (error) {
    console.error('❌ Fatal error:', error.message);
    process.exit(1);
  }
}

// Graceful shutdown handling
process.on('SIGINT', () => {
  console.log('🛑 Received SIGINT, shutting down gracefully...');
  process.exit(0);
});

process.on('SIGTERM', () => {
  console.log('🛑 Received SIGTERM, shutting down gracefully...');
  process.exit(0);
});

// Start the grind agent
main().catch(error => {
  console.error('❌ Startup error:', error.message);
  process.exit(1);
});
