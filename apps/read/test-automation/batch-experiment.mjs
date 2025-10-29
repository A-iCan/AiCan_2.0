#!/usr/bin/env node
/**
 * Batch Experiment Runner
 * 
 * Run multiple experiments in sequence, track outcomes, generate insights.
 * Neural network training approach: run many experiments, keep what works.
 * 
 * Usage: node batch-experiment.mjs [experiment-pattern]
 * 
 * Examples:
 *   node batch-experiment.mjs                    # Run all experiments
 *   node batch-experiment.mjs "exp-00*"          # Run experiments matching pattern
 *   node batch-experiment.mjs --parallel         # Run experiments in parallel (dangerous!)
 */

import fs from 'fs';
import path from 'path';
import { runExperiment } from './scientific-method.mjs';
import { exec } from 'child_process';
import { promisify } from 'util';

const execAsync = promisify(exec);

const EXPERIMENTS_DIR = path.join(process.cwd(), 'experiments');
const OUTCOME_LOCKS_DIR = path.join(process.cwd(), 'outcome_locks');

const colors = {
  reset: '\x1b[0m',
  green: '\x1b[32m',
  red: '\x1b[31m',
  yellow: '\x1b[33m',
  cyan: '\x1b[36m',
  bold: '\x1b[1m'
};

function log(emoji, message, color = colors.reset) {
  console.log(`${color}${emoji} ${message}${colors.reset}`);
}

/**
 * Find experiments matching pattern
 */
function findExperiments(pattern = '*') {
  if (!fs.existsSync(EXPERIMENTS_DIR)) {
    throw new Error(`Experiments directory not found: ${EXPERIMENTS_DIR}`);
  }
  
  const files = fs.readdirSync(EXPERIMENTS_DIR)
    .filter(f => f.endsWith('.json'))
    .filter(f => {
      if (pattern === '*') return true;
      const regex = new RegExp(pattern.replace('*', '.*'));
      return regex.test(f);
    })
    .map(f => path.join(EXPERIMENTS_DIR, f));
  
  return files;
}

/**
 * Run experiments sequentially
 */
async function runSequential(experiments) {
  const results = [];
  
  for (const experimentPath of experiments) {
    const experimentName = path.basename(experimentPath);
    log('🧪', `Running: ${experimentName}`, colors.cyan);
    
    try {
      // Run experiment by spawning process
      const { stdout, stderr } = await execAsync(
        `node test-automation/scientific-method.mjs ${experimentPath}`,
        { cwd: process.cwd(), timeout: 60000 }
      );
      
      // Parse outcome from outcome_locks
      const experimentId = JSON.parse(fs.readFileSync(experimentPath, 'utf8')).id;
      const outcomeFiles = fs.readdirSync(OUTCOME_LOCKS_DIR)
        .filter(f => f.startsWith(`outcome_${experimentId}_`))
        .sort()
        .reverse();
      
      if (outcomeFiles.length > 0) {
        const latestOutcome = JSON.parse(
          fs.readFileSync(path.join(OUTCOME_LOCKS_DIR, outcomeFiles[0]), 'utf8')
        );
        
        results.push({
          experiment: experimentName,
          status: 'success',
          verdict: latestOutcome.outcome,
          score: latestOutcome.score
        });
        
        log('✅', `${experimentName}: ${latestOutcome.outcome} (${latestOutcome.score.toFixed(3)})`, 
          latestOutcome.outcome === 'KEEP' ? colors.green : 
          latestOutcome.outcome === 'INTEGRATE' ? colors.yellow : colors.red);
      } else {
        results.push({
          experiment: experimentName,
          status: 'unknown',
          verdict: 'UNKNOWN',
          score: 0
        });
      }
      
    } catch (error) {
      log('❌', `${experimentName}: FAILED - ${error.message}`, colors.red);
      results.push({
        experiment: experimentName,
        status: 'failed',
        error: error.message
      });
    }
    
    // Small delay between experiments
    await new Promise(resolve => setTimeout(resolve, 1000));
  }
  
  return results;
}

/**
 * Generate batch report
 */
function generateReport(results) {
  console.log('\n' + '╔' + '═'.repeat(60) + '╗');
  console.log('║' + ` ${colors.bold}BATCH EXPERIMENT REPORT${colors.reset}`.padEnd(70) + '║');
  console.log('╠' + '═'.repeat(60) + '╣');
  
  const keep = results.filter(r => r.verdict === 'KEEP');
  const integrate = results.filter(r => r.verdict === 'INTEGRATE');
  const omit = results.filter(r => r.verdict === 'OMIT');
  const failed = results.filter(r => r.status === 'failed');
  
  console.log('║' + ` Total experiments: ${results.length}`.padEnd(70) + '║');
  console.log('║' + ` ${colors.green}KEEP: ${keep.length}${colors.reset}`.padEnd(80) + '║');
  console.log('║' + ` ${colors.yellow}INTEGRATE: ${integrate.length}${colors.reset}`.padEnd(80) + '║');
  console.log('║' + ` ${colors.red}OMIT: ${omit.length}${colors.reset}`.padEnd(80) + '║');
  console.log('║' + ` Failed: ${failed.length}`.padEnd(70) + '║');
  console.log('╠' + '═'.repeat(60) + '╣');
  
  // Success rate
  const successRate = ((keep.length + integrate.length) / results.length * 100).toFixed(1);
  console.log('║' + ` Success rate: ${successRate}%`.padEnd(70) + '║');
  
  // Average score
  const avgScore = results
    .filter(r => r.score)
    .reduce((sum, r) => sum + r.score, 0) / results.length;
  console.log('║' + ` Average score: ${avgScore.toFixed(3)}`.padEnd(70) + '║');
  
  console.log('╚' + '═'.repeat(60) + '╝\n');
  
  // Detailed results
  if (keep.length > 0) {
    log('✅', 'KEEP (Deploy these):', colors.bold);
    keep.forEach(r => {
      log('  •', `${r.experiment} (${r.score.toFixed(3)})`, colors.green);
    });
    console.log('');
  }
  
  if (integrate.length > 0) {
    log('⚠️', 'INTEGRATE (Refine these):', colors.bold);
    integrate.forEach(r => {
      log('  •', `${r.experiment} (${r.score.toFixed(3)})`, colors.yellow);
    });
    console.log('');
  }
  
  if (omit.length > 0) {
    log('❌', 'OMIT (Pruned these):', colors.bold);
    omit.forEach(r => {
      log('  •', `${r.experiment} (${r.score ? r.score.toFixed(3) : 'N/A'})`, colors.red);
    });
    console.log('');
  }
  
  if (failed.length > 0) {
    log('💥', 'FAILED (Errors):', colors.bold);
    failed.forEach(r => {
      log('  •', `${r.experiment}: ${r.error}`, colors.red);
    });
    console.log('');
  }
  
  // Insights
  console.log('═'.repeat(60));
  log('💡', 'INSIGHTS:', colors.bold);
  
  if (keep.length >= integrate.length + omit.length) {
    log('  ✅', 'Strong hypothesis quality - most experiments succeeded!', colors.green);
  } else if (omit.length > keep.length) {
    log('  ⚠️', 'Many experiments failed - revisit hypotheses', colors.yellow);
  }
  
  if (avgScore > 0.80) {
    log('  🎯', `High average score (${avgScore.toFixed(3)}) - excellent experimentation!`, colors.green);
  } else if (avgScore < 0.50) {
    log('  📉', `Low average score (${avgScore.toFixed(3)}) - need better hypotheses`, colors.yellow);
  }
  
  console.log('═'.repeat(60) + '\n');
  
  // Save report
  const report = {
    timestamp: new Date().toISOString(),
    total: results.length,
    keep: keep.length,
    integrate: integrate.length,
    omit: omit.length,
    failed: failed.length,
    success_rate: parseFloat(successRate),
    average_score: avgScore,
    results
  };
  
  const reportPath = path.join(OUTCOME_LOCKS_DIR, `batch_report_${Date.now()}.json`);
  fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
  log('📁', `Report saved: ${reportPath}`, colors.cyan);
}

/**
 * Main execution
 */
async function main() {
  const args = process.argv.slice(2);
  const pattern = args[0] && !args[0].startsWith('--') ? args[0] : '*';
  
  console.log('\n' + '╔' + '═'.repeat(60) + '╗');
  console.log('║' + ' '.repeat(60) + '║');
  console.log('║' + `${colors.bold}  🧬 Batch Experiment Runner${colors.reset}`.padEnd(70) + '║');
  console.log('║' + '  Neural Network Training for Code'.padEnd(70) + '║');
  console.log('║' + ' '.repeat(60) + '║');
  console.log('╚' + '═'.repeat(60) + '╝\n');
  
  try {
    const experiments = findExperiments(pattern);
    
    if (experiments.length === 0) {
      log('⚠️', `No experiments found matching: ${pattern}`, colors.yellow);
      log('💡', `Create experiments in: ${EXPERIMENTS_DIR}`, colors.cyan);
      process.exit(0);
    }
    
    log('📋', `Found ${experiments.length} experiments`, colors.cyan);
    experiments.forEach(exp => {
      log('  •', path.basename(exp), colors.cyan);
    });
    console.log('');
    
    log('🚀', 'Running experiments...', colors.bold);
    console.log('');
    
    const results = await runSequential(experiments);
    
    generateReport(results);
    
    // Exit code: 0 if any KEEPs, 1 if all failed/omitted
    const hasSuccess = results.some(r => r.verdict === 'KEEP' || r.verdict === 'INTEGRATE');
    process.exit(hasSuccess ? 0 : 1);
    
  } catch (error) {
    log('💥', `Batch run failed: ${error.message}`, colors.red);
    console.error(error.stack);
    process.exit(1);
  }
}

main();

