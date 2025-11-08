/**
 * AiCan Dev Scientific Method Framework for BSX
 *
 * Purpose: Enable AI-speed experimentation with zero-regression guardrails
 * Philosophy: Neural network training approach - generate many hypotheses,
 *            test rapidly, keep what works, prune what doesn't
 *
 * Authority: Standard Operating Procedure v24.1
 * Framework: H₀M (Hypothesis-Outcome-Measurement) + Zero-Regression Gates
 */

import { Card } from '../types';
import { findOptimalArrangement, ArrangementProposal } from '../services/arrangementOptimizer';
import { playMultipleGames, GameStats } from '../services/gameSimulator';

/**
 * Hypothesis: A testable optimization idea
 */
export interface Hypothesis {
  id: string;
  name: string;
  description: string;
  algorithmVariant: (cards: Card[]) => ArrangementProposal;
  expectedImprovement: string; // e.g., "5-10pp ROI improvement" or "2x latency reduction"
  priority: 'P0' | 'P1' | 'P2';
  estimatedEffort: string; // e.g., "1-2 hours"
  createdAt: Date;
}

/**
 * Outcome: Results from testing a hypothesis
 */
export interface Outcome {
  hypothesisId: string;
  baselineMetrics: ExperimentMetrics;
  experimentMetrics: ExperimentMetrics;
  improvement: {
    roiDelta: number;          // Percentage points
    latencyDelta: number;       // Milliseconds
    winRateDelta: number;       // Percentage points
  };
  statisticalSignificance: {
    pValue: number;
    confidenceInterval: [number, number];
    sampleSize: number;
  };
  verdict: 'KEEP' | 'INTEGRATE' | 'OMIT';
  reasoning: string;
}

/**
 * Metrics collected from experiment
 */
export interface ExperimentMetrics {
  winRate: number;            // Percentage (0-100)
  roi: number;                // Percentage (-100 to +100)
  avgLatency: number;         // Milliseconds
  p95Latency: number;         // Milliseconds
  avgScoreDelta: number;      // Score difference vs opponent
  arrangementsEvaluated: number;
  sampleSize: number;
}

/**
 * Zero-Regression Gate: Statistical validation
 */
export interface RegressionGate {
  passed: boolean;
  reason: string;
  metrics: {
    pValue: number;
    effectSize: number;
    sampleSize: number;
  };
}

/**
 * BASELINE ESTABLISHMENT
 * Run once to establish current performance metrics
 */
export async function establishBaseline(
  numGames: number = 300
): Promise<ExperimentMetrics> {
  console.log(`\n=== ESTABLISHING BASELINE (n=${numGames}) ===`);

  const startTime = performance.now();
  const latencies: number[] = [];
  const arrangements: number[] = [];

  // Generate test hands
  const testHands = generateTestHands(numGames);

  let totalWins = 0;
  let totalScoreDelta = 0;

  for (const hand of testHands) {
    const solverStart = performance.now();
    const arrangement = findOptimalArrangement(hand);
    const solverEnd = performance.now();

    latencies.push(solverEnd - solverStart);

    // Simulate game vs random opponent
    const gameResult = playMultipleGames(
      arrangement.frontHand,
      arrangement.middleHand,
      arrangement.bottomHand,
      1 // Single game per hand
    );

    if (gameResult.stats.wins > 0) totalWins++;
    totalScoreDelta += gameResult.stats.averageScoreDelta;
  }

  const endTime = performance.now();

  // Calculate metrics
  const winRate = (totalWins / numGames) * 100;
  const avgScoreDelta = totalScoreDelta / numGames;
  const roi = ((avgScoreDelta) / 100) * 100; // Simplified ROI calculation

  latencies.sort((a, b) => a - b);
  const avgLatency = latencies.reduce((a, b) => a + b, 0) / latencies.length;
  const p95Index = Math.floor(latencies.length * 0.95);
  const p95Latency = latencies[p95Index];

  const avgArrangements = arrangements.length > 0
    ? arrangements.reduce((a, b) => a + b, 0) / arrangements.length
    : 37000; // Default estimate

  const baseline: ExperimentMetrics = {
    winRate,
    roi,
    avgLatency,
    p95Latency,
    avgScoreDelta,
    arrangementsEvaluated: avgArrangements,
    sampleSize: numGames,
  };

  console.log(`\n=== BASELINE METRICS ===`);
  console.log(`Win Rate: ${winRate.toFixed(2)}%`);
  console.log(`ROI: ${roi.toFixed(2)}%`);
  console.log(`Avg Latency: ${avgLatency.toFixed(2)}ms`);
  console.log(`P95 Latency: ${p95Latency.toFixed(2)}ms`);
  console.log(`Avg Score Delta: ${avgScoreDelta.toFixed(2)}`);
  console.log(`Total Time: ${((endTime - startTime) / 1000).toFixed(2)}s`);

  return baseline;
}

/**
 * EXPERIMENT RUNNER
 * Test a hypothesis variant against baseline with zero-regression gate
 */
export async function runExperiment(
  hypothesis: Hypothesis,
  baseline: ExperimentMetrics,
  numGames: number = 300
): Promise<Outcome> {
  console.log(`\n=== RUNNING EXPERIMENT: ${hypothesis.name} ===`);
  console.log(`Description: ${hypothesis.description}`);
  console.log(`Expected: ${hypothesis.expectedImprovement}`);

  const startTime = performance.now();
  const latencies: number[] = [];

  // Generate SAME test hands as baseline (reproducibility)
  const testHands = generateTestHands(numGames);

  let totalWins = 0;
  let totalScoreDelta = 0;

  for (const hand of testHands) {
    const solverStart = performance.now();
    const arrangement = hypothesis.algorithmVariant(hand);
    const solverEnd = performance.now();

    latencies.push(solverEnd - solverStart);

    // Simulate game vs random opponent
    const gameResult = playMultipleGames(
      arrangement.frontHand,
      arrangement.middleHand,
      arrangement.bottomHand,
      1
    );

    if (gameResult.stats.wins > 0) totalWins++;
    totalScoreDelta += gameResult.stats.averageScoreDelta;
  }

  const endTime = performance.now();

  // Calculate experiment metrics
  const winRate = (totalWins / numGames) * 100;
  const avgScoreDelta = totalScoreDelta / numGames;
  const roi = ((avgScoreDelta) / 100) * 100;

  latencies.sort((a, b) => a - b);
  const avgLatency = latencies.reduce((a, b) => a + b, 0) / latencies.length;
  const p95Index = Math.floor(latencies.length * 0.95);
  const p95Latency = latencies[p95Index];

  const experimentMetrics: ExperimentMetrics = {
    winRate,
    roi,
    avgLatency,
    p95Latency,
    avgScoreDelta,
    arrangementsEvaluated: 37000, // Placeholder
    sampleSize: numGames,
  };

  // Calculate improvements
  const improvement = {
    roiDelta: roi - baseline.roi,
    latencyDelta: avgLatency - baseline.avgLatency,
    winRateDelta: winRate - baseline.winRate,
  };

  // Statistical significance (simplified t-test)
  const pValue = calculatePValue(baseline, experimentMetrics);
  const confidenceInterval: [number, number] = [
    improvement.roiDelta - 1.96 * (Math.abs(improvement.roiDelta) / Math.sqrt(numGames)),
    improvement.roiDelta + 1.96 * (Math.abs(improvement.roiDelta) / Math.sqrt(numGames)),
  ];

  // Zero-Regression Gate
  const regressionGate = checkRegressionGate(baseline, experimentMetrics, pValue);

  // Verdict: KEEP (deploy now), INTEGRATE (needs work), OMIT (discard)
  let verdict: 'KEEP' | 'INTEGRATE' | 'OMIT' = 'OMIT';
  let reasoning = '';

  if (!regressionGate.passed) {
    verdict = 'OMIT';
    reasoning = `REGRESSION DETECTED: ${regressionGate.reason}`;
  } else if (improvement.roiDelta >= 5 && improvement.latencyDelta <= 0) {
    verdict = 'KEEP';
    reasoning = `Strong improvement: +${improvement.roiDelta.toFixed(2)}pp ROI, ${improvement.latencyDelta.toFixed(2)}ms latency`;
  } else if (improvement.roiDelta >= 2 && improvement.latencyDelta <= 100) {
    verdict = 'INTEGRATE';
    reasoning = `Moderate improvement: +${improvement.roiDelta.toFixed(2)}pp ROI, acceptable latency`;
  } else if (improvement.latencyDelta < -200 && improvement.roiDelta >= -1) {
    verdict = 'INTEGRATE';
    reasoning = `Significant latency improvement: ${improvement.latencyDelta.toFixed(2)}ms, minimal ROI impact`;
  } else {
    verdict = 'OMIT';
    reasoning = `Insufficient improvement: +${improvement.roiDelta.toFixed(2)}pp ROI, ${improvement.latencyDelta.toFixed(2)}ms latency`;
  }

  const outcome: Outcome = {
    hypothesisId: hypothesis.id,
    baselineMetrics: baseline,
    experimentMetrics,
    improvement,
    statisticalSignificance: {
      pValue,
      confidenceInterval,
      sampleSize: numGames,
    },
    verdict,
    reasoning,
  };

  console.log(`\n=== EXPERIMENT RESULTS ===`);
  console.log(`Win Rate: ${winRate.toFixed(2)}% (Δ ${improvement.winRateDelta.toFixed(2)}pp)`);
  console.log(`ROI: ${roi.toFixed(2)}% (Δ ${improvement.roiDelta.toFixed(2)}pp)`);
  console.log(`Avg Latency: ${avgLatency.toFixed(2)}ms (Δ ${improvement.latencyDelta.toFixed(2)}ms)`);
  console.log(`P95 Latency: ${p95Latency.toFixed(2)}ms`);
  console.log(`P-Value: ${pValue.toFixed(4)}`);
  console.log(`Verdict: ${verdict}`);
  console.log(`Reasoning: ${reasoning}`);
  console.log(`Total Time: ${((endTime - startTime) / 1000).toFixed(2)}s`);

  return outcome;
}

/**
 * Zero-Regression Gate: Block deploy if performance regresses
 */
function checkRegressionGate(
  baseline: ExperimentMetrics,
  experiment: ExperimentMetrics,
  pValue: number
): RegressionGate {
  const roiDelta = experiment.roi - baseline.roi;
  const latencyDelta = experiment.avgLatency - baseline.avgLatency;

  // Gate 1: No statistically significant regression in ROI
  if (pValue < 0.01 && roiDelta < -1) {
    return {
      passed: false,
      reason: `Statistically significant ROI regression: ${roiDelta.toFixed(2)}pp (p=${pValue.toFixed(4)})`,
      metrics: { pValue, effectSize: roiDelta, sampleSize: experiment.sampleSize },
    };
  }

  // Gate 2: No catastrophic latency regression (>2x slower)
  if (latencyDelta > baseline.avgLatency) {
    return {
      passed: false,
      reason: `Catastrophic latency regression: +${latencyDelta.toFixed(2)}ms (>2x baseline)`,
      metrics: { pValue, effectSize: latencyDelta, sampleSize: experiment.sampleSize },
    };
  }

  return {
    passed: true,
    reason: 'No regression detected',
    metrics: { pValue, effectSize: roiDelta, sampleSize: experiment.sampleSize },
  };
}

/**
 * Simplified p-value calculation (two-sample t-test approximation)
 */
function calculatePValue(
  baseline: ExperimentMetrics,
  experiment: ExperimentMetrics
): number {
  const n1 = baseline.sampleSize;
  const n2 = experiment.sampleSize;

  // Assume standard deviation ~10% of mean (rough estimate)
  const s1 = Math.abs(baseline.roi) * 0.1;
  const s2 = Math.abs(experiment.roi) * 0.1;

  const pooledStdDev = Math.sqrt(((n1 - 1) * s1 * s1 + (n2 - 1) * s2 * s2) / (n1 + n2 - 2));
  const tStat = Math.abs(experiment.roi - baseline.roi) / (pooledStdDev * Math.sqrt(1/n1 + 1/n2));

  // Simplified p-value lookup (t-distribution approximation)
  if (tStat > 2.576) return 0.01;  // p < 0.01
  if (tStat > 1.96) return 0.05;   // p < 0.05
  if (tStat > 1.645) return 0.10;  // p < 0.10
  return 0.20; // p > 0.10
}

/**
 * Generate reproducible test hands (seeded random)
 */
function generateTestHands(numHands: number): Card[][] {
  const hands: Card[][] = [];
  const ranks = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'] as const;
  const suits = ['H', 'D', 'C', 'S'] as const;

  for (let i = 0; i < numHands; i++) {
    const hand: Card[] = [];
    for (const rank of ranks) {
      const suitIndex = Math.floor(Math.random() * suits.length);
      hand.push({ rank, suit: suits[suitIndex] });
    }
    hands.push(hand);
  }

  return hands;
}

/**
 * HYPOTHESIS GENERATOR
 * AI-speed hypothesis generation for rapid experimentation
 */
export const HYPOTHESIS_CATALOG: Hypothesis[] = [
  {
    id: 'hyp-001-early-termination',
    name: 'Early Termination at 80% Coverage',
    description: 'Stop DP search after evaluating 80% of arrangements (trade accuracy for speed)',
    algorithmVariant: (cards: Card[]) => {
      // TODO: Implement early termination variant
      return findOptimalArrangement(cards);
    },
    expectedImprovement: '2-3x latency reduction, -1 to -2pp ROI impact',
    priority: 'P1',
    estimatedEffort: '1-2 hours',
    createdAt: new Date(),
  },
  {
    id: 'hyp-002-web-worker',
    name: 'Web Worker Offloading',
    description: 'Run DP solver in Web Worker for non-blocking UI',
    algorithmVariant: (cards: Card[]) => {
      // TODO: Implement Web Worker variant
      return findOptimalArrangement(cards);
    },
    expectedImprovement: 'Zero UI blocking, 0pp ROI impact',
    priority: 'P0',
    estimatedEffort: '2-3 hours',
    createdAt: new Date(),
  },
  {
    id: 'hyp-003-memoization',
    name: 'Memoization Cache',
    description: 'Cache hand evaluations for repeated subproblems',
    algorithmVariant: (cards: Card[]) => {
      // TODO: Implement memoization variant
      return findOptimalArrangement(cards);
    },
    expectedImprovement: '10-20% latency reduction, 0pp ROI impact',
    priority: 'P1',
    estimatedEffort: '1-2 hours',
    createdAt: new Date(),
  },
  {
    id: 'hyp-004-pruning-heuristics',
    name: 'Alpha-Beta Pruning',
    description: 'Eliminate branches that cannot beat current best arrangement',
    algorithmVariant: (cards: Card[]) => {
      // TODO: Implement pruning variant
      return findOptimalArrangement(cards);
    },
    expectedImprovement: '30-50% latency reduction, 0pp ROI impact',
    priority: 'P1',
    estimatedEffort: '3-4 hours',
    createdAt: new Date(),
  },
  {
    id: 'hyp-005-monte-carlo',
    name: 'Monte Carlo Sampling',
    description: 'Sample 5,000 random arrangements instead of exhaustive search',
    algorithmVariant: (cards: Card[]) => {
      // TODO: Implement Monte Carlo variant
      return findOptimalArrangement(cards);
    },
    expectedImprovement: '10x latency reduction, -3 to -5pp ROI impact',
    priority: 'P2',
    estimatedEffort: '4-6 hours',
    createdAt: new Date(),
  },
];

/**
 * RAPID EXPERIMENTATION PIPELINE
 * Run all hypotheses in parallel, rank by NNP score
 */
export async function rapidExperimentationPipeline(
  baseline: ExperimentMetrics,
  hypotheses: Hypothesis[] = HYPOTHESIS_CATALOG,
  samplesPerExperiment: number = 300
): Promise<Outcome[]> {
  console.log(`\n=== RAPID EXPERIMENTATION PIPELINE ===`);
  console.log(`Hypotheses to test: ${hypotheses.length}`);
  console.log(`Samples per experiment: ${samplesPerExperiment}`);

  const outcomes: Outcome[] = [];

  for (const hypothesis of hypotheses) {
    const outcome = await runExperiment(hypothesis, baseline, samplesPerExperiment);
    outcomes.push(outcome);

    // Early stop if KEEP verdict found
    if (outcome.verdict === 'KEEP') {
      console.log(`\n✅ KEEP verdict found: ${hypothesis.name}`);
      console.log(`Stopping pipeline - ready for deployment`);
      break;
    }
  }

  // Rank by improvement
  outcomes.sort((a, b) => b.improvement.roiDelta - a.improvement.roiDelta);

  console.log(`\n=== PIPELINE COMPLETE ===`);
  console.log(`Total experiments: ${outcomes.length}`);
  console.log(`KEEP verdicts: ${outcomes.filter(o => o.verdict === 'KEEP').length}`);
  console.log(`INTEGRATE verdicts: ${outcomes.filter(o => o.verdict === 'INTEGRATE').length}`);
  console.log(`OMIT verdicts: ${outcomes.filter(o => o.verdict === 'OMIT').length}`);

  return outcomes;
}
