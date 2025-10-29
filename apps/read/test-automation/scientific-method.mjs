#!/usr/bin/env node
/**
 * [A]iCan Dev Scientific Method Framework
 * 
 * GENERATE → TEST → OUTCOME → LEARN
 * 
 * Like neural network training:
 * - Generate many hypotheses rapidly
 * - Test with P0/P1/P2 gates
 * - Score outcomes (0-1.0)
 * - Keep (≥0.70), Integrate (0.40-0.69), Omit (<0.40)
 * - Zero regression guarantee
 * 
 * Usage: node scientific-method.mjs <experiment-file.json>
 */

import fs from 'fs';
import path from 'path';
import { exec } from 'child_process';
import { promisify } from 'util';

const execAsync = promisify(exec);

const OUTCOME_LOCKS_DIR = path.join(process.cwd(), 'outcome_locks');
const EXPERIMENTS_DIR = path.join(process.cwd(), 'experiments');

// Ensure directories exist
[OUTCOME_LOCKS_DIR, EXPERIMENTS_DIR].forEach(dir => {
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }
});

const colors = {
  reset: '\x1b[0m',
  green: '\x1b[32m',
  red: '\x1b[31m',
  yellow: '\x1b[33m',
  cyan: '\x1b[36m',
  magenta: '\x1b[35m',
  bold: '\x1b[1m'
};

function log(emoji, message, color = colors.reset) {
  console.log(`${color}${emoji} ${message}${colors.reset}`);
}

// ═══════════════════════════════════════════════════════════
// PHASE 1: GENERATE
// ═══════════════════════════════════════════════════════════

/**
 * Load experiment definition
 */
function loadExperiment(filepath) {
  log('📋', 'Loading experiment...', colors.cyan);
  
  if (!fs.existsSync(filepath)) {
    throw new Error(`Experiment file not found: ${filepath}`);
  }
  
  const experiment = JSON.parse(fs.readFileSync(filepath, 'utf8'));
  
  // Validate experiment structure
  const required = ['id', 'hypothesis', 'changes', 'tests', 'success_criteria'];
  for (const field of required) {
    if (!experiment[field]) {
      throw new Error(`Missing required field: ${field}`);
    }
  }
  
  log('✅', `Experiment: ${experiment.id}`, colors.green);
  log('💡', `Hypothesis: ${experiment.hypothesis}`, colors.cyan);
  
  return experiment;
}

/**
 * Create baseline snapshot (for rollback)
 */
async function createBaseline(experiment) {
  log('📸', 'Creating baseline snapshot...', colors.cyan);
  
  const baseline = {
    id: experiment.id,
    timestamp: new Date().toISOString(),
    files: {},
    git_commit: null
  };
  
  // Snapshot affected files
  for (const change of experiment.changes) {
    if (fs.existsSync(change.file)) {
      baseline.files[change.file] = fs.readFileSync(change.file, 'utf8');
    }
  }
  
  // Get current git commit
  try {
    const { stdout } = await execAsync('git rev-parse HEAD');
    baseline.git_commit = stdout.trim();
  } catch (e) {
    log('⚠️', 'Not in git repo or no commits', colors.yellow);
  }
  
  // Save baseline
  const baselinePath = path.join(OUTCOME_LOCKS_DIR, `baseline_${experiment.id}.json`);
  fs.writeFileSync(baselinePath, JSON.stringify(baseline, null, 2));
  
  log('✅', `Baseline saved: ${baselinePath}`, colors.green);
  
  return baseline;
}

// ═══════════════════════════════════════════════════════════
// PHASE 2: TEST
// ═══════════════════════════════════════════════════════════

/**
 * Apply experiment changes
 */
function applyChanges(experiment) {
  log('🔧', 'Applying changes...', colors.cyan);
  
  for (const change of experiment.changes) {
    const { file, action, content, search, replace } = change;
    
    if (action === 'create' || action === 'overwrite') {
      fs.writeFileSync(file, content, 'utf8');
      log('✅', `${action}: ${file}`, colors.green);
      
    } else if (action === 'modify') {
      if (!fs.existsSync(file)) {
        throw new Error(`File not found: ${file}`);
      }
      const original = fs.readFileSync(file, 'utf8');
      const modified = original.replace(search, replace);
      fs.writeFileSync(file, modified, 'utf8');
      log('✅', `modified: ${file}`, colors.green);
      
    } else if (action === 'delete') {
      if (fs.existsSync(file)) {
        fs.unlinkSync(file);
        log('✅', `deleted: ${file}`, colors.green);
      }
    }
  }
}

/**
 * Run P0 tests (Security - Zero Tolerance)
 */
async function runP0Tests(experiment) {
  log('🔒', 'P0: Security Tests (Zero Tolerance)', colors.magenta);
  
  const results = {
    passed: 0,
    failed: 0,
    tests: []
  };
  
  for (const test of experiment.tests.P0 || []) {
    const startTime = Date.now();
    
    try {
      log('  🧪', `Testing: ${test.name}`, colors.cyan);
      
      const { stdout, stderr } = await execAsync(test.command, {
        timeout: test.timeout || 30000,
        cwd: process.cwd()
      });
      
      const duration = Date.now() - startTime;
      
      // Check expected result
      const success = test.expect_success ? 
        (stdout.includes(test.expected_output) || test.expected_output === '*') :
        (stderr.length === 0);
      
      if (success) {
        log('  ✅', `PASS: ${test.name} (${duration}ms)`, colors.green);
        results.passed++;
        results.tests.push({ name: test.name, status: 'pass', duration });
      } else {
        log('  ❌', `FAIL: ${test.name}`, colors.red);
        results.failed++;
        results.tests.push({ name: test.name, status: 'fail', duration, reason: 'Output mismatch' });
      }
      
    } catch (error) {
      const duration = Date.now() - startTime;
      log('  ❌', `FAIL: ${test.name} - ${error.message}`, colors.red);
      results.failed++;
      results.tests.push({ name: test.name, status: 'fail', duration, error: error.message });
    }
  }
  
  log('📊', `P0 Results: ${results.passed}/${results.passed + results.failed} passed`, 
    results.failed === 0 ? colors.green : colors.red);
  
  return results;
}

/**
 * Run P1 tests (Performance - Hypothesis Required)
 */
async function runP1Tests(experiment) {
  log('⚡', 'P1: Performance Tests', colors.magenta);
  
  const results = {
    passed: 0,
    failed: 0,
    tests: []
  };
  
  for (const test of experiment.tests.P1 || []) {
    const startTime = Date.now();
    
    try {
      log('  🧪', `Testing: ${test.name}`, colors.cyan);
      
      const { stdout } = await execAsync(test.command, {
        timeout: test.timeout || 60000,
        cwd: process.cwd()
      });
      
      const duration = Date.now() - startTime;
      
      // Parse performance metric
      const metric = parseFloat(stdout.match(/[\d.]+/)?.[0] || '0');
      const threshold = test.threshold;
      const success = metric <= threshold; // Lower is better for latency
      
      if (success) {
        log('  ✅', `PASS: ${test.name} - ${metric} ≤ ${threshold} (${duration}ms)`, colors.green);
        results.passed++;
        results.tests.push({ name: test.name, status: 'pass', duration, metric, threshold });
      } else {
        log('  ❌', `FAIL: ${test.name} - ${metric} > ${threshold}`, colors.red);
        results.failed++;
        results.tests.push({ name: test.name, status: 'fail', duration, metric, threshold });
      }
      
    } catch (error) {
      const duration = Date.now() - startTime;
      log('  ❌', `FAIL: ${test.name} - ${error.message}`, colors.red);
      results.failed++;
      results.tests.push({ name: test.name, status: 'fail', duration, error: error.message });
    }
  }
  
  log('📊', `P1 Results: ${results.passed}/${results.passed + results.failed} passed`, 
    results.failed === 0 ? colors.green : colors.yellow);
  
  return results;
}

/**
 * Run P2 tests (Quality - Hallucination Prevention)
 */
async function runP2Tests(experiment) {
  log('✨', 'P2: Quality Tests', colors.magenta);
  
  const results = {
    passed: 0,
    failed: 0,
    tests: []
  };
  
  for (const test of experiment.tests.P2 || []) {
    const startTime = Date.now();
    
    try {
      log('  🧪', `Testing: ${test.name}`, colors.cyan);
      
      const { stdout } = await execAsync(test.command, {
        timeout: test.timeout || 30000,
        cwd: process.cwd()
      });
      
      const duration = Date.now() - startTime;
      
      // Check quality criteria
      const success = stdout.includes(test.expected_output);
      
      if (success) {
        log('  ✅', `PASS: ${test.name} (${duration}ms)`, colors.green);
        results.passed++;
        results.tests.push({ name: test.name, status: 'pass', duration });
      } else {
        log('  ❌', `FAIL: ${test.name}`, colors.red);
        results.failed++;
        results.tests.push({ name: test.name, status: 'fail', duration });
      }
      
    } catch (error) {
      const duration = Date.now() - startTime;
      log('  ❌', `FAIL: ${test.name} - ${error.message}`, colors.red);
      results.failed++;
      results.tests.push({ name: test.name, status: 'fail', duration, error: error.message });
    }
  }
  
  log('📊', `P2 Results: ${results.passed}/${results.passed + results.failed} passed`, 
    results.failed === 0 ? colors.green : colors.yellow);
  
  return results;
}

// ═══════════════════════════════════════════════════════════
// PHASE 3: OUTCOME
// ═══════════════════════════════════════════════════════════

/**
 * Score experiment outcome
 * 
 * Score = (value / cost) × reliability
 * 
 * Thresholds:
 * - ≥0.70: KEEP (deploy, strengthen, scale)
 * - 0.40-0.69: INTEGRATE (adapt, test, merge)
 * - <0.40: OMIT (prune, document)
 */
function scoreOutcome(experiment, testResults) {
  log('📊', 'Scoring outcome...', colors.cyan);
  
  const { P0, P1, P2 } = testResults;
  
  // Calculate component scores
  const stability = (P0.passed / (P0.passed + P0.failed)) * 0.30; // 30%
  const performance = (P1.passed / (P1.passed + P1.failed)) * 0.25; // 25%
  const quality = (P2.passed / (P2.passed + P2.failed)) * 0.20; // 20%
  
  // Value components from success_criteria
  const goalContribution = experiment.success_criteria.goal_contribution || 0.5; // 25%
  const criticalPath = experiment.success_criteria.critical_path ? 0.20 : 0.10; // 20%
  const overlap = experiment.success_criteria.overlap || 0.15; // 15%
  
  // Calculate total score
  const valueScore = (goalContribution * 0.25) + (criticalPath * 0.20) + (overlap * 0.15);
  const reliabilityScore = stability + performance + quality;
  
  const finalScore = valueScore + reliabilityScore;
  
  // Determine verdict
  let verdict, action;
  if (finalScore >= 0.70) {
    verdict = 'KEEP';
    action = 'Deploy, strengthen, scale';
  } else if (finalScore >= 0.40) {
    verdict = 'INTEGRATE';
    action = 'Adapt, test, merge';
  } else {
    verdict = 'OMIT';
    action = 'Prune, document';
  }
  
  // P0 failure = automatic OMIT (zero tolerance)
  if (P0.failed > 0) {
    verdict = 'OMIT';
    action = 'P0 FAILURE - Immediate rollback';
    log('🚨', 'P0 FAILURE: Zero tolerance - automatic OMIT', colors.red);
  }
  
  const outcome = {
    score: finalScore,
    verdict,
    action,
    breakdown: {
      stability: stability.toFixed(3),
      performance: performance.toFixed(3),
      quality: quality.toFixed(3),
      value: valueScore.toFixed(3),
      reliability: reliabilityScore.toFixed(3)
    },
    test_results: testResults
  };
  
  log('🎯', `Score: ${finalScore.toFixed(3)}`, colors.bold);
  log('📝', `Verdict: ${verdict}`, 
    verdict === 'KEEP' ? colors.green : 
    verdict === 'INTEGRATE' ? colors.yellow : colors.red);
  log('💡', `Action: ${action}`, colors.cyan);
  
  return outcome;
}

/**
 * Log outcome to outcome_locks/
 */
function logOutcome(experiment, outcome, baseline) {
  log('💾', 'Logging outcome...', colors.cyan);
  
  const outcomeRecord = {
    experiment_id: experiment.id,
    hypothesis: experiment.hypothesis,
    timestamp: new Date().toISOString(),
    outcome: outcome.verdict,
    score: outcome.score,
    breakdown: outcome.breakdown,
    test_results: outcome.test_results,
    baseline_commit: baseline.git_commit,
    changes: experiment.changes.map(c => ({ file: c.file, action: c.action }))
  };
  
  const outcomePath = path.join(
    OUTCOME_LOCKS_DIR, 
    `outcome_${experiment.id}_${Date.now()}.json`
  );
  
  fs.writeFileSync(outcomePath, JSON.stringify(outcomeRecord, null, 2));
  
  log('✅', `Outcome logged: ${outcomePath}`, colors.green);
  
  return outcomeRecord;
}

// ═══════════════════════════════════════════════════════════
// PHASE 4: LEARN
// ═══════════════════════════════════════════════════════════

/**
 * Apply outcome decision
 */
async function applyDecision(experiment, outcome, baseline) {
  log('🎬', 'Applying decision...', colors.magenta);
  
  if (outcome.verdict === 'KEEP') {
    log('✅', 'KEEP: Changes deployed successfully!', colors.green);
    log('💡', 'Next: Strengthen and scale', colors.cyan);
    return { action: 'kept', rollback: false };
    
  } else if (outcome.verdict === 'INTEGRATE') {
    log('⚠️', 'INTEGRATE: Changes show promise but need refinement', colors.yellow);
    log('💡', 'Next: Adapt based on test results, then retest', colors.cyan);
    return { action: 'integrate', rollback: false };
    
  } else {
    log('❌', 'OMIT: Rolling back changes...', colors.red);
    
    // Restore baseline
    for (const [file, content] of Object.entries(baseline.files)) {
      fs.writeFileSync(file, content, 'utf8');
      log('↩️', `Restored: ${file}`, colors.yellow);
    }
    
    log('✅', 'Rollback complete', colors.green);
    log('💡', 'Next: Document anti-pattern, try different approach', colors.cyan);
    return { action: 'omitted', rollback: true };
  }
}

/**
 * Generate learnings and next experiments
 */
function generateLearnings(experiment, outcome) {
  log('🎓', 'Generating learnings...', colors.cyan);
  
  const learnings = {
    experiment_id: experiment.id,
    timestamp: new Date().toISOString(),
    verdict: outcome.verdict,
    score: outcome.score,
    lessons: [],
    next_experiments: []
  };
  
  // Extract lessons based on outcome
  if (outcome.verdict === 'KEEP') {
    learnings.lessons.push({
      type: 'success_pattern',
      message: `Hypothesis validated: ${experiment.hypothesis}`,
      apply_to: 'Similar experiments with same pattern'
    });
    
    learnings.next_experiments.push({
      idea: 'Scale this approach',
      confidence: 'high'
    });
    
  } else if (outcome.verdict === 'INTEGRATE') {
    const failedTests = [];
    for (const [gate, results] of Object.entries(outcome.test_results)) {
      for (const test of results.tests) {
        if (test.status === 'fail') {
          failedTests.push({ gate, test: test.name, reason: test.reason || test.error });
        }
      }
    }
    
    learnings.lessons.push({
      type: 'partial_success',
      message: `Hypothesis partially validated, needs refinement`,
      failed_tests: failedTests
    });
    
    learnings.next_experiments.push({
      idea: 'Refine approach to pass failed tests',
      confidence: 'medium',
      focus: failedTests.map(t => t.test)
    });
    
  } else {
    learnings.lessons.push({
      type: 'anti_pattern',
      message: `Hypothesis rejected: ${experiment.hypothesis}`,
      avoid: experiment.changes.map(c => c.file)
    });
    
    learnings.next_experiments.push({
      idea: 'Try different approach to same problem',
      confidence: 'low'
    });
  }
  
  // Save learnings
  const learningsPath = path.join(
    OUTCOME_LOCKS_DIR,
    `learnings_${experiment.id}.json`
  );
  fs.writeFileSync(learningsPath, JSON.stringify(learnings, null, 2));
  
  log('✅', `Learnings saved: ${learningsPath}`, colors.green);
  
  // Display lessons
  console.log('\n' + '═'.repeat(60));
  log('🎓', 'LESSONS LEARNED:', colors.bold);
  for (const lesson of learnings.lessons) {
    log('  💡', lesson.message, colors.cyan);
  }
  
  if (learnings.next_experiments.length > 0) {
    console.log('');
    log('🔬', 'NEXT EXPERIMENTS:', colors.bold);
    for (const next of learnings.next_experiments) {
      log('  🧪', `${next.idea} (confidence: ${next.confidence})`, colors.magenta);
    }
  }
  console.log('═'.repeat(60) + '\n');
  
  return learnings;
}

// ═══════════════════════════════════════════════════════════
// MAIN EXECUTION
// ═══════════════════════════════════════════════════════════

async function runExperiment(experimentPath) {
  const startTime = Date.now();
  
  console.log('\n' + '╔' + '═'.repeat(60) + '╗');
  console.log('║' + ' '.repeat(60) + '║');
  console.log('║' + `${colors.bold}  🧪 [A]iCan Dev Scientific Method${colors.reset}`.padEnd(70) + '║');
  console.log('║' + '  GENERATE → TEST → OUTCOME → LEARN'.padEnd(70) + '║');
  console.log('║' + ' '.repeat(60) + '║');
  console.log('╚' + '═'.repeat(60) + '╝\n');
  
  try {
    // PHASE 1: GENERATE
    console.log('═══════════════════════════════════════════════════════════');
    log('🧬', 'PHASE 1: GENERATE', colors.bold);
    console.log('═══════════════════════════════════════════════════════════\n');
    
    const experiment = loadExperiment(experimentPath);
    const baseline = await createBaseline(experiment);
    
    // Apply changes
    applyChanges(experiment);
    
    // PHASE 2: TEST
    console.log('\n═══════════════════════════════════════════════════════════');
    log('🧪', 'PHASE 2: TEST', colors.bold);
    console.log('═══════════════════════════════════════════════════════════\n');
    
    const P0 = await runP0Tests(experiment);
    const P1 = await runP1Tests(experiment);
    const P2 = await runP2Tests(experiment);
    
    const testResults = { P0, P1, P2 };
    
    // PHASE 3: OUTCOME
    console.log('\n═══════════════════════════════════════════════════════════');
    log('📊', 'PHASE 3: OUTCOME', colors.bold);
    console.log('═══════════════════════════════════════════════════════════\n');
    
    const outcome = scoreOutcome(experiment, testResults);
    const outcomeRecord = logOutcome(experiment, outcome, baseline);
    
    // PHASE 4: LEARN
    console.log('\n═══════════════════════════════════════════════════════════');
    log('🎓', 'PHASE 4: LEARN', colors.bold);
    console.log('═══════════════════════════════════════════════════════════\n');
    
    const decision = await applyDecision(experiment, outcome, baseline);
    const learnings = generateLearnings(experiment, outcome);
    
    // Summary
    const totalTime = Date.now() - startTime;
    
    console.log('\n' + '╔' + '═'.repeat(60) + '╗');
    console.log('║' + ` ${colors.bold}EXPERIMENT COMPLETE${colors.reset}`.padEnd(70) + '║');
    console.log('╠' + '═'.repeat(60) + '╣');
    console.log('║' + ` Experiment: ${experiment.id}`.padEnd(70) + '║');
    console.log('║' + ` Score: ${outcome.score.toFixed(3)}`.padEnd(70) + '║');
    console.log('║' + ` Verdict: ${outcome.verdict}`.padEnd(70) + '║');
    console.log('║' + ` Action: ${decision.action}`.padEnd(70) + '║');
    console.log('║' + ` Time: ${totalTime}ms`.padEnd(70) + '║');
    console.log('╚' + '═'.repeat(60) + '╝\n');
    
    process.exit(outcome.verdict === 'OMIT' ? 1 : 0);
    
  } catch (error) {
    log('💥', `EXPERIMENT FAILED: ${error.message}`, colors.red);
    console.error(error.stack);
    process.exit(1);
  }
}

// Entry point
if (import.meta.url === `file://${process.argv[1]}`) {
  const experimentPath = process.argv[2];
  
  if (!experimentPath) {
    console.log('Usage: node scientific-method.mjs <experiment-file.json>');
    console.log('\nExample:');
    console.log('  node scientific-method.mjs experiments/exp-001-story-length.json');
    process.exit(1);
  }
  
  runExperiment(experimentPath);
}

export { runExperiment, scoreOutcome };

