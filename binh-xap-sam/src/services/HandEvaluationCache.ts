/**
 * Hand Evaluation Cache
 * Caches hand evaluation results to avoid re-computation.
 */
import { Hand } from '../types/chinesePoker';

export class HandEvaluationCache {
  private cache: Map<string, Hand> = new Map();

  /**
   * Gets a hand evaluation from the cache.
   * @param key - The cache key.
   * @returns The cached hand evaluation, or null if not found.
   */
  public get(key: string): Hand | null {
    return this.cache.get(key) || null;
  }

  /**
   * Sets a hand evaluation in the cache.
   * @param key - The cache key.
   * @param hand - The hand evaluation to cache.
   */
  public set(key: string, hand: Hand): void {
    this.cache.set(key, hand);
  }

  /**
   * Generates a cache key from a set of cards.
   * @param cards - The cards to generate a key for.
   * @returns The cache key.
   */
  public getCacheKey(cards: { rank: string; suit: string }[]): string {
    return cards
      .map(c => `${c.rank}${c.suit}`)
      .sort()
      .join(',');
  }
}
