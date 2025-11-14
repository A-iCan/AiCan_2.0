/**
 * Suit Distribution Analyzer - Phase 6A Track 2
 *
 * Analyzes suit balance across the three poker hands (front/middle/back).
 * Better suit distribution = more flexibility in hand strength and fewer
 * forced foul situations.
 *
 * Used for intelligent limiting: rank arrangements by suit diversity
 * in addition to hand strength for better coverage of hand space.
 *
 * SOLID: Single Responsibility - only analyzes suit patterns
 *
 * @module services/SuitDistributionAnalyzer
 */

import { Arrangement, Card } from '../types/chinesePoker';

/**
 * Suit Distribution Analyzer
 *
 * Converts suit distribution patterns into diversity scores for arrangement sorting
 */
export class SuitDistributionAnalyzer {
  /**
   * Calculate overall suit diversity score (0-100)
   *
   * Measures how well suits are distributed across the arrangement.
   * High diversity = more flexible arrangements, fewer forced fouls.
   *
   * @param arrangement The arrangement to score
   * @returns Diversity percentile (0-100)
   */
  calculateSuitDiversity(arrangement: Arrangement): number {
    const frontScore = this.analyzeFrontHandSuits(arrangement.front.cards);
    const backScore = this.analyzeBackHandSuits(arrangement.back.cards);

    // Average front and back suit diversity
    // (Middle hand has less penalty for suit clustering)
    const diversityScore = (frontScore + backScore) / 2;

    return Math.min(100, Math.max(0, diversityScore));
  }

  /**
   * Analyze suit distribution in front hand (3 cards)
   *
   * Front hand best case: 3 different suits (most diverse)
   * Front hand worst case: 3 same suit (most clustered)
   *
   * Scoring:
   * - 3 different suits: 100 points (ideal)
   * - 2 different suits: 50 points (acceptable)
   * - 1 suit: 0 points (worst)
   *
   * @param cards Cards in front hand (should be 3)
   * @returns Suit diversity score (0-100)
   */
  private analyzeFrontHandSuits(cards: Card[]): number {
    const uniqueSuits = new Set(cards.map((c) => c.suit));

    switch (uniqueSuits.size) {
      case 3:
        return 100; // All different suits
      case 2:
        return 50; // Two different suits
      case 1:
        return 0; // All same suit (worst case)
      default:
        return 0; // Safety fallback
    }
  }

  /**
   * Analyze suit distribution in back hand (5 cards)
   *
   * Back hand best case: 2-2-1 distribution (balanced)
   * Back hand worst case: 4-1-0 or 5-0-0 (heavily skewed)
   *
   * Scoring rationale:
   * - 2-2-1 distribution: 100 points (ideal balance)
   * - 3-1-1 distribution: 75 points (acceptable, slight cluster)
   * - 3-2-0 distribution: 50 points (problematic, one suit missing)
   * - 4-1-0 distribution: 25 points (severe, two suits missing)
   * - 5-0-0 or 4-1-0 (all same suit): 0 points (worst case)
   *
   * @param cards Cards in back hand (should be 5)
   * @returns Suit diversity score (0-100)
   */
  private analyzeBackHandSuits(cards: Card[]): number {
    // Count cards per suit
    const suitCounts: Record<string, number> = {};
    for (const card of cards) {
      suitCounts[card.suit] = (suitCounts[card.suit] || 0) + 1;
    }

    // Get distribution pattern (sorted descending)
    const counts = Object.values(suitCounts).sort((a, b) => b - a);

    // Classify distribution pattern and score
    if (counts.length === 1) {
      // 5-0-0: All same suit (worst case)
      return 0;
    } else if (counts.length === 2) {
      // Two suits present
      if (counts[0] === 4) {
        // 4-1-0: Severe clustering
        return 25;
      } else if (counts[0] === 3) {
        // 3-2-0: One suit missing, possible imbalance
        return 50;
      } else {
        // 3-2-0 or similar is already covered above
        return 50;
      }
    } else if (counts.length === 3) {
      // Three suits present
      if (counts[0] === 3) {
        // 3-1-1: Acceptable but with clustering
        return 75;
      } else {
        // 2-2-1: Ideal balanced distribution
        return 100;
      }
    } else if (counts.length === 4) {
      // All four suits present (unlikely with 5 cards, but theoretically possible if we used more cards)
      return 100;
    }

    // Fallback
    return 50;
  }

  /**
   * Get suit distribution description for debugging
   *
   * @param arrangement The arrangement
   * @returns Description like "Front: 3 suits | Back: 2-2-1"
   */
  getSuitDistributionDescription(arrangement: Arrangement): string {
    const frontCount = new Set(arrangement.front.cards.map((c) => c.suit))
      .size;

    // Count back hand suit distribution
    const backSuitCounts: Record<string, number> = {};
    for (const card of arrangement.back.cards) {
      backSuitCounts[card.suit] = (backSuitCounts[card.suit] || 0) + 1;
    }
    const backPattern = Object.values(backSuitCounts)
      .sort((a, b) => b - a)
      .join('-');

    return `Front: ${frontCount} suits | Back: ${backPattern}`;
  }
}
