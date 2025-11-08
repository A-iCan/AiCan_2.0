/**
 * Hand Evaluator Service - SOLID Principles Refactor
 * 
 * Implements IEvaluator interface for hand strength calculation.
 * Single Responsibility: Evaluate hand strength and type.
 * 
 * @module services/HandEvaluator
 */

import { Card, Hand } from '../types/chinesePoker';
import { getRankValue, ROYAL_FLUSH_RANKS } from './GameConstants';
import { HandEvaluationCache } from './HandEvaluationCache';

/**
 * Interface for hand evaluation (Dependency Inversion Principle)
 */
export interface IEvaluator {
  /**
   * Calculate hand strength (higher = stronger)
   */
  calculateHandStrength(hand: Hand): number;

  /**
   * Get hand type classification
   */
  getHandType(hand: Hand): string;

  /**
   * Compare two hands (returns >0 if hand1 > hand2)
   */
  compareHands(hand1: Hand, hand2: Hand): number;

  /**
   * Evaluate a hand of cards
   */
  evaluate(cards: Card[]): Hand;

  /**
   * Get the rank of a hand
   */
  getHandRank(hand: Hand): number;

  /**
   * Get the value of a rank
   */
  getRankValue(rank: string): number;
}

/**
 * Hand Evaluator Implementation
 * 
 * Single Responsibility: Hand evaluation logic only
 */
export class HandEvaluator implements IEvaluator {
  private readonly handEvaluationCache: HandEvaluationCache;

  constructor() {
    this.handEvaluationCache = new HandEvaluationCache();
  }

  /**
   * Evaluate a hand of cards
   */
  evaluate(cards: Card[]): Hand {
    const key = this.handEvaluationCache.getCacheKey(cards);
    const cachedHand = this.handEvaluationCache.get(key);

    if (cachedHand) {
      return cachedHand;
    }

    const hand: Hand = { cards };
    this.handEvaluationCache.set(key, hand);
    return hand;
  }

  /**
   * Calculate hand strength (higher = stronger)
   */
  calculateHandStrength(hand: Hand): number {
    const handType = this.getHandType(hand);
    const baseStrength = this.getBaseStrength(handType);
    const kickerStrength = this.getKickerStrength(hand);
    return baseStrength + kickerStrength;
  }

  /**
   * Get hand type (pair, two-pair, flush, etc.)
   */
  getHandType(hand: Hand): string {
    // Handle empty hands (during arrangement scoring)
    if (!hand.cards || hand.cards.length === 0) {
      return 'high-card';
    }

    const ranks = hand.cards.map(c => c.rank);
    const suits = hand.cards.map(c => c.suit);
    
    const rankCounts = new Map<string, number>();
    ranks.forEach(r => rankCounts.set(r, (rankCounts.get(r) || 0) + 1));
    
    const suitCounts = new Map<string, number>();
    suits.forEach(s => suitCounts.set(s, (suitCounts.get(s) || 0) + 1));
    
    const maxSuitCount = Math.max(...Array.from(suitCounts.values()));
    const pairCount = Array.from(rankCounts.values()).filter(c => c === 2).length;
    const threeOfAKind = Array.from(rankCounts.values()).filter(c => c === 3).length;
    const fourOfAKind = Array.from(rankCounts.values()).filter(c => c === 4).length;
    
    // Check for straight flush and royal flush
    if (this.isStraight(ranks) && maxSuitCount >= 5) {
      if (this.isRoyalFlush(ranks, suits)) return 'royal-flush';
      return 'straight-flush';
    }
    
    if (fourOfAKind > 0) return 'four-of-a-kind';
    if (threeOfAKind > 0 && pairCount > 0) return 'full-house';
    if (maxSuitCount >= 5) return 'flush';
    if (this.isStraight(ranks)) return 'straight';
    if (threeOfAKind > 0) return 'three-of-a-kind';
    if (pairCount >= 2) return 'two-pair';
    if (pairCount === 1) return 'pair';
    return 'high-card';
  }

  /**
   * Compare two hands (returns >0 if hand1 > hand2)
   */
  compareHands(hand1: Hand, hand2: Hand): number {
    const strength1 = this.calculateHandStrength(hand1);
    const strength2 = this.calculateHandStrength(hand2);
    return strength1 - strength2;
  }

  /**
   * Get the rank of a hand
   */
  getHandRank(hand: Hand): number {
    return this.getBaseStrength(this.getHandType(hand));
  }

  /**
   * Get the value of a rank
   */
  getRankValue(rank: string): number {
    return getRankValue(rank);
  }

  /**
   * Get base strength for hand type
   */
  private getBaseStrength(handType: string): number {
    const strengths: Record<string, number> = {
      'high-card': 1,
      'pair': 10,
      'two-pair': 20,
      'three-of-a-kind': 30,
      'straight': 40,
      'flush': 50,
      'full-house': 60,
      'four-of-a-kind': 70,
      'straight-flush': 80,
      'royal-flush': 100,
    };
    return strengths[handType] || 1;
  }

  /**
   * Get kicker strength
   */
  private getKickerStrength(hand: Hand): number {
    return hand.cards.reduce((sum, card) => sum + getRankValue(card.rank), 0) / 100;
  }

  /**
   * Check if hand is a straight
   */
  private isStraight(ranks: string[]): boolean {
    const rankValues = ranks.map(r => getRankValue(r)).sort((a, b) => a - b);
    
    // Check for A-2-3-4-5 (wheel straight)
    if (rankValues.includes(14) && rankValues.includes(2) && 
        rankValues.includes(3) && rankValues.includes(4) && rankValues.includes(5)) {
      return true;
    }
    
    // Check for regular straight
    for (let i = 0; i < rankValues.length - 4; i++) {
      let consecutive = true;
      for (let j = 1; j < 5; j++) {
        if (rankValues[i + j] !== rankValues[i] + j) {
          consecutive = false;
          break;
        }
      }
      if (consecutive) return true;
    }
    
    return false;
  }

  /**
   * Check if hand is a royal flush
   */
  private isRoyalFlush(ranks: string[], suits: string[]): boolean {
    const hasAllRoyalRanks = ROYAL_FLUSH_RANKS.every(rank => ranks.includes(rank));
    
    if (!hasAllRoyalRanks) return false;
    
    // Check if all royal cards are same suit
    const suitCounts = new Map<string, number>();
    suits.forEach(s => suitCounts.set(s, (suitCounts.get(s) || 0) + 1));
    const maxSuitCount = Math.max(...Array.from(suitCounts.values()));
    
    return maxSuitCount >= 5;
  }
}
