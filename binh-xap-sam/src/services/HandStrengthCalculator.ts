/**
 * Hand Strength Calculator - Phase 6A Track 2
 *
 * Calculates arrangement strength score (0-100) based on:
 * - Front hand strength (3 cards)
 * - Middle hand strength (5 cards)
 * - Back hand strength (5 cards)
 *
 * Used for intelligent limiting: sort arrangements by strength
 * before limiting to top 100 front and top 50 middle combos.
 *
 * SOLID: Single Responsibility - only calculates strength scores
 *
 * @module services/HandStrengthCalculator
 */

import { Arrangement } from '../types/chinesePoker';
import { IEvaluator } from './HandEvaluator';

/**
 * Hand Strength Calculator
 *
 * Converts poker hand strengths into percentile scores for arrangement sorting
 */
export class HandStrengthCalculator {
  constructor(private readonly evaluator: IEvaluator) {}

  /**
   * Calculate overall arrangement strength (0-100)
   *
   * Returns weighted average:
   * - Front (3 cards): 20% weight
   * - Middle (5 cards): 30% weight
   * - Back (5 cards): 50% weight
   *
   * @param arrangement The arrangement to score
   * @returns Strength percentile (0-100)
   */
  calculateArrangementStrength(arrangement: Arrangement): number {
    const frontStrength = this.evaluator.calculateHandStrength(arrangement.front);
    const middleStrength = this.evaluator.calculateHandStrength(arrangement.middle);
    const backStrength = this.evaluator.calculateHandStrength(arrangement.back);

    // Normalize each hand strength (0-100 scale)
    // Max possible strength is roughly royal flush (high hand strength value)
    // We use percentile-based scoring to be independent of absolute values
    const frontPercentile = this.normalizeStrength(frontStrength, 'front');
    const middlePercentile = this.normalizeStrength(middleStrength, 'middle');
    const backPercentile = this.normalizeStrength(backStrength, 'back');

    // Weighted average: back hand is most important in 3-5-5 structure
    // (determines scoop potential)
    const weightedScore =
      frontPercentile * 0.2 + middlePercentile * 0.3 + backPercentile * 0.5;

    return Math.min(100, Math.max(0, weightedScore));
  }

  /**
   * Normalize hand strength to 0-100 scale
   *
   * Uses hand type ranking to estimate percentile
   *
   * @param strength Raw hand strength value from evaluator
   * @param location 'front', 'middle', or 'back'
   * @returns Percentile score (0-100)
   */
  private normalizeStrength(strength: number, location: string): number {
    // Map hand strength values to percentiles
    // These are approximate mappings based on poker hand rankings
    // Strength values increase with better hands

    // For 0-3 card hands (front)
    if (location === 'front') {
      // High card: ~20
      if (strength < 100) return 20;
      // Pair: ~50
      if (strength < 200) return 50;
      // Three of a kind: ~90
      return 90;
    }

    // For 5-card hands (middle, back)
    // High card: ~10
    if (strength < 50) return 10;
    // One pair: ~30
    if (strength < 150) return 30;
    // Two pair: ~50
    if (strength < 250) return 50;
    // Three of a kind: ~65
    if (strength < 350) return 65;
    // Straight: ~70
    if (strength < 400) return 70;
    // Flush: ~80
    if (strength < 450) return 80;
    // Full house: ~90
    if (strength < 550) return 90;
    // Four of a kind: ~95
    if (strength < 650) return 95;
    // Straight flush: ~99
    return 99;
  }

  /**
   * Get hand type name for debugging
   *
   * @param arrangement The arrangement
   * @returns Description like "Pair front, Two-pair middle, Full house back"
   */
  getArrangementDescription(arrangement: Arrangement): string {
    const frontType = this.evaluator.getHandType(arrangement.front);
    const middleType = this.evaluator.getHandType(arrangement.middle);
    const backType = this.evaluator.getHandType(arrangement.back);

    return `${frontType} front, ${middleType} middle, ${backType} back`;
  }
}
