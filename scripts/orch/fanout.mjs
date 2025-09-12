import fs from 'node:fs';
import { callGemini, callOpenAI, callClaudeCLI } from './providers.mjs';

const trace = `FANOUT-${Date.now()}`;
const input = process.argv.slice(2).join(' ').trim();
if (!input) { console.error("Usage: node scripts/orch/fanout.mjs \"<prompt>\""); process.exit(64); }
const prompt = `${input}\n\n[trace_token:${trace}]`;

const results = await Promise.allSettled([ callGemini(prompt), callOpenAI(prompt), callClaudeCLI(prompt) ]);
const rec = { ts:new Date().toISOString(), trace, kind:'fanout', input, results: results.map(r=>r.value||{error:String(r.reason)}) };
fs.mkdirSync('receipts',{recursive:true});
fs.appendFileSync('receipts/fanout.jsonl', JSON.stringify(rec)+"\n");
console.log(`✅ Fan-out complete. Trace: ${trace}`);
