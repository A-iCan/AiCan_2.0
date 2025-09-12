#!/usr/bin/env node
import fs from 'fs';
import crypto from 'crypto';
import Ajv from 'ajv';
import addFormats from 'ajv-formats';
import { StateGraph, END } from "@langchain/core/main";

// Worker stubs (replace with real API calls later)
async function scaffold(blueprint){ return {code:`// scaffold for ${blueprint.appName}`, quality:0.85}; }
async function research(blueprint){ return {summary:`research for ${blueprint.appName}`, confidence:0.9}; }

// LangGraph Workflow
const workflow = new StateGraph({ channels:{ blueprint:{value:null}, researchResult:{value:null}, scaffoldResult:{value:null} }});
workflow.addNode("research", async (s)=>({researchResult: await research(s.blueprint)}));
workflow.addNode("scaffold", async (s)=>({scaffoldResult: await scaffold(s.blueprint)}));
workflow.setEntryPoint("research");
workflow.addEdge("research","scaffold");
workflow.addEdge("scaffold", END);
const app = workflow.compile();

function sha256(buf){ return crypto.createHash('sha256').update(buf).digest('hex'); }

async function main() {
  const bpPath = process.argv[2] || "";
  const trace = process.env.TRACE_ID || `DEVAGE-${Date.now()}`;
  if (!bpPath || !fs.existsSync(bpPath)) { console.error("Usage: node services/devage-orchestrator/hardened-index.js <blueprint.json>"); process.exit(2); }
  const schemaPath = "schemas/blueprint.schema.json";
  if (!fs.existsSync(schemaPath)) { console.error("Missing schemas/blueprint.schema.json"); process.exit(2); }

  const ajv = new Ajv({allErrors:true, strict:false}); addFormats(ajv);
  const schema = JSON.parse(fs.readFileSync(schemaPath,"utf-8"));
  const blueprint = JSON.parse(fs.readFileSync(bpPath,"utf-8"));
  const valid = ajv.validate(schema, blueprint);
  if (!valid) {
    const err = ajv.errors?.map(e=>`${e.instancePath} ${e.message}`).join("; ");
    console.error("Blueprint validation failed:", err);
    require('child_process').spawnSync('bash', ['-lc', `scripts/devage/evidence.sh ${trace} invalid '{\"errors\":\"${(err||"").replace(/"/g,'\\"') }\"}'`], {stdio:'inherit'});
    process.exit(1);
  }

  const finalState = await app.invoke({ blueprint });
  const meta = {
    blueprint_sha256: sha256(fs.readFileSync(bpPath)),
    research: finalState.researchResult, scaffold: finalState.scaffoldResult
  };
  require('child_process').spawnSync('bash', ['-lc', `scripts/devage/evidence.sh ${trace} run OK '${JSON.stringify(meta)}'`], {stdio:'inherit'});
  console.log("✅ DevAge run complete.\n", JSON.stringify(meta, null, 2));
}
main().catch(e=>{ console.error(e); process.exit(1); });
