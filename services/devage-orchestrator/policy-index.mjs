#!/usr/bin/env node
import fs from 'node:fs';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import Ajv from 'ajv';
import addFormats from 'ajv-formats';
import { StateGraph, END } from 'langgraph';

const TRACE = process.env.TRACE_ID || `DEVAGE-${Date.now()}`;
const blueprintPath = process.argv[2];
if (!blueprintPath || !fs.existsSync(blueprintPath)) {
  console.error("Usage: node services/devage-orchestrator/policy-index.mjs <blueprint.json>");
  process.exit(64);
}

const schemaPath = "schemas/blueprint.schema.json";
if (!fs.existsSync(schemaPath)) {
  console.error("Missing schemas/blueprint.schema.json (run DevArch lane first)");
  process.exit(2);
}

// 1) JSON Schema validation
const ajv = new Ajv({allErrors:true, strict:false}); addFormats(ajv);
const schema = JSON.parse(fs.readFileSync(schemaPath, "utf-8"));
const bp = JSON.parse(fs.readFileSync(blueprintPath, "utf-8"));
if (!ajv.validate(schema, bp)) {
  const errs = ajv.errors?.map(e=>`${e.instancePath} ${e.message}`).join("; ");
  console.error("[DevAge] ❌ Schema validation failed:", errs);
  spawnSync('bash', ['-lc', `scripts/devage/evidence.sh ${TRACE} schema-fail FAIL '${JSON.stringify({errs})}'`], {stdio:'inherit'});
  process.exit(1);
}

// 2) Policy-as-code (OPA Conftest) validation
const conf = spawnSync('bash', ['-lc', `conftest test -p policies/devage ${blueprintPath} --no-fail`], {encoding:'utf8'});
if (conf.status !== 0) {
  spawnSync('bash', ['-lc', `scripts/devage/evidence.sh ${TRACE} opa-fail FAIL '${JSON.stringify({out: conf.stdout, err: conf.stderr})}'`], {stdio:'inherit'});
  process.exit(1);
}

// 3) LangGraph flow (research -> scaffold) [stubs; replace with real workers]
async function research(bp){ return {summary:`research ${bp.appName}`, confidence:0.9}; }
async function scaffold(bp){ return {code:`// skeleton for ${bp.appName}`, quality:0.85}; }

const workflow = new StateGraph({ channels:{ blueprint:{value:null}, researchResult:{value:null}, scaffoldResult:{value:null} }});
workflow.addNode("research", async (s)=>({researchResult: await research(s.blueprint)}));
workflow.addNode("scaffold", async (s)=>({scaffoldResult: await scaffold(s.blueprint)}));
workflow.setEntryPoint("research"); workflow.addEdge("research","scaffold"); workflow.addEdge("scaffold", END);
const app = workflow.compile();

const finalState = await app.invoke({ blueprint: bp });
const meta = {
  blueprint_sha256: crypto.createHash('sha256').update(fs.readFileSync(blueprintPath)).digest('hex'),
  research: finalState.researchResult,
  scaffold: finalState.scaffoldResult
};
spawnSync('bash', ['-lc', `scripts/devage/evidence.sh ${TRACE} run OK '${JSON.stringify(meta)}'`], {stdio:'inherit'});
console.log("✅ DevAge run completed.", JSON.stringify(meta,null,2));