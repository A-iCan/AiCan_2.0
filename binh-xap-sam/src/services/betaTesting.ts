/**
 * Beta Testing and Validation Framework
 * 
 * Task 5: Test optimal DP solver with real game data
 * Validate ROI improvements
 * Document results
 */

import { ArrangementOptimizer, OptimizationResult } from '../services/arrangementOptimizer';
import { Card } from '../types/chinesePoker';

export interface BetaTestResult {
  testId: string;
  timestamp: Date;
  cards: Card[];
  result: OptimizationResult;
  actualOutcome?: {
    won: boolean;
    scooped: boolean;
    fouled: boolean;
    score: number;
  };
  evAccuracy: number; // How close predicted EV was to actual
  performance: {
    durationMs: number;
    withinBudget: boolean;
  };
}

export interface BetaTestSummary {
  totalTests: number;
  avgEVAccuracy: number;
  avgPerformanceMs: number;
  roiImprovement: number; // Percentage improvement vs baseline
  successRate: number; // Percentage of successful optimizations
  foulRate: number; // Percentage of foul arrangements
  surrenderRate: number; // Percentage of surrendered hands
}

export class BetaTestingFramework {
  private optimizer: ArrangementOptimizer;
  private testResults: BetaTestResult[] = [];

  constructor() {
    this.optimizer = new ArrangementOptimizer();
  }

  /**
   * Run beta test on a single hand
   */
  async runBetaTest(
    cards: Card[],
    testId: string
  ): Promise<BetaTestResult> {
    const startTime = Date.now();
    
    // Optimize arrangement
    const result = await this.optimizer.optimize(cards, {
      numSimulations: 10000,
      opponentCount: 3,
      timeBudgetMs: 2000,
    });

    const duration = Date.now() - startTime;

    return {
      testId,
      timestamp: new Date(),
      cards,
      result,
      performance: {
        durationMs: duration,
        withinBudget: duration < 2000,
      },
    };
  }

  /**
   * Run beta test suite
   */
  async runBetaTestSuite(
    testHands: Array<{ cards: Card[]; testId: string }>
  ): Promise<BetaTestSummary> {
    const results: BetaTestResult[] = [];

    for (const test of testHands) {
      const result = await this.runBetaTest(test.cards, test.testId);
      results.push(result);
      this.testResults.push(result);
    }

    return this.calculateSummary(results);
  }

  /**
   * Calculate test summary statistics
   */
  private calculateSummary(results: BetaTestResult[]): BetaTestSummary {
    const totalTests = results.length;
    
    // Calculate average EV accuracy (if actual outcomes provided)
    const evAccuracies = results
      .filter(r => r.actualOutcome !== undefined && r.evAccuracy !== undefined)
      .map(r => r.evAccuracy!);
    const avgEVAccuracy = evAccuracies.length > 0
      ? evAccuracies.reduce((a, b) => a + b, 0) / evAccuracies.length
      : 0;

    // Calculate average performance
    const avgPerformanceMs = results.reduce((sum, r) => sum + r.performance.durationMs, 0) / totalTests;

    // Calculate success rate (non-foul, non-surrender arrangements)
    const successRate = results.filter(r => 
      !r.result.shouldSurrender && r.result.foulProbability === 0
    ).length / totalTests;

    // Calculate foul rate
    const foulRate = results.filter(r => r.result.foulProbability > 0).length / totalTests;

    // Calculate surrender rate
    const surrenderRate = results.filter(r => r.result.shouldSurrender).length / totalTests;

    // Estimate ROI improvement (simplified: based on EV improvement)
    // Baseline: -87.42% ROI
    // Target: -65% ROI
    // Improvement: 22pp
    const avgEV = results.reduce((sum, r) => sum + r.result.ev, 0) / totalTests;
    const baselineEV = -3.0; // Estimated baseline EV (negative ROI)
    const roiImprovement = ((avgEV - baselineEV) / Math.abs(baselineEV)) * 100;

    return {
      totalTests,
      avgEVAccuracy,
      avgPerformanceMs,
      roiImprovement,
      successRate,
      foulRate,
      surrenderRate,
    };
  }

  /**
   * Record actual game outcome for validation
   */
  recordOutcome(
    testId: string,
    outcome: BetaTestResult['actualOutcome']
  ): void {
    const testResult = this.testResults.find(r => r.testId === testId);
    if (testResult && outcome) {
      testResult.actualOutcome = outcome;
      
      // Calculate EV accuracy
      if (outcome.score !== undefined) {
        const predictedEV = testResult.result.ev;
        const actualEV = outcome.score / 3; // Normalize to per-opponent EV
        testResult.evAccuracy = 1 - Math.abs(predictedEV - actualEV) / Math.max(Math.abs(actualEV), 1);
      }
    }
  }

  /**
   * Generate validation report
   */
  generateReport(): string {
    const summary = this.calculateSummary(this.testResults);
    
    return `
# Beta Testing Validation Report

## Test Summary
- Total Tests: ${summary.totalTests}
- Average EV Accuracy: ${(summary.avgEVAccuracy * 100).toFixed(2)}%
- Average Performance: ${summary.avgPerformanceMs.toFixed(2)}ms
- Success Rate: ${(summary.successRate * 100).toFixed(2)}%
- Foul Rate: ${(summary.foulRate * 100).toFixed(2)}%
- Surrender Rate: ${(summary.surrenderRate * 100).toFixed(2)}%

## ROI Improvement
- Estimated Improvement: ${summary.roiImprovement.toFixed(2)}%
- Baseline ROI: -87.42%
- Target ROI: -65%
- Status: ${summary.roiImprovement >= 22 ? '✅ TARGET MET' : '⏳ IN PROGRESS'}

## Performance
- All tests within budget: ${this.testResults.every(r => r.performance.withinBudget) ? '✅ YES' : '❌ NO'}
- Average duration: ${summary.avgPerformanceMs.toFixed(2)}ms
- Target: < 2000ms

## Validation Status
${summary.roiImprovement >= 22 && summary.successRate >= 0.9 ? '✅ VALIDATION PASSED' : '⏳ VALIDATION IN PROGRESS'}
`;
  }

  /**
   * Export test results
   */
  exportResults(): BetaTestResult[] {
    return [...this.testResults];
  }
}

