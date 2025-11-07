#!/usr/bin/env ts-node
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { dirname } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const reportPath = path.resolve(__dirname, '../automation/jules/reports/last-run.json');

if (!fs.existsSync(reportPath)) {
    console.log('### CP Crucible CI Run Summary\n\nNo execution report found.');
    process.exit(0);
}

const report = JSON.parse(fs.readFileSync(reportPath,'utf8'));

console.log('### CP Crucible CI Run Summary (Chinese Poker)');
console.log(`\n**SOP Version:** ${process.env.SOP_VERSION || 'v24.1'}`);

const failed = report.tasks.filter((t: any) => t.status !== 'PASS');
const status = failed.length > 0 ? '🔴 FAILED/SKIPPED (Execution)' : '🟢 PASS (Execution)';

console.log(`**Overall Status:** ${status}\n`);

report.tasks.forEach((t:any) => {
  console.log(`- **${t.id}** — ${t.title}: \`${t.status}\``);
});

console.log('\n**Grounding & Methodology:**');
console.log('- Framework: [A]iCan Dev Scientific Method (10/80/10 Model).');
console.log('- Strategy: Autonomous Pivot (Phase 2 REST API).');
console.log('- Infrastructure: Crucible 2.0 (Sandboxed, Quota-Aware, Zero Regression).');
