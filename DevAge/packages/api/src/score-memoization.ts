import { Arrangement } from '@bxz/engine/types';
import { LRUCache } from './cache.js';

/**
 * ScoreMemoization: Memoizes hand evaluation results using LRU cache
 *
 * Performance Optimization:
 * - Caches scoreHeadsUp results keyed by normalized arrangement composition
 * - Order-independent cache keys (normalizes card arrays for matching)
 * - Expected improvement: 30-50% reduction in evaluation time for duplicate hands
 *
 * Hypothesis H3: Cache scoreHeadsUp results improves hand eval by 30-50%
 * Expected improvement: >30% cache hit rate, no correctness regressions
 */

export interface EvaluationResult {
  score: number;
  timing?: number; // milliseconds
  cached: boolean;
}

class ScoreMemoization {
  private static instance: ScoreMemoization | null = null;
  private cache: LRUCache<number> = new LRUCache<number>(500, 30 * 60 * 1000); // 500 items, 30 min TTL
  private stats = {
    hits: 0,
    misses: 0,
    evaluations: 0
  };

  private constructor() {}

  static getInstance(): ScoreMemoization {
    if (!ScoreMemoization.instance) {
      ScoreMemoization.instance = new ScoreMemoization();
    }
    return ScoreMemoization.instance;
  }

  /**
   * Generate cache key from arrangement (order-independent)
   * Normalizes cards so arrangement with same cards in different order = same key
   */
  private generateKey(arrangement: Arrangement): string {
    try {
      // Flatten and sort cards to create order-independent key
      const allCards = [
        ...arrangement.back,
        ...arrangement.middle,
        ...arrangement.front
      ];

      // Sort by rank + suit for deterministic key
      const sorted = allCards
        .map((c) => `${c.r}${c.s}`)
        .sort()
        .join('|');

      return `arrangement_${sorted}`;
    } catch (err) {
      // Fallback: use JSON stringify
      return `arrangement_${JSON.stringify(arrangement)}`;
    }
  }

  /**
   * Get memoized score if available
   */
  getScore(arrangement: Arrangement): number | null {
    const key = this.generateKey(arrangement);
    const score = this.cache.get({ key });

    if (score !== null) {
      this.stats.hits++;
      return score;
    }

    this.stats.misses++;
    return null;
  }

  /**
   * Memoize evaluation result
   */
  setScore(arrangement: Arrangement, score: number): void {
    const key = this.generateKey(arrangement);
    this.cache.set({ key }, score);
    this.stats.evaluations++;
  }

  /**
   * Get statistics
   */
  getStats() {
    const total = this.stats.hits + this.stats.misses;
    const hitRate = total > 0 ? (this.stats.hits / total) * 100 : 0;

    return {
      hits: this.stats.hits,
      misses: this.stats.misses,
      total: total,
      hitRate: Math.round(hitRate * 100) / 100,
      evaluations: this.stats.evaluations,
      cacheSize: this.cache.size()
    };
  }

  /**
   * Clear cache
   */
  clear(): void {
    this.cache.clear();
    this.stats.hits = 0;
    this.stats.misses = 0;
    this.stats.evaluations = 0;
  }
}

export default ScoreMemoization;
