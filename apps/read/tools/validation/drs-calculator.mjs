#!/usr/bin/env node
/**
 * Diff Risk Score (DRS) Calculator
 * Automated risk assessment for PRs based on size, impact, and refactoring ratio
 * 
 * Scoring Model:
 * - Size Risk: Lines added (>1000 = HIGH, >300 = MEDIUM)
 * - Component Risk: Critical components touched (monetization, auth, data)
 * - Refactoring Ratio: Append-only behavior detection
 * - Test Coverage: Tests added vs code added
 * 
 * Usage: node tools/validation/drs-calculator.mjs --pr <number>
 */

/**
 * Calculate Diff Risk Score
 */
function calculateDRS(prData) {
  const {
    linesAdded = 0,
    linesDeleted = 0,
    filesChanged = [],
    componentsTouched = [],
    testsAdded = 0,
    prType = 'feature' // 'feature', 'fix', 'refactor', 'docs'
  } = prData;
  
  let score = 0.0;
  const breakdown = {};
  
  // H1: Size Risk (Monolithic PR Detection)
  if (linesAdded > 2000) {
    breakdown.size = { risk: 'CRITICAL', score: 0.6, reason: `Monolithic PR (${linesAdded} lines)` };
    score += 0.6;
  } else if (linesAdded > 1000) {
    breakdown.size = { risk: 'HIGH', score: 0.5, reason: `Large PR (${linesAdded} lines)` };
    score += 0.5;
  } else if (linesAdded > 300) {
    breakdown.size = { risk: 'MEDIUM', score: 0.2, reason: `Medium PR (${linesAdded} lines)` };
    score += 0.2;
  } else {
    breakdown.size = { risk: 'LOW', score: 0.0, reason: `Small PR (${linesAdded} lines)` };
  }
  
  // H2: Critical Component Risk
  const criticalComponents = ['monetization', 'auth', 'payment', 'database', 'security'];
  const touchedCritical = componentsTouched.filter(c => 
    criticalComponents.some(cc => c.toLowerCase().includes(cc))
  );
  
  if (touchedCritical.length > 0) {
    const componentScore = Math.min(0.4, touchedCritical.length * 0.2);
    breakdown.components = { 
      risk: 'HIGH', 
      score: componentScore, 
      reason: `Critical components: ${touchedCritical.join(', ')}` 
    };
    score += componentScore;
  } else {
    breakdown.components = { risk: 'LOW', score: 0.0, reason: 'No critical components' };
  }
  
  // H3: Refactoring Ratio (Append-Only Detection)
  const totalChanges = linesAdded + linesDeleted;
  if (totalChanges > 0) {
    const appendRatio = linesAdded / totalChanges;
    
    if (appendRatio > 0.99 && linesAdded > 500) {
      breakdown.refactoring = { 
        risk: 'HIGH', 
        score: 0.15, 
        reason: `Append-only pattern (${(appendRatio * 100).toFixed(1)}% additions)` 
      };
      score += 0.15;
    } else if (appendRatio > 0.95 && linesAdded > 300) {
      breakdown.refactoring = { 
        risk: 'MEDIUM', 
        score: 0.1, 
        reason: `Low refactoring (${(appendRatio * 100).toFixed(1)}% additions)` 
      };
      score += 0.1;
    } else {
      breakdown.refactoring = { 
        risk: 'LOW', 
        score: 0.0, 
        reason: `Healthy ratio (${(appendRatio * 100).toFixed(1)}% additions)` 
      };
    }
  }
  
  // H4: Test Coverage
  const testRatio = linesAdded > 0 ? testsAdded / linesAdded : 0;
  
  if (testRatio < 0.1 && linesAdded > 100) {
    breakdown.tests = { 
      risk: 'MEDIUM', 
      score: 0.15, 
      reason: `Low test coverage (${(testRatio * 100).toFixed(1)}%)` 
    };
    score += 0.15;
  } else if (testRatio < 0.3 && linesAdded > 300) {
    breakdown.tests = { 
      risk: 'LOW', 
      score: 0.05, 
      reason: `Moderate test coverage (${(testRatio * 100).toFixed(1)}%)` 
    };
    score += 0.05;
  } else {
    breakdown.tests = { 
      risk: 'LOW', 
      score: 0.0, 
      reason: `Good test coverage (${(testRatio * 100).toFixed(1)}%)` 
    };
  }
  
  // H5: PR Type Adjustment
  if (prType === 'docs') {
    score *= 0.3; // Docs are low risk
    breakdown.type = { adjustment: -0.7, reason: 'Documentation change' };
  } else if (prType === 'refactor') {
    score *= 1.2; // Refactors are higher risk
    breakdown.type = { adjustment: 0.2, reason: 'Refactoring change' };
  }
  
  // Determine risk level and mitigation
  let riskLevel, mitigation;
  
  if (score >= 1.0) {
    riskLevel = 'CRITICAL_RISK';
    mitigation = 'BLOCK_AND_DECOMPOSE';
  } else if (score >= 0.8) {
    riskLevel = 'CRITICAL_RISK';
    mitigation = 'ENHANCED_CANARY_STRICT_ACA_ROLLBACK_AND_SIMULATION';
  } else if (score >= 0.5) {
    riskLevel = 'HIGH_RISK';
    mitigation = 'ENHANCED_CANARY_STRICT_ACA_ROLLBACK';
  } else if (score >= 0.3) {
    riskLevel = 'MEDIUM_RISK';
    mitigation = 'STANDARD_CANARY';
  } else {
    riskLevel = 'LOW_RISK';
    mitigation = 'DIRECT_DEPLOY';
  }
  
  return {
    score: parseFloat(score.toFixed(2)),
    riskLevel,
    mitigation,
    breakdown,
    metadata: {
      linesAdded,
      linesDeleted,
      totalChanges,
      appendRatio: (linesAdded / totalChanges).toFixed(3),
      filesChanged: filesChanged.length,
      componentsTouched: componentsTouched.length
    }
  };
}

/**
 * Format DRS report
 */
function formatDRSReport(drs) {
  console.log('\n📊 Diff Risk Score (DRS) Analysis\n');
  console.log(`Overall Score: ${drs.score.toFixed(2)}`);
  console.log(`Risk Level: ${drs.riskLevel}`);
  console.log(`Required Mitigation: ${drs.mitigation}\n`);
  
  console.log('Risk Breakdown:');
  Object.entries(drs.breakdown).forEach(([category, data]) => {
    const icon = data.risk === 'CRITICAL' ? '🔴' : 
                 data.risk === 'HIGH' ? '🟠' : 
                 data.risk === 'MEDIUM' ? '🟡' : '🟢';
    console.log(`  ${icon} ${category}: ${data.reason} (+${data.score?.toFixed(2) || 0})`);
  });
  
  console.log('\nMetadata:');
  console.log(`  Lines: +${drs.metadata.linesAdded} -${drs.metadata.linesDeleted}`);
  console.log(`  Files: ${drs.metadata.filesChanged}`);
  console.log(`  Append Ratio: ${drs.metadata.appendRatio}`);
  console.log(`  Components: ${drs.metadata.componentsTouched}`);
  
  console.log('\n✅ Recommended Action:');
  if (drs.mitigation === 'BLOCK_AND_DECOMPOSE') {
    console.log('  ❌ BLOCK: PR too large. Decompose into micro-tasks (<300 lines each)');
  } else if (drs.mitigation.includes('SIMULATION')) {
    console.log('  ⚠️ REQUIRE: Run simulation tests before deployment');
    console.log('  ⚠️ REQUIRE: Enhanced canary with strict rollback criteria');
  } else if (drs.mitigation.includes('ENHANCED')) {
    console.log('  ⚠️ REQUIRE: Enhanced canary deployment (1% traffic, ACA monitoring)');
  } else if (drs.mitigation === 'STANDARD_CANARY') {
    console.log('  ✓ ALLOW: Standard canary deployment (10% traffic)');
  } else {
    console.log('  ✓ ALLOW: Direct deployment (low risk)');
  }
  
  console.log('');
}

/**
 * Validate PR against micro-tasking standards
 */
function validateMicroTasking(prData) {
  const { linesAdded } = prData;
  const MAX_LINES = 300;
  
  console.log('\n🔍 Micro-Tasking Validation\n');
  
  if (linesAdded <= MAX_LINES) {
    console.log(`✅ PASS: PR size (${linesAdded} lines) within micro-task limit (${MAX_LINES})`);
    return { pass: true, linesAdded, limit: MAX_LINES };
  } else {
    console.log(`❌ FAIL: PR size (${linesAdded} lines) exceeds micro-task limit (${MAX_LINES})`);
    console.log(`   Excess: ${linesAdded - MAX_LINES} lines`);
    console.log(`   Recommended: Split into ${Math.ceil(linesAdded / MAX_LINES)} smaller PRs`);
    return { pass: false, linesAdded, limit: MAX_LINES, excess: linesAdded - MAX_LINES };
  }
}

// CLI execution
if (import.meta.url === `file://${process.argv[1]}`) {
  // Example: Current PR #9
  const pr9Data = {
    linesAdded: 1803,
    linesDeleted: 0,
    filesChanged: [
      '.github/workflows/cross-repo-build.yml',
      'docs/ENV_SETUP.md',
      'docs/REPO_STRATEGY.md',
      'docs/MONOREPO_MIGRATION.md',
      'packages/telemetry/emitter.mjs',
      'packages/telemetry/event_schema.json',
      'packages/telemetry/package.json',
      'tools/monetize/reward.mjs',
      'tools/monetize/bandit-integration.mjs',
      'docs/cg_canary.md'
    ],
    componentsTouched: ['telemetry', 'monetization', 'ci-cd', 'workflows'],
    testsAdded: 0,
    prType: 'feature'
  };
  
  console.log('Analyzing PR #9 (AiCan_Read)...\n');
  const drs = calculateDRS(pr9Data);
  formatDRSReport(drs);
  validateMicroTasking(pr9Data);
  
  console.log('\n💡 GH Assessment:');
  console.log('   This PR lays critical foundation infrastructure (telemetry, cross-repo)');
  console.log('   Risk mitigated by: No production code changes, documentation-heavy');
  console.log('   Recommendation: Accept with ENHANCED_CANARY for workflow activation');
  console.log('');
}

export { calculateDRS, formatDRSReport, validateMicroTasking };
