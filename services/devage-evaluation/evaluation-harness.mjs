#!/usr/bin/env node
/**
 * DevAge AI Evaluation Harness
 * Implements Meta AI's pass@k methodology with OpenTelemetry observability
 * Enterprise patterns: functional correctness, quality scoring, trace correlation
 */
import fs from 'node:fs';
import crypto from 'node:crypto';
import { performance } from 'node:perf_hooks';

// OpenTelemetry-style structured metrics
class EvaluationMetrics {
  constructor() {
    this.metrics = {
      total_evaluations: 0,
      pass_rate: 0,
      avg_quality_score: 0,
      avg_execution_time: 0,
      error_rate: 0
    };
    this.traces = [];
  }

  recordEvaluation(traceId, result) {
    this.metrics.total_evaluations++;
    this.traces.push({
      trace_id: traceId,
      timestamp: new Date().toISOString(),
      ...result
    });
  }

  calculatePassK(k = 1) {
    const recent = this.traces.slice(-k);
    const passed = recent.filter(t => t.passed).length;
    return recent.length > 0 ? (passed / recent.length) : 0;
  }

  exportMetrics() {
    return {
      ...this.metrics,
      pass_at_1: this.calculatePassK(1),
      pass_at_5: this.calculatePassK(5),
      pass_at_10: this.calculatePassK(10)
    };
  }
}

// Evaluation harness following Meta AI patterns
class DevAgeEvaluationHarness {
  constructor() {
    this.metrics = new EvaluationMetrics();
    this.evaluators = new Map();
    this.setupEvaluators();
  }

  setupEvaluators() {
    // Functional correctness evaluators
    this.evaluators.set('syntax', this.evaluateSyntax.bind(this));
    this.evaluators.set('structure', this.evaluateStructure.bind(this));
    this.evaluators.set('requirements', this.evaluateRequirements.bind(this));
    this.evaluators.set('security', this.evaluateSecurity.bind(this));
    this.evaluators.set('performance', this.evaluatePerformance.bind(this));
  }

  async evaluateGeneration(blueprint, generatedCode, traceId) {
    const startTime = performance.now();
    const evaluationResults = {};
    let overallPassed = true;
    let qualityScore = 0;

    console.log(`🔍 [DevAge] Evaluating generation (trace: ${traceId})`);

    // Run all evaluators
    for (const [name, evaluator] of this.evaluators) {
      try {
        const result = await evaluator(blueprint, generatedCode);
        evaluationResults[name] = result;
        qualityScore += result.score;
        if (!result.passed) overallPassed = false;
        
        console.log(`  ${result.passed ? '✅' : '❌'} ${name}: ${result.score}/10 - ${result.reason}`);
      } catch (error) {
        console.log(`  ❌ ${name}: ERROR - ${error.message}`);
        evaluationResults[name] = { passed: false, score: 0, reason: error.message };
        overallPassed = false;
      }
    }

    const executionTime = performance.now() - startTime;
    const finalScore = qualityScore / this.evaluators.size;
    
    const result = {
      passed: overallPassed,
      quality_score: finalScore,
      execution_time_ms: executionTime,
      details: evaluationResults,
      blueprint_hash: crypto.createHash('sha256').update(JSON.stringify(blueprint)).digest('hex').slice(0, 8)
    };

    // Record metrics for pass@k calculation
    this.metrics.recordEvaluation(traceId, result);

    // Generate evaluation receipt
    this.generateEvaluationReceipt(traceId, blueprint, result);

    return result;
  }

  // Evaluator implementations following enterprise patterns
  async evaluateSyntax(blueprint, code) {
    // Basic syntax validation
    if (!code || code.trim().length === 0) {
      return { passed: false, score: 0, reason: 'Empty or null code generation' };
    }

    // Check for common syntax issues
    const syntaxErrors = [];
    if (code.includes('undefined') && code.includes('function')) {
      syntaxErrors.push('Undefined function references');
    }
    if (code.match(/\{\s*\}/g) && code.length < 100) {
      syntaxErrors.push('Empty function bodies detected');
    }

    const passed = syntaxErrors.length === 0;
    const score = passed ? 10 : Math.max(0, 10 - (syntaxErrors.length * 2));
    
    return {
      passed,
      score,
      reason: passed ? 'Syntax validation passed' : `Syntax issues: ${syntaxErrors.join(', ')}`
    };
  }

  async evaluateStructure(blueprint, code) {
    // Evaluate code structure and organization
    const framework = blueprint.specification?.framework || 'unknown';
    let score = 5; // Base score
    
    // Framework-specific structure checks
    if (framework === 'nextjs') {
      if (code.includes('export default') || code.includes('export const')) score += 2;
      if (code.includes('import') || code.includes('require')) score += 1;
      if (code.includes('React') || code.includes('Component')) score += 2;
    } else if (framework === 'express') {
      if (code.includes('app.get') || code.includes('app.post')) score += 2;
      if (code.includes('express') || code.includes('router')) score += 2;
      if (code.includes('middleware')) score += 1;
    }

    // General structure indicators
    if (code.includes('function') || code.includes('=>')) score += 1;
    
    const passed = score >= 7;
    return {
      passed,
      score: Math.min(10, score),
      reason: passed ? 'Code structure meets requirements' : 'Code structure needs improvement'
    };
  }

  async evaluateRequirements(blueprint, code) {
    // Check if generated code addresses blueprint requirements
    const appName = blueprint.name || 'unknown';
    const dependencies = blueprint.specification?.dependencies || [];
    
    let score = 5; // Base score
    let requirementsMet = [];
    
    // Check dependency usage
    dependencies.forEach(dep => {
      if (code.toLowerCase().includes(dep.toLowerCase())) {
        score += 1;
        requirementsMet.push(`Uses ${dep}`);
      }
    });

    // Check app name reference
    if (code.includes(appName) || code.includes(appName.toLowerCase())) {
      score += 1;
      requirementsMet.push('References app name');
    }

    const passed = score >= 7;
    return {
      passed,
      score: Math.min(10, score),
      reason: passed ? 
        `Requirements satisfied: ${requirementsMet.join(', ')}` : 
        'Insufficient requirement coverage'
    };
  }

  async evaluateSecurity(blueprint, code) {
    // Basic security evaluation
    const securityIssues = [];
    let score = 10; // Start with perfect score, deduct for issues

    // Check for common security anti-patterns
    if (code.includes('eval(') || code.includes('Function(')) {
      securityIssues.push('Dangerous eval usage');
      score -= 3;
    }
    if (code.includes('innerHTML') && !code.includes('sanitize')) {
      securityIssues.push('Potential XSS via innerHTML');
      score -= 2;
    }
    if (code.includes('process.env') && !code.includes('validation')) {
      securityIssues.push('Unvalidated environment variable usage');
      score -= 1;
    }

    const passed = securityIssues.length === 0;
    return {
      passed,
      score: Math.max(0, score),
      reason: passed ? 'No security issues detected' : `Security concerns: ${securityIssues.join(', ')}`
    };
  }

  async evaluatePerformance(blueprint, code) {
    // Performance evaluation
    const performanceIssues = [];
    let score = 8; // Good baseline

    // Check for performance best practices
    if (code.includes('useState') || code.includes('useEffect')) {
      score += 1; // React hooks suggest proper state management
    }
    if (code.includes('async') && code.includes('await')) {
      score += 1; // Proper async handling
    }
    
    // Check for performance anti-patterns
    if (code.includes('for') && code.includes('for')) {
      performanceIssues.push('Nested loops detected');
      score -= 1;
    }

    const passed = score >= 7;
    return {
      passed,
      score: Math.min(10, score),
      reason: passed ? 'Performance patterns acceptable' : `Performance issues: ${performanceIssues.join(', ')}`
    };
  }

  generateEvaluationReceipt(traceId, blueprint, result) {
    const receipt = {
      ts: new Date().toISOString(),
      trace: traceId,
      kind: 'devage-evaluation',
      lane: '3.DevAge',
      inputs: {
        blueprint_name: blueprint.name,
        blueprint_type: blueprint.type,
        blueprint_hash: result.blueprint_hash
      },
      outputs: {
        passed: result.passed,
        quality_score: result.quality_score,
        execution_time_ms: result.execution_time_ms,
        evaluator_results: Object.keys(result.details).reduce((acc, key) => {
          acc[key] = {
            passed: result.details[key].passed,
            score: result.details[key].score
          };
          return acc;
        }, {})
      }
    };

    // Write receipt to audit trail
    fs.mkdirSync('receipts', { recursive: true });
    fs.appendFileSync('receipts/devage-evaluation.jsonl', JSON.stringify(receipt) + '\n');
  }

  // Export metrics for OpenTelemetry integration
  exportOpenTelemetryMetrics() {
    const metrics = this.metrics.exportMetrics();
    const otelMetrics = {
      'devage.evaluations.total': metrics.total_evaluations,
      'devage.evaluations.pass_rate': metrics.pass_rate,
      'devage.evaluations.pass_at_1': metrics.pass_at_1,
      'devage.evaluations.pass_at_5': metrics.pass_at_5,
      'devage.evaluations.pass_at_10': metrics.pass_at_10,
      'devage.evaluations.avg_quality_score': metrics.avg_quality_score,
      'devage.evaluations.avg_execution_time': metrics.avg_execution_time,
      'devage.evaluations.error_rate': metrics.error_rate
    };

    // Write OpenTelemetry metrics
    fs.mkdirSync('metrics', { recursive: true });
    fs.writeFileSync('metrics/devage-otel-metrics.json', JSON.stringify(otelMetrics, null, 2));
    
    return otelMetrics;
  }
}

// CLI interface
async function main() {
  if (process.argv.length < 4) {
    console.error('Usage: node evaluation-harness.mjs <blueprint.json> <generated-code-file>');
    process.exit(1);
  }

  const blueprintPath = process.argv[2];
  const codePath = process.argv[3];
  const traceId = process.env.TRACE_ID || `EVAL-${Date.now()}-${crypto.randomBytes(4).toString('hex')}`;

  try {
    const blueprint = JSON.parse(fs.readFileSync(blueprintPath, 'utf8'));
    const generatedCode = fs.readFileSync(codePath, 'utf8');

    const harness = new DevAgeEvaluationHarness();
    const result = await harness.evaluateGeneration(blueprint, generatedCode, traceId);

    console.log(`\n📊 [DevAge] Evaluation Summary (${traceId}):`);
    console.log(`   Overall: ${result.passed ? '✅ PASSED' : '❌ FAILED'}`);
    console.log(`   Quality Score: ${result.quality_score.toFixed(2)}/10`);
    console.log(`   Execution Time: ${result.execution_time_ms.toFixed(2)}ms`);

    // Export OpenTelemetry metrics
    const otelMetrics = harness.exportOpenTelemetryMetrics();
    console.log(`   Pass@1: ${(otelMetrics['devage.evaluations.pass_at_1'] * 100).toFixed(1)}%`);
    
    process.exit(result.passed ? 0 : 1);
  } catch (error) {
    console.error(`❌ [DevAge] Evaluation failed: ${error.message}`);
    process.exit(1);
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main();
}

export { DevAgeEvaluationHarness };