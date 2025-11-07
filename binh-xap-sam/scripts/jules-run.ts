#!/usr/bin/env ts-node
import fs from 'fs';
import path from 'path';
import os from 'os';
import { fileURLToPath } from 'url';
import { dirname } from 'path';
import { spawn, execSync } from 'child_process';
import type { SpawnOptions } from 'child_process';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Define the sandbox image globally
const SANDBOX_IMAGE = 'node:20-slim'; 

type Task = { id: string; title: string; repo: string; model_tier?: string; kind: string; spec: string; };
const backlogFile = process.argv[2];

// Setup Report Path
const reportDir = path.resolve(__dirname, '../automation/jules/reports');
if (!fs.existsSync(reportDir)) fs.mkdirSync(reportDir, { recursive: true });
const reportPath = path.join(reportDir, 'last-run.json');

// Load tasks
const tasks: Task[] = [];
if (backlogFile && fs.existsSync(backlogFile)) {
    try {
        const raw = fs.readFileSync(backlogFile, 'utf8').trim().split('\n');
        tasks.push(...raw.filter(l => l.trim()).map(line => JSON.parse(line)));
    } catch (e) {
        console.error(`[Jules Runner] Error parsing backlog file: ${e}`);
        process.exit(1);
    }
} 

if (tasks.length === 0) {
    console.log(`[Jules Runner] Backlog empty or not found. Skipping.`);
    fs.writeFileSync(reportPath, JSON.stringify({ tasks: [] }, null, 2));
    process.exit(0);
}

const results: any[] = [];
const MAX_CONCURRENCY = Math.min(10, Math.max(1, os.cpus().length)); 
let running = 0;
let i = 0;

// --- Quota Check Helper (Integrates with QuotaManager) ---
const quotaScript = path.resolve(__dirname, '../aican/services/quota_manager.py');

function checkQuota(resourceType: string): boolean {
    if (!fs.existsSync(quotaScript)) {
        console.error(`[QuotaCheck] FATAL: QuotaManager script not found at ${quotaScript}. Failing open.`);
        return true;
    }

    try {
        const pythonExecutable = process.env.PYTHON_CMD || 'python3';
        execSync(`${pythonExecutable} ${quotaScript} ${resourceType}`, { stdio: 'ignore' });
        return true; // Exit 0 (PASS)
    } catch (error: any) {
        if (error.status === 1) {
            console.error(`[QuotaCheck] FAIL_QUOTA: Quota exceeded or Fail-Closed for ${resourceType}.`);
            return false; // Exit 1 (FAIL_QUOTA)
        }
        if (error.status === 2 || error.status === 3) {
            console.error(`[QuotaCheck] FATAL: Configuration or Dependency error in QuotaManager.`);
            // In CI, if quota fails closed due to config/dependency issues, we must stop the runner.
            if (process.env.QUOTA_FAIL_MODE === 'closed') {
                process.exit(1);
            }
            return false;
        }
        console.error(`[QuotaCheck] FATAL: QuotaManager error (Status: ${error?.status ?? 'unknown'}). Failing Closed.`);
        if (process.env.QUOTA_FAIL_MODE === 'closed') {
            process.exit(1);
        }
        return false;
    }
}
// ---------------------------------------------------------

function finalizeReport() {
    fs.writeFileSync(reportPath, JSON.stringify({ tasks: results }, null, 2));
    process.exit(0);
}

function runNext() {
  if (i >= tasks.length) {
    if (running === 0) finalizeReport();
    return;
  }
  if (running >= MAX_CONCURRENCY) return;

  const task = tasks[i++];

  // --- Quota Enforcement ---
  if (!checkQuota('jules_tasks')) {
    results.push({ id: task.id, title: task.title, status: 'SKIPPED_QUOTA' });
    runNext();
    return;
  }
  // -------------------------
  
  running++;
  console.log(`[Jules Runner] Starting task: ${task.id} (${task.title})`);

  // --- Sandboxed Execution (Google Jules Pattern) ---
  
  // 1. Define the internal command (Simulation)
  const internalCmd = `echo "Simulating Jules execution for CP task ${task.id} inside sandbox" && echo "Simulated DIFF content" > /output/result.diff`;

  // 2. Construct the Docker command (Air-gapped, Disposable)
  const outputDir = fs.mkdtempSync(path.join(os.tmpdir(), 'jules-output-'));
  const escapedInternalCmd = internalCmd.replace(/'/g, "'\\''");
  
  const cmd = `docker run --rm --network=none -v ${process.cwd()}:/app:ro -v ${outputDir}:/output -w /app ${SANDBOX_IMAGE} sh -c '${escapedInternalCmd}'`;

  // --------------------------------------------------

  const spawnOptions: SpawnOptions = { shell: true, stdio: 'inherit' };
  const proc = spawn(cmd, spawnOptions);
  
  proc.on('exit', (code) => {
    // Cleanup
    try {
        fs.rmSync(outputDir, { recursive: true, force: true });
    } catch (e) {
        console.error(`[Jules Runner] Failed to clean up directory ${outputDir}.`);
    }

    running--;
    const status = code === 0 ? 'PASS' : 'FAIL';
    results.push({ id: task.id, title: task.title, status, exit_code: code });
    console.log(`[Jules Runner] Finished task: ${task.id} (Status: ${status})`);
    runNext();
  });

  runNext();
}

console.log(`[Jules Runner] Starting ${tasks.length} tasks (Sandboxed & Quota-Aware) with concurrency ${MAX_CONCURRENCY}.`);

// Ensure Docker is running and the sandbox image is available
try {
    console.log(`[Jules Runner] Ensuring sandbox image ${SANDBOX_IMAGE} is available...`);
    execSync(`docker inspect ${SANDBOX_IMAGE} > /dev/null 2>&1 || docker pull ${SANDBOX_IMAGE}`, {stdio: 'ignore'});
} catch (e) {
    console.error("[ERROR] Docker not running or image handling failed. Cannot run sandboxed tasks.");
    process.exit(1); 
}

// Start the task execution loop
for (let k = 0; k < MAX_CONCURRENCY; k++) runNext();
