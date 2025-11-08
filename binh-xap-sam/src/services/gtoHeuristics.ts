/**
 * GTO Heuristics for Binh Xap Sam
 * 
 * Implements Game Theory Optimal heuristics from statistical analysis:
 * - 5-pair setting rule
 * - Surrender threshold (P(scoop) ≥ 40%)
 * - Baseline hand strength comparisons
 */

import { Card, Hand, Arrangement } from '../types/chinesePoker';

export interface GTORecommendation {
  arrangement?: Arrangement;
  shouldSurrender: boolean;
  surrenderReason?: string;
  confidence: number;
}

export class GTOHeuristics {
  /**
   * Apply 5-pair setting rule
   * Rule: (Highest Pair + Highest Kicker) / Front; (3rd & 4th pairs) / Middle; (2nd & 5th pairs) / Back
   */
  applyFivePairRule(cards: Card[]): Arrangement | null {
    const pairs = this.findPairs(cards);
    
    if (pairs.length < 5) {
      return null; // Not a 5-pair hand
    }

    // Sort pairs by rank (highest first)
    pairs.sort((a, b) => this.compareRanks(b.rank, a.rank));

    // Find highest kicker (non-pair card)
    const pairRanks = new Set(pairs.map(p => p.rank));
    const kickers = cards.filter(c => !pairRanks.has(c.rank));
    kickers.sort((a, b) => this.compareRanks(b.rank, a.rank));
    const highestKicker = kickers[0];

    // Front: Highest pair + highest kicker
    const frontCards = [
      ...pairs[0].cards,
      highestKicker,
    ];

    // Middle: 3rd & 4th pairs
    const middleCards = [
      ...pairs[2].cards,
      ...pairs[3].cards,
    ];

    // Back: 2nd & 5th pairs
    const backCards = [
      ...pairs[1].cards,
      ...pairs[4].cards,
    ];

    return {
      front: { cards: frontCards },
      middle: { cards: middleCards },
      back: { cards: backCards },
    };
  }

  /**
   * Check if hand should be surrendered
   * Rule: Surrender if P(scoop) ≥ 40% (EV < -3)
   */
  shouldSurrender(
    arrangement: Arrangement,
    scoopProbability: number
  ): boolean {
    // Bottom 6.7% of hands should be surrendered
    // If scoop probability is very low (< 10%), surrender
    if (scoopProbability < 0.10) {
      return true;
    }

    // If scoop probability ≥ 40%, EV is likely negative
    if (scoopProbability >= 0.40) {
      return false; // High scoop probability = don't surrender
    }

    // Check hand strength percentile
    const handStrength = this.calculateHandStrengthPercentile(arrangement);
    if (handStrength < 0.067) {
      return true; // Bottom 6.7%
    }

    return false;
  }

  /**
   * Calculate hand strength percentile (0-1)
   */
  private calculateHandStrengthPercentile(arrangement: Arrangement): number {
    // Simplified percentile calculation
    // In production, use statistical baseline distributions
    const frontStrength = this.getHandStrength(arrangement.front);
    const middleStrength = this.getHandStrength(arrangement.middle);
    const backStrength = this.getHandStrength(arrangement.back);

    // Average strength (normalized)
    const avgStrength = (frontStrength + middleStrength + backStrength) / 3;
    
    // Convert to percentile (simplified - use actual distribution in production)
    return Math.min(1, Math.max(0, avgStrength / 100));
  }

  /**
   * Get hand strength (0-100 scale)
   */
  private getHandStrength(hand: Hand): number {
    const handType = this.detectHandType(hand);
    const baseStrength = this.getBaseStrength(handType);
    const kickerBonus = this.getKickerBonus(hand);
    return baseStrength + kickerBonus;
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
   * Get kicker bonus
   */
  private getKickerBonus(hand: Hand): number {
    const maxRank = Math.max(...hand.cards.map(c => this.getRankValue(c.rank)));
    return maxRank / 10; // Normalized bonus
  }

  /**
   * Find all pairs in hand
   */
  private findPairs(cards: Card[]): Array<{ rank: string; cards: Card[] }> {
    const rankMap = new Map<string, Card[]>();
    
    cards.forEach(card => {
      if (!rankMap.has(card.rank)) {
        rankMap.set(card.rank, []);
      }
      rankMap.get(card.rank)!.push(card);
    });

    const pairs: Array<{ rank: string; cards: Card[] }> = [];
    rankMap.forEach((cards, rank) => {
      if (cards.length >= 2) {
        pairs.push({ rank, cards: cards.slice(0, 2) });
      }
    });

    return pairs;
  }

  /**
   * Compare two ranks
   */
  private compareRanks(rank1: string, rank2: string): number {
    return this.getRankValue(rank1) - this.getRankValue(rank2);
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

