import { execSync } from 'node:child_process';
import fs from 'node:fs';

function lines(cmd){ 
  try {
    return execSync(cmd, { encoding: 'utf8' }).toString().trim().split('\n').filter(Boolean);
  } catch (e) {
    return [];
  }
}

const files = lines('git diff --name-only origin/main...HEAD 2>/dev/null || git diff --name-only HEAD~1...HEAD 2>/dev/null || true');

let score = 0;
let reasons = [];

// Heuristics
const critical = [/^api\//,/^src\/core\//,/^tools\/render\//,/^k8s\//,/^policy\//,/^app\/api\//,/^lib\//];
const riskyExt = [".yaml",".yml",".rego",".mjs",".ts",".tsx",".js"];
const size = lines('git diff --shortstat origin/main...HEAD 2>/dev/null || git diff --shortstat HEAD~1...HEAD 2>/dev/null || true')[0] || "";

if (files.length > 30) { score += 2; reasons.push('large_file_count'); }
for (const f of files) {
  if (!riskyExt.some(e=>f.endsWith(e))) continue;
  if (critical.some(r=>r.test(f))) { score += 3; reasons.push(`critical:${f}`); }
  try {
    const diff = execSync(`git diff -U0 origin/main...HEAD -- "${f}" 2>/dev/null || git diff -U0 HEAD~1...HEAD -- "${f}" 2>/dev/null | grep '^[+|-]' | wc -l`, { encoding: 'utf8' }).toString().trim();
    const delta = parseInt(diff,10)||0;
    if (delta > 200) { score += 2; reasons.push(`large_delta:${f}`); }
  } catch (e) {
    // Skip if file doesn't exist in comparison
  }
}

try {
  const cov = JSON.parse(fs.readFileSync('coverage/summary.json','utf8')).total?.statements?.pct ?? 0;
  if (cov < 70) { score += 2; reasons.push('low_coverage'); }
} catch {}

const level = score >= 6 ? 'high' : score >= 3 ? 'medium' : 'low';
console.log(JSON.stringify({ score, level, reasons, files }, null, 2));
