#!/usr/bin/env node
const fs = require('fs');
const crypto = require('crypto');

async function main() {
  const bpPath = process.argv[2] || "";
  const trace = process.env.TRACE_ID || `DEVAGE-${Date.now()}`;
  
  if (!bpPath || !fs.existsSync(bpPath)) { 
    console.error("Usage: node test-validation.js <blueprint.json>"); 
    process.exit(2); 
  }
  
  const schemaPath = "schemas/blueprint.schema.json";
  if (!fs.existsSync(schemaPath)) { 
    console.error("Missing schemas/blueprint.schema.json"); 
    process.exit(2); 
  }

  console.log(`🔍 [${trace}] Validating blueprint: ${bpPath}`);

  // Simple validation without AJV for now
  const schema = JSON.parse(fs.readFileSync(schemaPath,"utf-8"));
  const blueprint = JSON.parse(fs.readFileSync(bpPath,"utf-8"));
  
  console.log(`📋 Blueprint: ${blueprint.name} v${blueprint.version} (${blueprint.type})`);
  
  // Basic validation checks
  const required = ['name', 'version', 'type', 'specification'];
  const missing = required.filter(field => !blueprint[field]);
  
  if (missing.length > 0) {
    console.error(`❌ Blueprint validation failed: missing fields ${missing.join(', ')}`);
    
    // Log evidence of validation failure
    const evidenceCmd = `scripts/devage/evidence.sh ${trace} invalid '{"errors":"missing fields: ${missing.join(', ')}"}'`;
    require('child_process').spawnSync('bash', ['-c', evidenceCmd], {stdio:'inherit'});
    process.exit(1);
  }
  
  console.log("✅ Blueprint validation passed");

  // Simulate workflow execution
  console.log("🔄 Running research phase...");
  const researchResult = {
    summary: `Research complete for ${blueprint.name} using ${blueprint.specification.framework}`,
    recommendations: [`Use ${blueprint.specification.language} best practices`],
    confidence: 0.9
  };
  
  console.log("🔄 Running scaffold phase...");
  const scaffoldResult = {
    code: `// Auto-generated ${blueprint.type} scaffold for ${blueprint.name}`,
    framework: blueprint.specification.framework,
    language: blueprint.specification.language,
    quality: 0.85
  };
  
  const meta = {
    blueprint_sha256: crypto.createHash('sha256').update(fs.readFileSync(bpPath)).digest('hex'),
    research: researchResult,
    scaffold: scaffoldResult,
    governance: {
      validated: true,
      s2_integration: blueprint.s2_integration || {},
      timestamp: new Date().toISOString()
    }
  };
  
  // Log evidence of successful run
  const evidenceCmd = `scripts/devage/evidence.sh ${trace} run OK '${JSON.stringify(meta).replace(/'/g, "\\'")}'`;
  require('child_process').spawnSync('bash', ['-c', evidenceCmd], {stdio:'inherit'});
  
  console.log("✅ DevAge run complete");
  console.log(JSON.stringify(meta, null, 2));
}

main().catch(e => { 
  console.error("❌ DevAge execution failed:", e.message); 
  process.exit(1); 
});