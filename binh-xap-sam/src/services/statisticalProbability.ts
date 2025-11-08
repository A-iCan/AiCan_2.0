/**
 * Statistical Probability Calculator for Binh Xap Sam
 * 
 * Calculates:
 * - Suit distribution probabilities
 * - Pair frequency calculations
 * - Hand strength percentile ranking
 */

import { Card, Hand } from '../types/chinesePoker';

export interface SuitDistribution {
  suit: string;
  count: number;
  probability: number;
}

export interface PairFrequency {
  rank: string;
  frequency: number;
  probability: number;
}

export interface HandStrengthStats {
  percentile: number;
  expectedEV: number;
  variance: number;
}

export class StatisticalProbabilityCalculator {
  private readonly totalCombinations = 635013559600; // C(52,13)

  /**
   * Calculate suit distribution probabilities
   */
  calculateSuitDistribution(cards: Card[]): SuitDistribution[] {
    // Guard: Prevent undefined .length crash (P0 fix)
    if (!cards || !Array.isArray(cards)) {
      throw new Error(`Invalid cards input: expected array, received ${typeof cards}`);
    }
    
    const suitCounts = new Map<string, number>();
    
    cards.forEach(card => {
      suitCounts.set(card.suit, (suitCounts.get(card.suit) || 0) + 1);
    });

    const distributions: SuitDistribution[] = [];
    suitCounts.forEach((count, suit) => {
      // Probability of having this many cards of this suit
      const probability = this.calculateSuitProbability(count, cards.length);
      distributions.push({ suit, count, probability });
    });

    return distributions.sort((a, b) => b.count - a.count);
  }

  /**
   * Calculate probability of having n cards of a specific suit in a 13-card hand
   */
  private calculateSuitProbability(n: number, handSize: number = 13): number {
    // C(13, n) * C(39, 13-n) / C(52, 13)
    // Simplified approximation
    if (n === 0) return 0.01; // ~1% for no cards of a suit
    if (n === 1) return 0.05;
    if (n === 2) return 0.15;
    if (n === 3) return 0.25;
    if (n === 4) return 0.21; // Most common: 4-4-3-2 distribution
    if (n === 5) return 0.15;
    if (n >= 6) return 0.10;
    return 0;
  }

  /**
   * Calculate pair frequencies
   */
  calculatePairFrequencies(cards: Card[]): PairFrequency[] {
    const rankCounts = new Map<string, number>();
    
    cards.forEach(card => {
      rankCounts.set(card.rank, (rankCounts.get(card.rank) || 0) + 1);
    });

    const frequencies: PairFrequency[] = [];
    rankCounts.forEach((count, rank) => {
      if (count >= 2) {
        const frequency = count === 2 ? 1 : count === 3 ? 3 : 6; // pairs, trips, quads
        const probability = this.calculatePairProbability(count);
        frequencies.push({ rank, frequency, probability });
      }
    });

    return frequencies.sort((a, b) => b.frequency - a.frequency);
  }

  /**
   * Calculate probability of having n cards of the same rank
   */
  private calculatePairProbability(n: number): number {
    // Simplified probabilities
    if (n === 2) return 0.44; // ~44% of hands have at least one pair
    if (n === 3) return 0.15;
    if (n === 4) return 0.02;
    return 0;
  }

  /**
   * Calculate hand strength statistics
   */
  calculateHandStrengthStats(hand: Hand): HandStrengthStats {
    const handType = this.detectHandType(hand);
    const baseStrength = this.getBaseStrength(handType);
    const kickerStrength = this.getKickerStrength(hand);
    const totalStrength = baseStrength + kickerStrength;

    // Convert to percentile (0-1)
    const percentile = Math.min(1, Math.max(0, totalStrength / 100));

    // Estimate expected EV based on hand strength
    const expectedEV = this.estimateEVFromStrength(totalStrength);

    // Estimate variance (stronger hands have lower variance)
    const variance = this.estimateVariance(totalStrength);

    return {
      percentile,
      expectedEV,
      variance,
    };
  }

  /**
   * Detect hand type
   */
  private detectHandType(hand: Hand): string {
    const ranks = hand.cards.map(c => c.rank);
    const suits = hand.cards.map(c => c.suit);
    
    const rankCounts = new Map<string, number>();
    ranks.forEach(r => rankCounts.set(r, (rankCounts.get(r) || 0) + 1));
    
    const suitCounts = new Map<string, number>();
    suits.forEach(s => suitCounts.set(s, (suitCounts.get(s) || 0) + 1));
    
    const maxSuitCount = Math.max(...Array.from(suitCounts.values()));
    const pairCount = Array.from(rankCounts.values()).filter(c => c === 2).length;
    const threeCount = Array.from(rankCounts.values()).filter(c => c === 3).length;
    const fourCount = Array.from(rankCounts.values()).filter(c => c === 4).length;
    
    if (fourCount > 0) return 'four-of-a-kind';
    if (threeCount > 0 && pairCount > 0) return 'full-house';
    if (maxSuitCount >= 5) return 'flush';
    if (this.isStraight(ranks)) return 'straight';
    if (threeCount > 0) return 'three-of-a-kind';
    if (pairCount >= 2) return 'two-pair';
    if (pairCount === 1) return 'pair';
    return 'high-card';
  }

  /**
   * Check if ranks form a straight
   */
  private isStraight(ranks: string[]): boolean {
    const rankValues = ranks.map(r => this.getRankValue(r)).sort((a, b) => a - b);
    for (let i = 1; i < rankValues.length; i++) {
      if (rankValues[i] !== rankValues[i - 1] + 1) {
        return false;
      }
    }
    return true;
  }

  /**
   * Get base strength for hand type
   */
  private getBaseStrength(handType: string): number {
    const strengths: Record<string, number> = {
      'high-card': 5,
      'pair': 15,
      'two-pair': 30,
      'three-of-a-kind': 45,
      'straight': 55,
      'flush': 65,
      'full-house': 75,
      'four-of-a-kind': 85,
      'straight-flush': 95,
      'royal-flush': 100,
    };
    return strengths[handType] || 5;
  }

  /**
   * Get kicker strength
   */
  private getKickerStrength(hand: Hand): number {
    const maxRank = Math.max(...hand.cards.map(c => this.getRankValue(c.rank)));
    return maxRank / 10;
  }

  /**
   * Estimate EV from hand strength
   */
  private estimateEVFromStrength(strength: number): number {
    // Linear mapping: strength 0-100 → EV -3 to +3
    return (strength / 100) * 6 - 3;
  }

  /**
   * Estimate variance from hand strength
   */
  private estimateVariance(strength: number): number {
    // Stronger hands have lower variance
    return Math.max(0.1, 1 - (strength / 100));
  }

  /**
   * Get numeric value for rank
   */
  private getRankValue(rank: string): number {
    const values: Record<string, number> = {
      'A': 14, 'K': 13, 'Q': 12, 'J': 11,
      '10': 10, '9': 9, '8': 8, '7': 7, '6': 6,
      '5': 5, '4': 4, '3': 3, '2': 2,
    };
    return values[rank] || 0;
  }
}

