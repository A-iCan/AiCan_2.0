#!/usr/bin/env ts-node
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { dirname } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const reportPath = path.resolve(__dirname, '../automation/jules/reports/last-run.json');

if (!fs.existsSync(reportPath)) {
    console.error(`[MergeProof Gate] Report not found. Assuming failure.`);
    process.exit(1);
}

const report = JSON.parse(fs.readFileSync(reportPath,'utf8'));
// Check for tasks that did not PASS (includes FAIL and SKIPPED_QUOTA)
const unsuccessful = report.tasks.filter((t: any) => t.status !== 'PASS');

if (unsuccessful.length > 0) {
  console.error(`[MergeProof Gate] FAILED: ${unsuccessful.length} Jules tasks did not complete successfully.`);
  console.error(`Unsuccessful IDs: ${unsuccessful.map((t:any)=> `${t.id} (${t.status})`).join(', ')}`);
  process.exit(1); // BLOCK MERGE (Google Guardrail Pattern)
}

console.log('[MergeProof Gate] PASS: All Jules tasks executed successfully.');
