/**
 * Automated Performance Benchmark Suite - KIO-TASK-03
 * 
 * Comprehensive performance testing for SOLID-refactored solver.
 * Designed for CI/CD integration with regression detection.
 * 
 * @module tests/performanceBenchmark
 */

import { OptimalDPSolver, EVResult, EVConfig } from '../src/services/optimalDPSolver';
import { HandEvaluator } from '../src/services/HandEvaluator';
import { FoulHandValidator } from '../src/services/FoulHandValidator';
import { HandPermutationService } from '../src/services/HandPermutationService';
import { OpponentProfileService } from '../src/services/OpponentProfileService';
import { Card, Arrangement } from '../src/types/chinesePoker';
import { GAME_CONSTANTS, DEFAULT_SIMULATION_CONFIG, generateAllCards } from '../src/services/GameConstants';

/**
 * Benchmark result structure
 */
export interface BenchmarkResult {
  testName: string;
  timestamp: string;
  totalHands: number;
  successCount: number;
  failureCount: number;
  avgLatencyMs: number;
  p50LatencyMs: number;
  p95LatencyMs: number;
  p99LatencyMs: number;
  minLatencyMs: number;
  maxLatencyMs: number;
  dataPoints: number[];
  metadata: {
    solverVersion: string;
    nodeVersion: string;
    config: EVConfig;
  };
}

/**
 * Service performance metrics
 */
export interface ServiceMetrics {
  handEvaluator: {
    avgEvaluationTimeMs: number;
    evaluationsPerSecond: number;
  };
  foulValidator: {
    avgValidationTimeMs: number;
    validationsPerSecond: number;
  };
  permutationService: {
    avgGenerationTimeMs: number;
    arrangementsGenerated: number;
  };
  opponentService: {
    avgGenerationTimeMs: number;
    opponentsPerSecond: number;
  };
}

/**
 * Comprehensive benchmark results
 */
export interface ComprehensiveBenchmarkResults {
  solverBenchmark: BenchmarkResult;
  serviceMetrics: ServiceMetrics;
  evQualityMetrics: {
    avgEV: number;
    minEV: number;
    maxEV: number;
    stdDevEV: number;
    foulRate: number;
    scoopRate: number;
  };
  regressionCheck: {
    passed: boolean;
    latencyRegression: boolean;
    evRegression: boolean;
    thresholds: {
      maxP95LatencyMs: number;
      minAvgEV: number;
    };
  };
}

/**
 * Generate random poker hand for testing
 */
function generateRandomHand(count: number = GAME_CONSTANTS.CARDS_PER_PLAYER): Card[] {
  const allCards = generateAllCards();
  const shuffled = [...allCards].sort(() => Math.random() - 0.5);
  return shuffled.slice(0, count) as Card[];
}

/**
 * Calculate percentile from sorted array
 */
function percentile(sortedArray: number[], p: number): number {
  const index = Math.floor(sortedArray.length * p);
  return sortedArray[Math.min(index, sortedArray.length - 1)];
}

/**
 * Benchmark 1: DP Solver Latency
 */
export async function benchmarkDPSolverLatency(
  numHands: number = 300,
  config: EVConfig = {}
): Promise<BenchmarkResult> {
  const solver = new OptimalDPSolver();
  const latencies: number[] = [];
  let successCount = 0;
  let failureCount = 0;

  console.log(`\n📊 BENCHMARK 1: DP Solver Latency (n=${numHands} hands)`);
  console.log('='.repeat(60));

  for (let i = 0; i < numHands; i++) {
    try {
      const hand = generateRandomHand();

      // Create a simple arrangement for testing
      const arrangement: Arrangement = {
        front: { cards: hand.slice(0, GAME_CONSTANTS.FRONT_HAND_SIZE) },
        middle: { cards: hand.slice(GAME_CONSTANTS.FRONT_HAND_SIZE, GAME_CONSTANTS.FRONT_HAND_SIZE + GAME_CONSTANTS.MIDDLE_HAND_SIZE) },
        back: { cards: hand.slice(GAME_CONSTANTS.FRONT_HAND_SIZE + GAME_CONSTANTS.MIDDLE_HAND_SIZE) },
      };

      // Measure latency
      const startTime = performance.now();
      await solver.calculateEV(arrangement, {
        numSimulations: config.numSimulations || 1000,
        ...config,
      }, hand);
      const endTime = performance.now();
      const latencyMs = endTime - startTime;

      latencies.push(latencyMs);
      successCount++;

      if ((i + 1) % 50 === 0) {
        console.log(`  Progress: ${i + 1}/${numHands} hands processed`);
      }
    } catch (error) {
      failureCount++;
      console.error(`  ❌ Hand ${i + 1} failed: ${error}`);
    }
  }

  // Calculate statistics
  const sorted = [...latencies].sort((a, b) => a - b);

  const result: BenchmarkResult = {
    testName: 'DP Solver Latency',
    timestamp: new Date().toISOString(),
    totalHands: numHands,
    successCount,
    failureCount,
    avgLatencyMs: latencies.reduce((a, b) => a + b, 0) / latencies.length,
    p50LatencyMs: percentile(sorted, 0.50),
    p95LatencyMs: percentile(sorted, 0.95),
    p99LatencyMs: percentile(sorted, 0.99),
    minLatencyMs: Math.min(...latencies),
    maxLatencyMs: Math.max(...latencies),
    dataPoints: latencies,
    metadata: {
      solverVersion: '1.0.0',
      nodeVersion: process.version,
      config: {
        numSimulations: config.numSimulations || 1000,
        ...config,
      },
    },
  };

  console.log(`\n✅ RESULTS:`);
  console.log(`  Successful: ${successCount}/${numHands} (${(successCount / numHands * 100).toFixed(1)}%)`);
  console.log(`  Failed: ${failureCount}/${numHands}`);
  console.log(`  Average latency: ${result.avgLatencyMs.toFixed(2)}ms`);
  console.log(`  p50 latency: ${result.p50LatencyMs.toFixed(2)}ms`);
  console.log(`  p95 latency: ${result.p95LatencyMs.toFixed(2)}ms`);
  console.log(`  p99 latency: ${result.p99LatencyMs.toFixed(2)}ms`);
  console.log(`  Min: ${result.minLatencyMs.toFixed(2)}ms, Max: ${result.maxLatencyMs.toFixed(2)}ms`);

  return result;
}

/**
 * Benchmark 2: Service-Level Performance Metrics
 */
export async function benchmarkServicePerformance(
  numIterations: number = 1000
): Promise<ServiceMetrics> {
  const evaluator = new HandEvaluator();
  const foulValidator = new FoulHandValidator(evaluator);
  const permutationService = new HandPermutationService(evaluator);
  const opponentService = new OpponentProfileService(evaluator);

  console.log(`\n📊 BENCHMARK 2: Service-Level Performance (n=${numIterations} iterations)`);
  console.log('='.repeat(60));

  // Benchmark HandEvaluator
  const handEvalTimes: number[] = [];
  for (let i = 0; i < numIterations; i++) {
    const hand = { cards: generateRandomHand(5) };
    const start = performance.now();
    evaluator.calculateHandStrength(hand);
    handEvalTimes.push(performance.now() - start);
  }

  // Benchmark FoulHandValidator
  const foulValTimes: number[] = [];
  for (let i = 0; i < numIterations; i++) {
    const hand = generateRandomHand();
    const arrangement: Arrangement = {
      front: { cards: hand.slice(0, GAME_CONSTANTS.FRONT_HAND_SIZE) },
      middle: { cards: hand.slice(GAME_CONSTANTS.FRONT_HAND_SIZE, GAME_CONSTANTS.FRONT_HAND_SIZE + GAME_CONSTANTS.MIDDLE_HAND_SIZE) },
      back: { cards: hand.slice(GAME_CONSTANTS.FRONT_HAND_SIZE + GAME_CONSTANTS.MIDDLE_HAND_SIZE) },
    };
    const start = performance.now();
    foulValidator.isFoul(arrangement);
    foulValTimes.push(performance.now() - start);
  }

  // Benchmark HandPermutationService
  const permTimes: number[] = [];
  let arrangementsGenerated = 0;
  for (let i = 0; i < Math.min(numIterations, 50); i++) {
    const hand = generateRandomHand();
    const start = performance.now();
    const arrangements = permutationService.generateAllArrangements(hand);
    permTimes.push(performance.now() - start);
    arrangementsGenerated += arrangements.length;
  }

  // Benchmark OpponentProfileService
  const oppTimes: number[] = [];
  for (let i = 0; i < numIterations; i++) {
    const playerCards = generateRandomHand();
    const start = performance.now();
    opponentService.generateRandomOpponentArrangement(playerCards);
    oppTimes.push(performance.now() - start);
  }

  const metrics: ServiceMetrics = {
    handEvaluator: {
      avgEvaluationTimeMs: handEvalTimes.reduce((a, b) => a + b, 0) / handEvalTimes.length,
      evaluationsPerSecond: 1000 / (handEvalTimes.reduce((a, b) => a + b, 0) / handEvalTimes.length),
    },
    foulValidator: {
      avgValidationTimeMs: foulValTimes.reduce((a, b) => a + b, 0) / foulValTimes.length,
      validationsPerSecond: 1000 / (foulValTimes.reduce((a, b) => a + b, 0) / foulValTimes.length),
    },
    permutationService: {
      avgGenerationTimeMs: permTimes.reduce((a, b) => a + b, 0) / permTimes.length,
      arrangementsGenerated: arrangementsGenerated / permTimes.length,
    },
    opponentService: {
      avgGenerationTimeMs: oppTimes.reduce((a, b) => a + b, 0) / oppTimes.length,
      opponentsPerSecond: 1000 / (oppTimes.reduce((a, b) => a + b, 0) / oppTimes.length),
    },
  };

  console.log(`\n✅ SERVICE METRICS:`);
  console.log(`  HandEvaluator: ${metrics.handEvaluator.evaluationsPerSecond.toFixed(0)} evals/sec`);
  console.log(`  FoulValidator: ${metrics.foulValidator.validationsPerSecond.toFixed(0)} validations/sec`);
  console.log(`  PermutationService: ${metrics.permutationService.arrangementsGenerated.toFixed(0)} arrangements/run`);
  console.log(`  OpponentService: ${metrics.opponentService.opponentsPerSecond.toFixed(0)} opponents/sec`);

  return metrics;
}

/**
 * Benchmark 3: EV Quality Metrics
 */
export async function benchmarkEVQuality(
  numHands: number = 100
): Promise<ComprehensiveBenchmarkResults['evQualityMetrics']> {
  const solver = new OptimalDPSolver();
  const evResults: number[] = [];
  let foulCount = 0;
  let scoopCount = 0;

  console.log(`\n📊 BENCHMARK 3: EV Quality Metrics (n=${numHands} hands)`);
  console.log('='.repeat(60));

  for (let i = 0; i < numHands; i++) {
    try {
      const hand = generateRandomHand();
      const result = await solver.findOptimalArrangement(hand, {
        numSimulations: 500, // Reduced for faster benchmarking
        timeBudgetMs: 1000,
      });

      evResults.push(result.ev);
      if (result.foulProbability > 0.5) foulCount++;
      if (result.scoopProbability > 0.1) scoopCount++;

      if ((i + 1) % 20 === 0) {
        console.log(`  Progress: ${i + 1}/${numHands} hands optimized`);
      }
    } catch (error) {
      console.error(`  ❌ Hand ${i + 1} failed: ${error}`);
    }
  }

  const avgEV = evResults.reduce((a, b) => a + b, 0) / evResults.length;
  const variance = evResults.reduce((sum, ev) => sum + Math.pow(ev - avgEV, 2), 0) / evResults.length;
  const stdDev = Math.sqrt(variance);

  const metrics = {
    avgEV,
    minEV: Math.min(...evResults),
    maxEV: Math.max(...evResults),
    stdDevEV: stdDev,
    foulRate: foulCount / numHands,
    scoopRate: scoopCount / numHands,
  };

  console.log(`\n✅ EV QUALITY METRICS:`);
  console.log(`  Average EV: ${metrics.avgEV.toFixed(4)}`);
  console.log(`  Min EV: ${metrics.minEV.toFixed(4)}, Max EV: ${metrics.maxEV.toFixed(4)}`);
  console.log(`  Std Dev: ${metrics.stdDevEV.toFixed(4)}`);
  console.log(`  Foul Rate: ${(metrics.foulRate * 100).toFixed(1)}%`);
  console.log(`  Scoop Rate: ${(metrics.scoopRate * 100).toFixed(1)}%`);

  return metrics;
}

/**
 * Check for performance regressions
 */
function checkRegressions(
  solverBenchmark: BenchmarkResult,
  evQualityMetrics: ComprehensiveBenchmarkResults['evQualityMetrics'],
  thresholds: { maxP95LatencyMs: number; minAvgEV: number } = {
    maxP95LatencyMs: 5000, // 5 seconds max p95 latency
    minAvgEV: -10, // Minimum acceptable average EV
  }
): ComprehensiveBenchmarkResults['regressionCheck'] {
  const latencyRegression = solverBenchmark.p95LatencyMs > thresholds.maxP95LatencyMs;
  const evRegression = evQualityMetrics.avgEV < thresholds.minAvgEV;

  return {
    passed: !latencyRegression && !evRegression,
    latencyRegression,
    evRegression,
    thresholds,
  };
}

/**
 * Run comprehensive benchmark suite
 */
export async function runComprehensiveBenchmark(
  options: {
    numHands?: number;
    numServiceIterations?: number;
    solverConfig?: EVConfig;
    regressionThresholds?: { maxP95LatencyMs: number; minAvgEV: number };
  } = {}
): Promise<ComprehensiveBenchmarkResults> {
  const {
    numHands = 300,
    numServiceIterations = 1000,
    solverConfig = {},
    regressionThresholds,
  } = options;

  console.log('\n' + '='.repeat(60));
  console.log('🚀 COMPREHENSIVE PERFORMANCE BENCHMARK SUITE');
  console.log('='.repeat(60));
  console.log('\nObjective: Measure SOLID-refactored solver performance');
  console.log(`Sample size: n=${numHands} hands for solver, n=${numServiceIterations} for services`);
  console.log('Output: Comprehensive metrics with regression detection\n');

  try {
    // Run all benchmarks
    const solverBenchmark = await benchmarkDPSolverLatency(numHands, solverConfig);
    const serviceMetrics = await benchmarkServicePerformance(numServiceIterations);
    const evQualityMetrics = await benchmarkEVQuality(Math.min(numHands, 100));

    // Check for regressions
    const regressionCheck = checkRegressions(
      solverBenchmark,
      evQualityMetrics,
      regressionThresholds
    );

    // Generate summary
    console.log('\n' + '='.repeat(60));
    console.log('📋 BENCHMARK SUMMARY');
    console.log('='.repeat(60));

    console.log('\n1️⃣ SOLVER PERFORMANCE:');
    console.log(`   ✅ Success rate: ${(solverBenchmark.successCount / solverBenchmark.totalHands * 100).toFixed(1)}%`);
    console.log(`   ✅ P95 latency: ${solverBenchmark.p95LatencyMs.toFixed(2)}ms`);
    console.log(`   ${regressionCheck.latencyRegression ? '❌' : '✅'} Latency regression: ${regressionCheck.latencyRegression ? 'FAILED' : 'PASSED'}`);

    console.log('\n2️⃣ EV QUALITY:');
    console.log(`   ✅ Average EV: ${evQualityMetrics.avgEV.toFixed(4)}`);
    console.log(`   ✅ Foul rate: ${(evQualityMetrics.foulRate * 100).toFixed(1)}%`);
    console.log(`   ${regressionCheck.evRegression ? '❌' : '✅'} EV regression: ${regressionCheck.evRegression ? 'FAILED' : 'PASSED'}`);

    console.log('\n3️⃣ SERVICE METRICS:');
    console.log(`   ✅ HandEvaluator: ${serviceMetrics.handEvaluator.evaluationsPerSecond.toFixed(0)} evals/sec`);
    console.log(`   ✅ FoulValidator: ${serviceMetrics.foulValidator.validationsPerSecond.toFixed(0)} validations/sec`);
    console.log(`   ✅ PermutationService: ${serviceMetrics.permutationService.arrangementsGenerated.toFixed(0)} arrangements/run`);
    console.log(`   ✅ OpponentService: ${serviceMetrics.opponentService.opponentsPerSecond.toFixed(0)} opponents/sec`);

    console.log('\n4️⃣ REGRESSION CHECK:');
    console.log(`   ${regressionCheck.passed ? '🟢' : '🔴'} Overall: ${regressionCheck.passed ? 'PASSED' : 'FAILED'}`);

    const results: ComprehensiveBenchmarkResults = {
      solverBenchmark,
      serviceMetrics,
      evQualityMetrics,
      regressionCheck,
    };

    // Output JSON for CI/CD parsing
    console.log('\n' + '='.repeat(60));
    console.log('📊 RAW RESULTS (JSON):');
    console.log(JSON.stringify(results, null, 2));

    // Exit with error code if regression detected (for CI/CD)
    if (!regressionCheck.passed) {
      console.error('\n❌ REGRESSION DETECTED - Benchmark failed');
      process.exit(1);
    }

    return results;
  } catch (error) {
    console.error('\n❌ BENCHMARK FAILED:', error);
    process.exit(1);
    throw error;
  }
}

// Run if executed directly
if (require.main === module) {
  runComprehensiveBenchmark().catch(console.error);
}

