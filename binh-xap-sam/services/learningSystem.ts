/**
 * Phase 6B: Continuous Learning System
 *
 * Tracks performance metrics and updates strategy weights based on outcomes
 *
 * Component 4 of Phase 6B (2-3 hours estimated)
 */

import { OpponentArchetype } from './opponentAnalyzer';
import { GameResult } from './gameSimulator';

/**
 * Learning metrics for a specific opponent archetype
 */
export interface LearningMetrics {
  archetype: OpponentArchetype;
  gamesPlayed: number;
  wins: number;
  losses: number;
  ties: number;
  winRate: number;  // Percentage (0-100)

  // Strategy weights (0-100 priority)
  strategyWeights: {
    frontPriority: number;
    middlePriority: number;
    bottomPriority: number;
  };

  // Learning history
  lastUpdated: Date;
  convergenceGames: number;  // How many games until strategy converged
}

/**
 * Global learning state
 */
const learningMetrics = new Map<OpponentArchetype, LearningMetrics>();

/**
 * Initialize learning metrics for all archetypes
 */
function initializeLearningMetrics(): void {
  const archetypes = [
    OpponentArchetype.Aggressive,
    OpponentArchetype.Conservative,
    OpponentArchetype.Balanced,
    OpponentArchetype.Adaptive,
  ];

  archetypes.forEach((archetype) => {
    if (!learningMetrics.has(archetype)) {
      learningMetrics.set(archetype, {
        archetype,
        gamesPlayed: 0,
        wins: 0,
        losses: 0,
        ties: 0,
        winRate: 0,
        strategyWeights: {
          frontPriority: 65,
          middlePriority: 70,
          bottomPriority: 75,
        },
        lastUpdated: new Date(),
        convergenceGames: -1,
      });
    }
  });
}

/**
 * Get learning metrics for an archetype
 */
export function getLearningMetrics(archetype: OpponentArchetype): LearningMetrics {
  if (!learningMetrics.has(archetype)) {
    // Initialize this specific archetype if not found
    learningMetrics.set(archetype, {
      archetype,
      gamesPlayed: 0,
      wins: 0,
      losses: 0,
      ties: 0,
      winRate: 0,
      strategyWeights: {
        frontPriority: 65,
        middlePriority: 70,
        bottomPriority: 75,
      },
      lastUpdated: new Date(),
      convergenceGames: -1,
    });
  }
  return learningMetrics.get(archetype)!;
}

/**
 * Update learning metrics based on game result
 */
export function updateLearningWeights(
  archetype: OpponentArchetype,
  gameResult: GameResult,
  didWeWin: boolean
): LearningMetrics {
  const metrics = getLearningMetrics(archetype);

  // Update game count
  metrics.gamesPlayed++;
  metrics.lastUpdated = new Date();

  // Update performance
  if (didWeWin) {
    metrics.wins++;
  } else if (gameResult.outcome === 'tie') {
    metrics.ties++;
  } else {
    metrics.losses++;
  }

  // Calculate win rate
  metrics.winRate = (metrics.wins / metrics.gamesPlayed) * 100;

  // Adjust strategy weights based on outcome
  updateStrategyWeights(metrics, didWeWin);

  // Check for convergence
  if (metrics.convergenceGames === -1 && metrics.gamesPlayed >= 50) {
    checkConvergence(metrics);
  }

  return metrics;
}

/**
 * Adjust strategy weights based on game outcome
 */
function updateStrategyWeights(metrics: LearningMetrics, didWeWin: boolean): void {
  // Learning rate: how much to adjust weights (0-5 points per game)
  const learningRate = 2;

  if (didWeWin) {
    // If we won, slightly increase current strategy weights
    // (weights already exist from counter-strategy)
    metrics.strategyWeights.frontPriority = Math.min(
      100,
      metrics.strategyWeights.frontPriority + learningRate
    );
    metrics.strategyWeights.middlePriority = Math.min(
      100,
      metrics.strategyWeights.middlePriority + learningRate
    );
    metrics.strategyWeights.bottomPriority = Math.min(
      100,
      metrics.strategyWeights.bottomPriority + learningRate
    );
  } else {
    // If we lost, adjust weights slightly away from current approach
    // This encourages exploration of different strategies
    metrics.strategyWeights.frontPriority = Math.max(
      0,
      metrics.strategyWeights.frontPriority - learningRate * 0.5
    );
    metrics.strategyWeights.bottomPriority = Math.max(
      0,
      metrics.strategyWeights.bottomPriority - learningRate * 0.5
    );
  }

  // Normalize weights to maintain balance
  normalizeWeights(metrics.strategyWeights);
}

/**
 * Normalize weights so they sum to 200 (average 66-67 per position)
 */
function normalizeWeights(weights: {
  frontPriority: number;
  middlePriority: number;
  bottomPriority: number;
}): void {
  const total = weights.frontPriority + weights.middlePriority + weights.bottomPriority;
  if (total > 0) {
    const scale = 200 / total;
    weights.frontPriority *= scale;
    weights.middlePriority *= scale;
    weights.bottomPriority *= scale;
  }
}

/**
 * Check if strategy has converged (stabilized weights)
 */
function checkConvergence(metrics: LearningMetrics): void {
  // Simple convergence check: if win rate is stable, mark as converged
  // More sophisticated checks could track variance
  const recentWinRate = (metrics.wins / metrics.gamesPlayed) * 100;

  // If win rate is within reasonable bounds, consider converged
  if (recentWinRate >= 40 && recentWinRate <= 60) {
    metrics.convergenceGames = metrics.gamesPlayed;
    console.log(
      `Strategy converged for ${metrics.archetype} after ${metrics.gamesPlayed} games (${recentWinRate.toFixed(1)}% win rate)`
    );
  }
}

/**
 * Get suggested adjustment based on recent performance
 */
export function getSuggestedAdjustment(archetype: OpponentArchetype): {
  shouldAdjust: boolean;
  suggestion: string;
} {
  const metrics = getLearningMetrics(archetype);

  if (metrics.gamesPlayed < 10) {
    return {
      shouldAdjust: false,
      suggestion: 'Insufficient data. Need at least 10 games for reliable adjustment.',
    };
  }

  if (metrics.winRate < 40) {
    return {
      shouldAdjust: true,
      suggestion: `Low win rate (${metrics.winRate.toFixed(1)}%). Consider adjusting strategy.`,
    };
  }

  if (metrics.winRate > 55) {
    return {
      shouldAdjust: false,
      suggestion: `Good performance (${metrics.winRate.toFixed(1)}%). Maintain current strategy.`,
    };
  }

  return {
    shouldAdjust: false,
    suggestion: `Performance stable (${metrics.winRate.toFixed(1)}%). Continue learning.`,
  };
}

/**
 * Get dashboard metrics (for UI display)
 */
export function getDashboardMetrics(): {
  [key in OpponentArchetype]?: LearningMetrics;
} {
  initializeLearningMetrics();

  const dashboard: { [key in OpponentArchetype]?: LearningMetrics } = {};
  learningMetrics.forEach((metrics, archetype) => {
    dashboard[archetype] = metrics;
  });

  return dashboard;
}

/**
 * Reset learning metrics (for testing)
 */
export function resetLearningMetrics(): void {
  learningMetrics.clear();
  initializeLearningMetrics();
}

/**
 * Export learning metrics to JSON
 */
export function exportLearningMetrics(): string {
  initializeLearningMetrics();
  const metricsArray = Array.from(learningMetrics.values()).map((m) => ({
    ...m,
    lastUpdated: m.lastUpdated.toISOString(),
  }));
  return JSON.stringify(metricsArray, null, 2);
}

/**
 * Import learning metrics from JSON
 */
export function importLearningMetrics(jsonData: string): void {
  try {
    const metricsArray = JSON.parse(jsonData);
    learningMetrics.clear();

    metricsArray.forEach((metricsData: any) => {
      const metrics: LearningMetrics = {
        ...metricsData,
        lastUpdated: new Date(metricsData.lastUpdated),
      };
      learningMetrics.set(metrics.archetype, metrics);
    });

    console.log(`Imported ${metricsArray.length} learning profiles`);
  } catch (error) {
    console.error('Failed to import learning metrics:', error);
  }
}

// Initialize on module load
initializeLearningMetrics();
