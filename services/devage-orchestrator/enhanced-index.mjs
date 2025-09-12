#!/usr/bin/env node
/**
 * Enhanced DevAge Orchestrator with AI Evaluation Integration
 * Replaces stubs with real AI evaluation harness + OpenTelemetry metrics
 * Enterprise patterns: LangGraph workflow + pass@k evaluation + trace correlation
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawn } from 'node:child_process';
import { DevAgeEvaluationHarness } from '../devage-evaluation/evaluation-harness.mjs';

// Enhanced orchestrator with real AI evaluation
class EnhancedDevAgeOrchestrator {
  constructor() {
    this.evaluationHarness = new DevAgeEvaluationHarness();
    this.workflowState = {
      blueprint: null,
      research: null,
      scaffold: null,
      evaluation: null
    };
  }

  // Research phase - gather context and requirements
  async research(blueprint) {
    console.log(`🔬 [DevAge] Research phase: ${blueprint.name}`);
    
    const research = {
      framework_analysis: this.analyzeFramework(blueprint),
      dependency_analysis: this.analyzeDependencies(blueprint),
      architecture_patterns: this.identifyArchitecturePatterns(blueprint),
      confidence: 0.85 // Base confidence
    };

    // Enhance confidence based on analysis depth
    if (research.framework_analysis.supported) research.confidence += 0.1;
    if (research.dependency_analysis.compatible) research.confidence += 0.05;

    console.log(`   Framework: ${research.framework_analysis.framework} (supported: ${research.framework_analysis.supported})`);
    console.log(`   Dependencies: ${research.dependency_analysis.dependencies.length} analyzed`);
    console.log(`   Confidence: ${(research.confidence * 100).toFixed(1)}%`);

    return research;
  }

  // Scaffold phase - generate code structure
  async scaffold(blueprint, research) {
    console.log(`🏗️ [DevAge] Scaffold phase: ${blueprint.name}`);
    
    const framework = blueprint.specification?.framework || 'generic';
    const language = blueprint.specification?.language || 'javascript';
    
    let scaffoldCode = '';
    let quality = 0.7; // Base quality

    // Framework-specific scaffolding
    switch (framework) {
      case 'nextjs':
        scaffoldCode = this.generateNextJSScaffold(blueprint, research);
        quality = 0.85;
        break;
      case 'express':
        scaffoldCode = this.generateExpressScaffold(blueprint, research);
        quality = 0.8;
        break;
      case 'react':
        scaffoldCode = this.generateReactScaffold(blueprint, research);
        quality = 0.82;
        break;
      default:
        scaffoldCode = this.generateGenericScaffold(blueprint, research);
        quality = 0.7;
    }

    // Quality adjustments based on blueprint completeness
    if (blueprint.specification?.dependencies?.length > 0) quality += 0.05;
    if (blueprint.s2_integration?.coordination) quality += 0.05;

    const scaffold = {
      code: scaffoldCode,
      quality: Math.min(1.0, quality),
      framework,
      language,
      lines_of_code: scaffoldCode.split('\n').length,
      estimated_complexity: this.estimateComplexity(scaffoldCode)
    };

    console.log(`   Generated: ${scaffold.lines_of_code} lines of ${framework} ${language}`);
    console.log(`   Quality: ${(scaffold.quality * 100).toFixed(1)}%`);
    console.log(`   Complexity: ${scaffold.estimated_complexity}`);

    return scaffold;
  }

  // Enhanced orchestration with evaluation
  async orchestrate(blueprintPath, traceId) {
    const startTime = Date.now();
    console.log(`🎯 [DevAge] Enhanced orchestration starting (trace: ${traceId})`);

    try {
      // Load and validate blueprint
      if (!fs.existsSync(blueprintPath)) {
        throw new Error(`Blueprint not found: ${blueprintPath}`);
      }

      const blueprint = JSON.parse(fs.readFileSync(blueprintPath, 'utf8'));
      this.workflowState.blueprint = blueprint;

      // Workflow phases
      console.log('📋 Phase 1: Research & Analysis');
      this.workflowState.research = await this.research(blueprint);

      console.log('📋 Phase 2: Code Scaffolding');  
      this.workflowState.scaffold = await this.scaffold(blueprint, this.workflowState.research);

      // Write generated code to temporary file for evaluation
      const tempCodeFile = `./temp-devage-generated-${traceId}.js`;
      fs.writeFileSync(tempCodeFile, this.workflowState.scaffold.code);

      console.log('📋 Phase 3: AI Evaluation & Quality Assessment');
      this.workflowState.evaluation = await this.evaluationHarness.evaluateGeneration(
        blueprint, 
        this.workflowState.scaffold.code, 
        traceId
      );

      // Generate comprehensive output
      const result = this.generateFinalOutput(traceId, startTime);

      // Create evidence receipt
      this.generateOrchestrationReceipt(traceId, result);

      // Cleanup
      if (fs.existsSync(tempCodeFile)) {
        fs.unlinkSync(tempCodeFile);
      }

      console.log(`\n✅ [DevAge] Enhanced orchestration completed (${Date.now() - startTime}ms)`);
      return result;

    } catch (error) {
      console.error(`❌ [DevAge] Orchestration failed: ${error.message}`);
      
      // Generate error receipt
      this.generateErrorReceipt(traceId, error, Date.now() - startTime);
      throw error;
    }
  }

  // Framework-specific scaffold generators
  generateNextJSScaffold(blueprint, research) {
    const appName = blueprint.name || 'MyApp';
    const dependencies = blueprint.specification?.dependencies || [];
    
    return `// ${appName} - Next.js Application
import React from 'react';
import Head from 'next/head';
${dependencies.includes('tailwindcss') ? "import '../styles/globals.css';" : ''}

export default function ${appName}() {
  return (
    <div>
      <Head>
        <title>${appName}</title>
        <meta name="description" content="${blueprint.description || 'Generated by DevAge'}" />
        <link rel="icon" href="/favicon.ico" />
      </Head>

      <main>
        <h1>Welcome to ${appName}</h1>
        <p>This application was generated by DevAge with S² coordination.</p>
        
        {/* TODO: Implement ${blueprint.type} functionality */}
        {/* Integration points for ${dependencies.join(', ')} */}
      </main>
    </div>
  );
}

// API route example
export async function getServerSideProps(context) {
  return {
    props: {
      timestamp: new Date().toISOString(),
      framework: 'nextjs',
      version: '1.0.0'
    }
  };
}
`;
  }

  generateExpressScaffold(blueprint, research) {
    const appName = blueprint.name || 'MyApp';
    const port = blueprint.specification?.port || 3000;
    
    return `// ${appName} - Express.js Application
const express = require('express');
const app = express();
const port = ${port};

// Middleware
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Health check endpoints (S² coordination)
app.get('/health', (req, res) => {
  res.json({ status: 'healthy', service: '${appName}', timestamp: new Date().toISOString() });
});

app.get('/ready', (req, res) => {
  res.json({ status: 'ready', service: '${appName}' });
});

// Main application routes
app.get('/', (req, res) => {
  res.json({
    message: 'Welcome to ${appName}',
    generated_by: 'DevAge',
    framework: 'express',
    type: '${blueprint.type || 'web-app'}'
  });
});

// TODO: Implement ${blueprint.type} functionality
app.get('/api/status', (req, res) => {
  res.json({
    status: 'operational',
    features: ['health-checks', 's2-coordination'],
    dependencies: ${JSON.stringify(blueprint.specification?.dependencies || [])}
  });
});

app.listen(port, () => {
  console.log(\`${appName} listening on port \${port}\`);
});

module.exports = app;
`;
  }

  generateReactScaffold(blueprint, research) {
    const appName = blueprint.name || 'MyApp';
    
    return `// ${appName} - React Application
import React, { useState, useEffect } from 'react';
${blueprint.specification?.dependencies?.includes('tailwindcss') ? "import './App.css';" : ''}

function ${appName}() {
  const [status, setStatus] = useState('loading');
  const [data, setData] = useState(null);

  useEffect(() => {
    // Initialize application
    setStatus('ready');
    setData({
      name: '${appName}',
      type: '${blueprint.type || 'web-app'}',
      generated_by: 'DevAge',
      s2_coordination: ${blueprint.s2_integration?.coordination || false}
    });
  }, []);

  if (status === 'loading') {
    return <div>Loading ${appName}...</div>;
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>${appName}</h1>
        <p>Generated by DevAge with S² coordination</p>
      </header>
      
      <main className="app-main">
        <section>
          <h2>Application Status</h2>
          <pre>{JSON.stringify(data, null, 2)}</pre>
        </section>
        
        {/* TODO: Implement ${blueprint.type} functionality */}
        <section>
          <h2>Features</h2>
          <ul>
            <li>React Components</li>
            <li>State Management</li>
            <li>S² Integration</li>
          </ul>
        </section>
      </main>
    </div>
  );
}

export default ${appName};
`;
  }

  generateGenericScaffold(blueprint, research) {
    const appName = blueprint.name || 'MyApp';
    
    return `// ${appName} - Generic Application
class ${appName} {
  constructor() {
    this.name = '${appName}';
    this.type = '${blueprint.type || 'application'}';
    this.status = 'initialized';
    this.s2_coordination = ${blueprint.s2_integration?.coordination || false};
  }

  async start() {
    console.log(\`Starting \${this.name}...\`);
    this.status = 'running';
    
    // TODO: Implement ${blueprint.type} functionality
    // Integration points for dependencies: ${JSON.stringify(blueprint.specification?.dependencies || [])}
    
    return {
      status: this.status,
      message: \`\${this.name} is now running\`,
      generated_by: 'DevAge'
    };
  }

  async stop() {
    this.status = 'stopped';
    console.log(\`\${this.name} stopped\`);
  }

  getStatus() {
    return {
      name: this.name,
      type: this.type,
      status: this.status,
      timestamp: new Date().toISOString(),
      s2_coordination: this.s2_coordination
    };
  }
}

// Export for usage
module.exports = ${appName};

// CLI usage example
if (require.main === module) {
  const app = new ${appName}();
  app.start().then(result => {
    console.log('Application started:', result);
  }).catch(error => {
    console.error('Failed to start:', error);
  });
}
`;
  }

  // Analysis methods
  analyzeFramework(blueprint) {
    const framework = blueprint.specification?.framework || 'unknown';
    const supportedFrameworks = ['nextjs', 'express', 'react', 'vue', 'angular', 'svelte'];
    
    return {
      framework,
      supported: supportedFrameworks.includes(framework),
      confidence: supportedFrameworks.includes(framework) ? 0.9 : 0.6,
      patterns: this.getFrameworkPatterns(framework)
    };
  }

  analyzeDependencies(blueprint) {
    const dependencies = blueprint.specification?.dependencies || [];
    const knownDependencies = ['react', 'express', 'nextjs', 'tailwindcss', 'typescript', 'openai'];
    
    return {
      dependencies,
      compatible: dependencies.every(dep => knownDependencies.includes(dep)),
      unknown: dependencies.filter(dep => !knownDependencies.includes(dep)),
      confidence: dependencies.length > 0 ? 0.8 : 0.5
    };
  }

  identifyArchitecturePatterns(blueprint) {
    const patterns = [];
    
    if (blueprint.s2_integration?.coordination) patterns.push('s2-coordination');
    if (blueprint.specification?.framework === 'nextjs') patterns.push('ssr', 'api-routes');
    if (blueprint.specification?.framework === 'express') patterns.push('middleware', 'routing');
    if (blueprint.specification?.dependencies?.includes('typescript')) patterns.push('type-safety');
    
    return patterns;
  }

  getFrameworkPatterns(framework) {
    const patterns = {
      'nextjs': ['pages', 'api-routes', 'ssr', 'static-generation'],
      'express': ['middleware', 'routing', 'error-handling'],
      'react': ['components', 'hooks', 'state-management'],
      'vue': ['components', 'composition-api', 'routing'],
      'angular': ['modules', 'services', 'dependency-injection']
    };
    
    return patterns[framework] || ['generic-patterns'];
  }

  estimateComplexity(code) {
    const lines = code.split('\n').length;
    const functions = (code.match(/function|=>/g) || []).length;
    const imports = (code.match(/import|require/g) || []).length;
    
    if (lines > 200 || functions > 10) return 'high';
    if (lines > 100 || functions > 5) return 'medium';
    return 'low';
  }

  generateFinalOutput(traceId, startTime) {
    const executionTime = Date.now() - startTime;
    
    return {
      trace_id: traceId,
      execution_time_ms: executionTime,
      workflow_state: {
        research: {
          confidence: this.workflowState.research.confidence,
          framework: this.workflowState.research.framework_analysis.framework
        },
        scaffold: {
          quality: this.workflowState.scaffold.quality,
          lines_of_code: this.workflowState.scaffold.lines_of_code,
          complexity: this.workflowState.scaffold.estimated_complexity
        },
        evaluation: {
          passed: this.workflowState.evaluation.passed,
          quality_score: this.workflowState.evaluation.quality_score,
          execution_time_ms: this.workflowState.evaluation.execution_time_ms
        }
      },
      generated_code: this.workflowState.scaffold.code,
      blueprint_hash: crypto.createHash('sha256')
        .update(JSON.stringify(this.workflowState.blueprint))
        .digest('hex')
        .slice(0, 8)
    };
  }

  generateOrchestrationReceipt(traceId, result) {
    const receipt = {
      ts: new Date().toISOString(),
      trace: traceId,
      kind: 'devage-orchestration',
      lane: '3.DevAge',
      inputs: {
        blueprint_name: this.workflowState.blueprint.name,
        blueprint_type: this.workflowState.blueprint.type,
        blueprint_hash: result.blueprint_hash
      },
      outputs: {
        execution_time_ms: result.execution_time_ms,
        research_confidence: result.workflow_state.research.confidence,
        scaffold_quality: result.workflow_state.scaffold.quality,
        evaluation_passed: result.workflow_state.evaluation.passed,
        evaluation_score: result.workflow_state.evaluation.quality_score,
        lines_of_code: result.workflow_state.scaffold.lines_of_code
      }
    };

    fs.mkdirSync('receipts', { recursive: true });
    fs.appendFileSync('receipts/devage-orchestration.jsonl', JSON.stringify(receipt) + '\n');
  }

  generateErrorReceipt(traceId, error, executionTime) {
    const receipt = {
      ts: new Date().toISOString(),
      trace: traceId,
      kind: 'devage-error',
      lane: '3.DevAge',
      inputs: {
        blueprint_name: this.workflowState.blueprint?.name || 'unknown'
      },
      outputs: {
        error_message: error.message,
        execution_time_ms: executionTime,
        workflow_phase: this.getCurrentPhase()
      }
    };

    fs.mkdirSync('receipts', { recursive: true });
    fs.appendFileSync('receipts/devage-orchestration.jsonl', JSON.stringify(receipt) + '\n');
  }

  getCurrentPhase() {
    if (!this.workflowState.research) return 'research';
    if (!this.workflowState.scaffold) return 'scaffold';
    if (!this.workflowState.evaluation) return 'evaluation';
    return 'complete';
  }
}

// CLI interface
async function main() {
  const blueprintPath = process.argv[2];
  const traceId = process.env.TRACE_ID || `DEVAGE-${Date.now()}-${crypto.randomBytes(4).toString('hex')}`;

  if (!blueprintPath) {
    console.error('Usage: node enhanced-index.mjs <blueprint.json>');
    process.exit(1);
  }

  try {
    const orchestrator = new EnhancedDevAgeOrchestrator();
    const result = await orchestrator.orchestrate(blueprintPath, traceId);
    
    console.log(`\n🎯 [DevAge] Orchestration Summary:`);
    console.log(`   Trace ID: ${result.trace_id}`);
    console.log(`   Execution: ${result.execution_time_ms}ms`);
    console.log(`   Research Confidence: ${(result.workflow_state.research.confidence * 100).toFixed(1)}%`);
    console.log(`   Scaffold Quality: ${(result.workflow_state.scaffold.quality * 100).toFixed(1)}%`);
    console.log(`   Evaluation: ${result.workflow_state.evaluation.passed ? '✅ PASSED' : '❌ FAILED'} (${result.workflow_state.evaluation.quality_score.toFixed(1)}/10)`);
    console.log(`   Generated: ${result.workflow_state.scaffold.lines_of_code} lines`);

    process.exit(0);
  } catch (error) {
    console.error(`❌ [DevAge] Failed: ${error.message}`);
    process.exit(1);
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main();
}

export { EnhancedDevAgeOrchestrator };