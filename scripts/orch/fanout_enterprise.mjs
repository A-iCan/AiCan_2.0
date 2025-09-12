#!/usr/bin/env node
import fs from 'fs';
import { spawnSync, spawn } from 'child_process';

const prompt = process.argv.slice(2).join(' ').trim();
if (!prompt) {
  console.log('Usage: fanout_enterprise.mjs "<prompt>"');
  process.exit(1);
}

const trace = `ROUTE-${Date.now()}-${Math.random().toString(36).substring(2, 8)}`;
const now = new Date().toISOString();

console.log(`🎯 S² Enterprise Fan-out initiated (trace: ${trace})`);
console.log(`📡 Broadcasting to optimized provider set...`);

async function callProvider(name, command, timeout = 30000) {
  return new Promise((resolve) => {
    const startTime = Date.now();
    const proc = spawn('bash', ['-lc', command], {
      stdio: ['pipe', 'pipe', 'pipe'],
      timeout: timeout
    });
    
    let stdout = '';
    let stderr = '';
    
    proc.stdout.on('data', (data) => stdout += data);
    proc.stderr.on('data', (data) => stderr += data);
    
    const timer = setTimeout(() => {
      proc.kill('SIGTERM');
      resolve({
        model: name,
        status: 408,
        text: 'Request timeout',
        response_time_ms: Date.now() - startTime
      });
    }, timeout);
    
    proc.on('close', (code) => {
      clearTimeout(timer);
      const responseTime = Date.now() - startTime;
      
      resolve({
        model: name,
        status: code === 0 ? 200 : 500,
        text: stdout || stderr || `Process exited with code ${code}`,
        response_time_ms: responseTime
      });
    });
  });
}

// Execute optimized provider calls in parallel
const providers = [
  ['claude', `echo "${prompt}" | claude --no-stream --output-format json 2>/dev/null || echo '{"error":"claude_unavailable"}'`],
  ['gemini', `node scripts/orch/providers_optimized.mjs gemini "${prompt}" 2>/dev/null || echo '{"error":"gemini_unavailable"}'`],
  ['gpt', `node scripts/orch/providers_optimized.mjs gpt "${prompt}" 2>/dev/null || echo '{"error":"gpt_unavailable"}'`]
];

const results = await Promise.all(
  providers.map(([name, cmd]) => callProvider(name, cmd))
);

// Generate receipt with enterprise audit trail
const receipt = {
  ts: now,
  trace,
  kind: 'enterprise_fanout',
  lane: '1.Tu',
  inputs: { prompt },
  results: results,
  performance: {
    total_time_ms: Math.max(...results.map(r => r.response_time_ms)),
    success_rate: results.filter(r => r.status === 200).length / results.length,
    providers_attempted: results.length,
    providers_successful: results.filter(r => r.status === 200).length
  }
};

// Save to audit log (JSONL)
fs.appendFileSync('receipts/fanout.jsonl', JSON.stringify(receipt) + '\n');

// Generate markdown summary
const successCount = results.filter(r => r.status === 200).length;
console.log(`📊 Results: ${successCount}/${results.length} providers responded successfully`);
console.log(`📝 Receipt: receipts/fanout.jsonl`);
console.log(`🔍 Trace ID: ${trace}`);

// Output results
results.forEach(result => {
  const status = result.status === 200 ? '✅' : '❌';
  console.log(`\n## ${status} ${result.model.toUpperCase()} (${result.response_time_ms}ms)`);
  console.log(result.text.substring(0, 200) + (result.text.length > 200 ? '...' : ''));
});
