/**
 * BSX Optimizer - Integration of bsx-core.js with TypeScript wrapper
 *
 * This module wraps the production-grade BSX library and provides:
 * - Multiple optimization strategies (generateCandidates, findOptimal)
 * - Hand ranking and foul detection
 * - Royalty calculation
 * - Statistical analysis tools
 *
 * Used by arrangementOptimizer.ts as the primary calculation engine
 */

import { Card, Rank, Suit } from '../types';

// Import BSX core (loaded via require since it's IIFE)
// @ts-ignore
import '../services/bsx-core.js';

declare global {
  interface Window {
    BSX?: any;
    BSXStats?: any;
    BSXOptimal?: any;
  }
}

interface OptimizationExperiment {
  strategyName: string;
  candidateCount: number;
  topCandidate: any;
  stats: {
    avgRoyalties: number;
    maxRoyalties: number;
    minRoyalties: number;
    foulRate: number;
  };
  timestamp: number;
  executionTimeMs: number;
}

/**
 * Convert Card[] to string array format expected by BSX
 */
export function cardsToStrings(cards: Card[]): string[] {
  return cards.map(c => `${c.rank}${c.suit}`);
}

/**
 * Convert string card format back to Card[]
 */
export function stringsToCards(cardStrs: string[]): Card[] {
  return cardStrs.map(str => ({
    rank: str[0] as Rank,
    suit: str[1] as Suit
  }));
}

/**
 * Generate multiple optimization candidates using BSX strategies
 *
 * @param cards - 13 cards to optimize
 * @param strategy - 'greedy' | 'optimal' | 'all'
 * @returns Best arrangement and alternative candidates
 */
export function optimizeWithBSX(
  cards: Card[],
  strategy: 'greedy' | 'optimal' | 'all' = 'greedy'
) {
  const BSX = (typeof window !== 'undefined' && (window as any).BSX) ||
              (typeof globalThis !== 'undefined' && (globalThis as any).BSX);

  if (!BSX) {
    throw new Error('BSX core library not loaded');
  }

  const cardStrs = cardsToStrings(cards);
  const startTime = performance.now();

  // Use BSX's generateCandidates for fast, heuristic-based solutions
  if (strategy === 'greedy' || strategy === 'all') {
    const greedy = BSX.generateCandidates(cardStrs, {
      backsCap: 40,
      middlesCap: 25,
      k: 5, // Return top 5 candidates
      strictDedupe: true
    });

    if (greedy.ok && greedy.candidates.length > 0) {
      const executionTime = performance.now() - startTime;
      return {
        strategy: 'greedy',
        best: greedy.candidates[0],
        alternatives: greedy.candidates.slice(1),
        candidates: greedy.candidates,
        stats: {
          executionTimeMs: executionTime,
          candidatesGenerated: greedy.candidates.length
        }
      };
    }
  }

  // Use BSX's findOptimal for exhaustive search (capped)
  if (strategy === 'optimal' || strategy === 'all') {
    const optimal = BSX.generateCandidates(cardStrs, {
      backsCap: 72, // Explore more combinations
      middlesCap: 56,
      k: 1, // Return single best
      strictDedupe: true
    });

    if (optimal.ok && optimal.candidates.length > 0) {
      const executionTime = performance.now() - startTime;
      return {
        strategy: 'optimal',
        best: optimal.candidates[0],
        alternatives: [],
        candidates: optimal.candidates,
        stats: {
          executionTimeMs: executionTime,
          candidatesGenerated: optimal.candidates.length
        }
      };
    }
  }

  throw new Error('BSX optimization failed - no valid candidates found');
}

/**
 * Experiment framework for Jules Bot
 * Tests multiple strategies and collects metrics
 */
export function runOptimizationExperiment(
  cards: Card[]
): OptimizationExperiment[] {
  const experiments: OptimizationExperiment[] = [];

  const strategies = ['greedy', 'optimal'] as const;

  for (const strategy of strategies) {
    try {
      const startTime = performance.now();
      const result = optimizeWithBSX(cards, strategy);
      const executionTime = performance.now() - startTime;

      const candidates = result.candidates || [];
      const royalties = candidates.map(c => c.royalties || 0);

      experiments.push({
        strategyName: strategy,
        candidateCount: candidates.length,
        topCandidate: result.best,
        stats: {
          avgRoyalties: royalties.length > 0 ? royalties.reduce((a, b) => a + b) / royalties.length : 0,
          maxRoyalties: royalties.length > 0 ? Math.max(...royalties) : 0,
          minRoyalties: royalties.length > 0 ? Math.min(...royalties) : 0,
          foulRate: candidates.filter(c => c.foul).length / (candidates.length || 1)
        },
        timestamp: Date.now(),
        executionTimeMs: executionTime
      });
    } catch (err) {
      console.error(`Experiment ${strategy} failed:`, err);
    }
  }

  return experiments;
}

/**
 * Compare experiment results and return the best strategy
 */
export function selectBestStrategy(experiments: OptimizationExperiment[]) {
  if (experiments.length === 0) {
    throw new Error('No experiment results to compare');
  }

  // Score each strategy: higher royalties, lower foul rate, faster execution
  const scored = experiments.map(exp => ({
    ...exp,
    score: (exp.stats.maxRoyalties * 2) - (exp.stats.foulRate * 100) - (exp.executionTimeMs / 100)
  }));

  scored.sort((a, b) => b.score - a.score);
  return scored[0];
}

/**
 * Generate candidate arrangements with BSX validation
 */
export function generateArrangements(cards: Card[], count: number = 10) {
  const BSX = (typeof window !== 'undefined' && (window as any).BSX) ||
              (typeof globalThis !== 'undefined' && (globalThis as any).BSX);

  if (!BSX) {
    throw new Error('BSX core library not loaded');
  }

  const cardStrs = cardsToStrings(cards);

  const result = BSX.generateCandidates(cardStrs, {
    backsCap: 40,
    middlesCap: 25,
    k: Math.min(count, 20),
    strictDedupe: true
  });

  if (!result.ok) {
    throw new Error('Failed to generate arrangements');
  }

  return result.candidates;
}

/**
 * Validate arrangement using BSX rules
 */
export function validateWithBSX(
  front: Card[],
  middle: Card[],
  back: Card[]
): { valid: boolean; reason?: string } {
  const BSX = (typeof window !== 'undefined' && (window as any).BSX) ||
              (typeof globalThis !== 'undefined' && (globalThis as any).BSX);

  if (!BSX) {
    throw new Error('BSX core library not loaded');
  }

  const frontObj = { cards: cardsToStrings(front) };
  const middleObj = { cards: cardsToStrings(middle) };
  const backObj = { cards: cardsToStrings(back) };

  const isFoul = BSX.isFoul(frontObj, middleObj, backObj);

  return {
    valid: !isFoul,
    reason: isFoul ? 'Front > Middle or Middle > Back constraint violated' : undefined
  };
}

/**
 * Get detailed statistics on arrangement quality
 */
export function analyzeArrangements(candidates: any[]) {
  const BSXStats = (typeof window !== 'undefined' && (window as any).BSXStats) ||
                   (typeof globalThis !== 'undefined' && (globalThis as any).BSXStats);

  if (!BSXStats) {
    throw new Error('BSXStats not loaded');
  }

  return {
    summary: BSXStats.summarize(candidates),
    categoryHistogram: BSXStats.categoryHistogram(candidates),
    shapeHistogram: BSXStats.shapeHistogram(candidates),
    topShape: BSXStats.topShape(candidates)
  };
}
