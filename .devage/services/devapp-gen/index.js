#!/usr/bin/env node
/**
 * S² DevApp Generator - Enterprise ViveCode Integration
 * Combines local scaffolding with VibeCodeApp SSH remote development
 */

import { execSync } from "child_process";
import fs from "fs";
import path from "path";

// Enterprise app templates with SRE compliance
const APP_TEMPLATES = {
  'nextjs-sre': {
    description: 'Next.js app with mandatory SRE endpoints',
    structure: {
      'package.json': {
        name: '{{APP_NAME}}',
        version: '1.0.0',
        type: 'module',
        scripts: {
          dev: 'next dev',
          build: 'next build', 
          start: 'next start',
          test: 'jest',
          lint: 'next lint'
        },
        dependencies: {
          'next': '^14.0.0',
          'react': '^18.0.0',
          'react-dom': '^18.0.0',
          'express': '^4.19.2'
        }
      },
      'src/app/api/sre/live/route.ts': `// Mandatory SRE endpoint - DO NOT REMOVE
export async function GET() {
  return Response.json({ 
    status: 'live',
    service: '{{APP_NAME}}',
    timestamp: new Date().toISOString()
  });
}`,
      'src/app/api/sre/ready/route.ts': `// Mandatory SRE endpoint - DO NOT REMOVE  
export async function GET() {
  return Response.json({
    status: 'ready',
    service: '{{APP_NAME}}',
    dependencies: 'healthy'
  });
}`,
      'src/app/api/sre/metrics/route.ts': `// Golden Signals endpoint
export async function GET() {
  return Response.json({
    golden_signals: {
      latency_ms: 0,
      traffic_rps: 0, 
      errors_per_min: 0,
      saturation_pct: 0
    },
    uptime_ms: process.uptime() * 1000
  });
}`,
      'README.md': `# {{APP_NAME}}

Enterprise-grade Next.js application with SRE compliance.

## SRE Endpoints
- \`/api/sre/live\` - Liveness probe
- \`/api/sre/ready\` - Readiness probe  
- \`/api/sre/metrics\` - Golden Signals

## Development
\`\`\`bash
npm run dev     # Start development server
npm run test    # Run tests
npm run build   # Production build
\`\`\`

Generated with S² DevApp Generator
`,
      '.cursorrules': `# S² Enterprise Cursor Rules
# These rules enforce architecture compliance during development

## Mandatory Requirements
- All API routes must include error handling
- SRE endpoints (/api/sre/*) must never be modified without approval
- Golden Signals must be instrumented in all services
- No direct database calls in components - use services layer

## Code Style  
- Use TypeScript for all new files
- Follow Next.js 14+ app router patterns
- Implement proper error boundaries
- Add JSDoc comments for public functions

## Security
- Validate all inputs with Zod schemas
- Use environment variables for secrets
- Implement rate limiting for APIs
- Add CSRF protection for mutations
`
    }
  },
  'fastapi-sre': {
    description: 'FastAPI microservice with SRE endpoints',
    structure: {
      'requirements.txt': 'fastapi[standard]==0.104.0\nuvicorn==0.24.0',
      'main.py': `from fastapi import FastAPI
from datetime import datetime
import time

app = FastAPI(title="{{APP_NAME}}")
start_time = time.time()

@app.get("/live")
async def liveness():
    return {"status": "live", "service": "{{APP_NAME}}"}
    
@app.get("/ready") 
async def readiness():
    return {"status": "ready", "service": "{{APP_NAME}}"}
    
@app.get("/metrics")
async def metrics():
    return {
        "golden_signals": {
            "latency_ms": 0,
            "traffic_rps": 0,
            "errors_per_min": 0, 
            "saturation_pct": 0
        },
        "uptime_ms": (time.time() - start_time) * 1000
    }

@app.get("/")
async def root():
    return {"message": "{{APP_NAME}} is running"}
`,
      'README.md': `# {{APP_NAME}}

Enterprise FastAPI microservice with SRE compliance.

## SRE Endpoints
- \`/live\` - Liveness probe
- \`/ready\` - Readiness probe
- \`/metrics\` - Golden Signals

## Development
\`\`\`bash
pip install -r requirements.txt
uvicorn main:app --reload
\`\`\`
`
    }
  }
};

function generateApp(name, template = 'nextjs-sre', prompt = '') {
  console.log(`[DevAppGen] Generating ${template} app: ${name}`);
  
  const appDir = path.join('apps', name);
  const templateConfig = APP_TEMPLATES[template];
  
  if (!templateConfig) {
    throw new Error(`Unknown template: ${template}`);
  }
  
  // Create directory structure
  if (!fs.existsSync(appDir)) {
    fs.mkdirSync(appDir, { recursive: true });
  }
  
  // Generate files from template
  for (const [filePath, content] of Object.entries(templateConfig.structure)) {
    const fullPath = path.join(appDir, filePath);
    const dir = path.dirname(fullPath);
    
    // Create nested directories
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }
    
    // Process template variables
    let processedContent;
    if (typeof content === 'object') {
      processedContent = JSON.stringify(content, null, 2);
    } else {
      processedContent = content;
    }
    
    processedContent = processedContent.replace(/\{\{APP_NAME\}\}/g, name);
    if (prompt) {
      processedContent = processedContent.replace(/\{\{PROMPT\}\}/g, prompt);
    }
    
    fs.writeFileSync(fullPath, processedContent);
  }
  
  // Create structured receipt
  const receipt = {
    app_name: name,
    template: template,
    prompt: prompt,
    generated_at: new Date().toISOString(),
    files_created: Object.keys(templateConfig.structure).length,
    sre_compliance: true,
    ready_for_cursor: true
  };
  
  fs.writeFileSync(
    path.join(appDir, '.devapp-receipt.json'), 
    JSON.stringify(receipt, null, 2)
  );
  
  console.log(`✅ [DevAppGen] App scaffolded at ${appDir}`);
  console.log(`📋 [DevAppGen] SRE endpoints: /api/sre/{live,ready,metrics}`);
  console.log(`🎯 [DevAppGen] Ready for Cursor SSH connection`);
  
  return receipt;
}

// CLI interface
const [,, name, template, ...promptParts] = process.argv;
if (!name) {
  console.error('Usage: node index.js <app-name> [template] [prompt...]');
  console.error('Templates:', Object.keys(APP_TEMPLATES).join(', '));
  process.exit(1);
}

const prompt = promptParts.join(' ');
generateApp(name, template || 'nextjs-sre', prompt);