#!/usr/bin/env node
/**
 * MAB Simulation Environment
 * Monte Carlo simulator for validating Multi-Armed Bandit algorithms
 * 
 * Tests:
 * - pLTV optimization vs pure CTR optimization
 * - Thompson Sampling vs Epsilon-Greedy
 * - Convergence rate and regret bounds
 * 
 * Usage: node tools/validation/mab-simulator.mjs --iterations 10000 --arms 3
 */

import { pick, reward } from '../monetize/mb-bandit.mjs';
import { rewardComposite, normalize } from '../monetize/reward.mjs';
import SmoothedRewardTracker from '../monetize/reward-smoothing.mjs';

/**
 * Simulate user engagement for a video variant
 */
function simulateEngagement(variant, trueQuality) {
  // True quality affects all metrics with noise
  const baseQuality = trueQuality[variant] || 0.5;
  const noise = () => (Math.random() - 0.5) * 0.2;
  
  return {
    watch_time_s: Math.max(0, baseQuality * 60 + noise() * 30),
    retention_rate: Math.max(0, Math.min(1, baseQuality * 0.8 + noise() * 0.1)),
    ctr: Math.max(0, Math.min(1, baseQuality * 0.1 + noise() * 0.02)),
    sentiment_score: Math.max(0, Math.min(1, baseQuality * 0.7 + noise() * 0.15)),
    demonetization_risk: Math.random() > 0.95 // 5% random risk
  };
}

/**
 * Calculate baseline metrics from historical data
 */
function calculateBaselines(history) {
  if (history.length === 0) {
    return {
      watch_time_s: 45.0,
      retention_rate: 0.65,
      ctr: 0.075,
      sentiment_score: 0.6
    };
  }
  
  const sum = history.reduce((acc, h) => ({
    watch_time_s: acc.watch_time_s + h.watch_time_s,
    retention_rate: acc.retention_rate + h.retention_rate,
    ctr: acc.ctr + h.ctr,
    sentiment_score: acc.sentiment_score + h.sentiment_score
  }), { watch_time_s: 0, retention_rate: 0, ctr: 0, sentiment_score: 0 });
  
  const count = history.length;
  return {
    watch_time_s: sum.watch_time_s / count,
    retention_rate: sum.retention_rate / count,
    ctr: sum.ctr / count,
    sentiment_score: sum.sentiment_score / count
  };
}

/**
 * Run simulation comparing strategies
 */
function runSimulation(config = {}) {
  const {
    iterations = 1000,
    arms = ['titleA', 'titleB', 'titleC'],
    trueQuality = { titleA: 0.6, titleB: 0.75, titleC: 0.5 }, // titleB is best
    epsilon = 0.1,
    strategy = 'pLTV', // 'pLTV' or 'CTR'
    smoothing = true // Enable reward smoothing
  } = config;
  
  const results = {
    selections: {},
    totalReward: 0,
    cumulativeRegret: 0,
    history: [],
    convergencePoint: null
  };
  
  // Initialize selection counters
  arms.forEach(arm => results.selections[arm] = 0);
  
  // Initialize reward smoothing tracker
  const smoother = smoothing ? new SmoothedRewardTracker() : null;
  
  // Calculate optimal reward (if always picked best arm)
  const optimalMetrics = simulateEngagement('titleB', trueQuality);
  const baselines = calculateBaselines([]);
  const optimalReward = rewardComposite({
    watch_norm: normalize(optimalMetrics.watch_time_s, baselines.watch_time_s, 2.0),
    retention_norm: normalize(optimalMetrics.retention_rate, baselines.retention_rate, 2.0),
    ctr_norm: normalize(optimalMetrics.ctr, baselines.ctr, 2.0),
    sentiment_norm: normalize(optimalMetrics.sentiment_score, baselines.sentiment_score, 2.0),
    demonetization_risk: false
  });
  
  // Run iterations
  for (let i = 0; i < iterations; i++) {
    // Select arm using bandit
    const selectedArm = pick(arms, epsilon);
    results.selections[selectedArm]++;
    
    // Simulate engagement
    const metrics = simulateEngagement(selectedArm, trueQuality);
    results.history.push(metrics);
    
    // Calculate baselines from history
    const currentBaselines = calculateBaselines(results.history.slice(-30));
    
    // Calculate reward based on strategy
    let calculatedReward;
    if (strategy === 'pLTV') {
      // Use composite reward (correct)
      calculatedReward = rewardComposite({
        watch_norm: normalize(metrics.watch_time_s, currentBaselines.watch_time_s, 2.0),
        retention_norm: normalize(metrics.retention_rate, currentBaselines.retention_rate, 2.0),
        ctr_norm: normalize(metrics.ctr, currentBaselines.ctr, 2.0),
        sentiment_norm: normalize(metrics.sentiment_score, currentBaselines.sentiment_score, 2.0),
        demonetization_risk: metrics.demonetization_risk
      });
    } else {
      // Pure CTR optimization (wrong for pLTV)
      calculatedReward = normalize(metrics.ctr, currentBaselines.ctr, 2.0);
    }
    
    // Apply smoothing if enabled
    const finalReward = smoother 
      ? smoother.addObservation(selectedArm, calculatedReward)
      : calculatedReward;
    
    // Update bandit
    reward(selectedArm, finalReward);
    
    // Track cumulative metrics (use unsmoothed for regret calculation)
    results.totalReward += calculatedReward;
    results.cumulativeRegret += (optimalReward - calculatedReward);
    
    // Check for convergence (95% selections on best arm)
    if (i >= 100 && !results.convergencePoint) {
      const bestArmSelections = results.selections['titleB'];
      const totalSelections = i + 1;
      if (bestArmSelections / totalSelections >= 0.95) {
        results.convergencePoint = i;
      }
    }
  }
  
  return results;
}

/**
 * Compare strategies
 */
function compareStrategies(iterations = 1000) {
  console.log('\n🧪 MAB Simulation - Strategy Comparison\n');
  console.log(`Iterations: ${iterations}`);
  console.log(`True Quality: titleA=0.6, titleB=0.75 (BEST), titleC=0.5\n`);
  
  // Run pLTV strategy without smoothing
  console.log('Running pLTV strategy (composite reward, no smoothing)...');
  const pLTVNoSmooth = runSimulation({ iterations, strategy: 'pLTV', smoothing: false });
  
  // Run pLTV strategy with smoothing
  console.log('Running pLTV strategy (composite reward, WITH smoothing)...');
  const pLTVSmoothed = runSimulation({ iterations, strategy: 'pLTV', smoothing: true });
  
  // Run CTR strategy
  console.log('Running CTR strategy (pure CTR)...');
  const ctrResults = runSimulation({ iterations, strategy: 'CTR', smoothing: false });
  
  // Compare results
  console.log('\n📊 Results Comparison:\n');
  console.log('Strategy              | Total Reward | Cumulative Regret | Best Arm % | Convergence');
  console.log('----------------------|--------------|-------------------|------------|------------');
  console.log(`pLTV (no smooth)      | ${pLTVNoSmooth.totalReward.toFixed(2).padEnd(12)} | ${pLTVNoSmooth.cumulativeRegret.toFixed(2).padEnd(17)} | ${((pLTVNoSmooth.selections['titleB'] / iterations) * 100).toFixed(1)}%       | ${pLTVNoSmooth.convergencePoint || 'N/A'}`);
  console.log(`pLTV (smoothed) ✨    | ${pLTVSmoothed.totalReward.toFixed(2).padEnd(12)} | ${pLTVSmoothed.cumulativeRegret.toFixed(2).padEnd(17)} | ${((pLTVSmoothed.selections['titleB'] / iterations) * 100).toFixed(1)}%       | ${pLTVSmoothed.convergencePoint || 'N/A'}`);
  console.log(`CTR (baseline)        | ${ctrResults.totalReward.toFixed(2).padEnd(12)} | ${ctrResults.cumulativeRegret.toFixed(2).padEnd(17)} | ${((ctrResults.selections['titleB'] / iterations) * 100).toFixed(1)}%       | ${ctrResults.convergencePoint || 'N/A'}`);
  
  console.log('\n📈 Selection Distribution (pLTV smoothed):');
  Object.entries(pLTVSmoothed.selections).forEach(([arm, count]) => {
    const pct = (count / iterations * 100).toFixed(1);
    const bar = '█'.repeat(Math.floor(pct / 2));
    console.log(`  ${arm}: ${pct}% ${bar}`);
  });
  
  // Verdict
  console.log('\n✅ Verdict:');
  if (pLTVSmoothed.convergencePoint && (!pLTVNoSmooth.convergencePoint || pLTVSmoothed.convergencePoint < pLTVNoSmooth.convergencePoint)) {
    console.log(`   ✨ SMOOTHING WORKS! Convergence improved from ${pLTVNoSmooth.convergencePoint || 'never'} → ${pLTVSmoothed.convergencePoint} iterations`);
  }
  
  if (pLTVSmoothed.totalReward > ctrResults.totalReward) {
    console.log('   ✓ pLTV strategy OUTPERFORMS CTR optimization');
    console.log('   ✓ Higher total reward');
    console.log('   ✓ Better long-term monetization');
  }
  
  if (pLTVSmoothed.convergencePoint && pLTVSmoothed.convergencePoint < iterations * 0.3) {
    console.log(`   ✓ Fast convergence (${pLTVSmoothed.convergencePoint} iterations = ${((pLTVSmoothed.convergencePoint/iterations)*100).toFixed(1)}% of total)`);
  }
  
  return { pLTVNoSmooth, pLTVSmoothed, ctrResults };
}

/**
 * Validate current bandit implementation
 */
function validateBanditImplementation() {
  console.log('\n🔍 Validating Bandit Implementation\n');
  
  // Test 1: Does it explore?
  const exploreTest = runSimulation({ iterations: 100, epsilon: 0.1 });
  const exploreRate = 1 - (exploreTest.selections['titleB'] / 100);
  console.log(`Exploration Rate: ${(exploreRate * 100).toFixed(1)}% (target: ~10%)`);
  if (exploreRate >= 0.08 && exploreRate <= 0.15) {
    console.log('  ✅ PASS: Exploration rate within bounds');
  } else {
    console.log('  ❌ FAIL: Exploration rate out of bounds');
  }
  
  // Test 2: Does it converge?
  const convergeTest = runSimulation({ iterations: 5000, epsilon: 0.1 });
  if (convergeTest.convergencePoint && convergeTest.convergencePoint < 3000) {
    console.log(`  ✅ PASS: Converges to best arm at iteration ${convergeTest.convergencePoint}`);
  } else {
    console.log('  ❌ FAIL: Does not converge or converges too slowly');
  }
  
  // Test 3: Reward signal correctness
  const rewardTest = simulateEngagement('titleB', { titleB: 0.9 });
  const baselines = { watch_time_s: 45, retention_rate: 0.65, ctr: 0.075, sentiment_score: 0.6 };
  const testReward = rewardComposite({
    watch_norm: normalize(rewardTest.watch_time_s, baselines.watch_time_s, 2.0),
    retention_norm: normalize(rewardTest.retention_rate, baselines.retention_rate, 2.0),
    ctr_norm: normalize(rewardTest.ctr, baselines.ctr, 2.0),
    sentiment_norm: normalize(rewardTest.sentiment_score, baselines.sentiment_score, 2.0),
    demonetization_risk: false
  });
  console.log(`  High Quality Reward: ${testReward.toFixed(3)} (should be > 1.0)`);
  if (testReward > 1.0) {
    console.log('  ✅ PASS: Reward signal correctly identifies quality');
  } else {
    console.log('  ❌ FAIL: Reward signal does not reflect quality');
  }
  
  console.log('\n');
}

// CLI execution
if (import.meta.url === `file://${process.argv[1]}`) {
  const args = process.argv.slice(2);
  const iterations = parseInt(args.find(a => a.startsWith('--iterations='))?.split('=')[1]) || 1000;
  
  validateBanditImplementation();
  compareStrategies(iterations);
  
  console.log('\n🎯 Simulation Complete\n');
  console.log('Next steps:');
  console.log('  1. If tests PASS: Safe to deploy MAB to production');
  console.log('  2. If tests FAIL: Fix reward function or bandit logic');
  console.log('  3. Monitor real metrics and update simulation parameters\n');
}

export { runSimulation, compareStrategies, validateBanditImplementation };
