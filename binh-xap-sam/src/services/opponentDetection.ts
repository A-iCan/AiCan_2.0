/**
 * Phase 6B: Opponent Detection System
 * 
 * Pattern recognition for opponent strategies
 * Adaptive play based on opponent tendencies
 * 
 * Implements player archetype detection and counter-strategies
 */

import { Card, Arrangement } from '../types/chinesePoker';

export interface OpponentProfile {
  playerId: string;
  archetype: PlayerArchetype;
  tendencies: OpponentTendencies;
  gamesPlayed: number;
  lastUpdated: Date;
}

export type PlayerArchetype = 
  | 'royalty-chaser'      // Over-values high-royalty hands, accepts excessive foul risk
  | 'conservative-setter' // Pathologically risk-averse, weak front hands
  | 'front-hand-gambler'  // Over-values front pairs, weakens 5-card hands
  | 'pattern-setter'      // Rigid, formulaic, predictable
  | 'unknown';            // Not enough data

export interface OpponentTendencies {
  pairSplitFrequency: number;        // 0-1: Frequency of splitting pairs
  royaltyChaseFrequency: number;     // 0-1: Frequency of chasing royalties
  frontHandAggression: number;       // 0-1: Aggressiveness in front hand
  foulRate: number;                  // 0-1: Historical foul rate
  averageFrontStrength: number;       // Average front hand strength
  averageMiddleStrength: number;      // Average middle hand strength
  averageBackStrength: number;       // Average back hand strength
}

export interface CounterStrategy {
  arrangement: Arrangement;
  strategy: string;
  reasoning: string;
  expectedEVImprovement: number;
}

export class OpponentDetectionSystem {
  private profiles: Map<string, OpponentProfile> = new Map();

  /**
   * Update opponent profile based on observed arrangement
   */
  updateProfile(
    playerId: string,
    arrangement: Arrangement,
    gameResult?: { won: boolean; scooped: boolean; fouled: boolean }
  ): void {
    const existing = this.profiles.get(playerId) || this.createDefaultProfile(playerId);
    
    // Analyze arrangement to detect tendencies
    const tendencies = this.analyzeArrangement(arrangement, existing.tendencies);
    
    // Update archetype based on tendencies
    const archetype = this.detectArchetype(tendencies);
    
    // Update profile
    this.profiles.set(playerId, {
      ...existing,
      archetype,
      tendencies,
      gamesPlayed: existing.gamesPlayed + 1,
      lastUpdated: new Date(),
    });
  }

  /**
   * Get counter-strategy for opponent
   */
  getCounterStrategy(
    playerId: string,
    ourCards: Card[]
  ): CounterStrategy | null {
    const profile = this.profiles.get(playerId);
    
    if (!profile || profile.archetype === 'unknown') {
      return null; // Not enough data
    }

    // Generate counter-strategy based on archetype
    switch (profile.archetype) {
      case 'royalty-chaser':
        return this.counterRoyaltyChaser(ourCards, profile);
      case 'conservative-setter':
        return this.counterConservativeSetter(ourCards, profile);
      case 'front-hand-gambler':
        return this.counterFrontHandGambler(ourCards, profile);
      case 'pattern-setter':
        return this.counterPatternSetter(ourCards, profile);
      default:
        return null;
    }
  }

  /**
   * Counter-strategy vs. Royalty Chaser
   * Strategy: Build robust, medium-strength hands (trap setting)
   */
  private counterRoyaltyChaser(
    cards: Card[],
    profile: OpponentProfile
  ): CounterStrategy {
    // Royalty chasers over-value high-royalty hands and accept foul risk
    // Counter: Build balanced, medium-strength hands that beat their weak arrangements
    // Focus on consistent wins rather than scoop attempts

    // Strategy: Avoid high pairs in front (they'll try to beat high pairs)
    // Instead, build medium-strength hands across all three (pairs in middle/back)
    // Goal: Win 2/3 hands consistently while they try to scoop and fail

    // Sort cards by strength
    const cardsByStrength = [...cards].sort((a, b) =>
      this.getRankValue(b.rank) - this.getRankValue(a.rank)
    );

    // Find pairs for middle and back
    const ranks = cards.map(c => c.rank);
    const rankCounts = new Map<string, Card[]>();
    cards.forEach(c => {
      if (!rankCounts.has(c.rank)) rankCounts.set(c.rank, []);
      rankCounts.get(c.rank)!.push(c);
    });

    const pairs = Array.from(rankCounts.values()).filter(c => c.length >= 2);

    // Build arrangement: weak-medium front, strong pairs in middle/back
    const frontCards = cards.slice(0, 3); // Keep weak cards for front
    const middleCards = pairs.length > 0
      ? pairs[0] // Use first pair for middle
      : cardsByStrength.slice(3, 8);
    const backCards = pairs.length > 1
      ? pairs[1] // Use second pair for back
      : cardsByStrength.slice(8, 13);

    // Ensure we have exactly the right number of cards
    const finalMiddle = middleCards.length >= 5 ? middleCards.slice(0, 5) : middleCards;
    const finalBack = backCards.length >= 5 ? backCards.slice(0, 5) : backCards;
    const finalFront = frontCards.length >= 3 ? frontCards.slice(0, 3) : frontCards;

    return {
      arrangement: {
        front: { cards: finalFront },
        middle: { cards: finalMiddle },
        back: { cards: finalBack },
      },
      strategy: 'balanced-medium-strength',
      reasoning: 'Royalty chaser will have weak arrangements due to foul risk. Build consistent medium-strength hands to win 2/3 hands consistently.',
      expectedEVImprovement: 0.5,
    };
  }

  /**
   * Counter-strategy vs. Conservative Setter
   * Strategy: Aggressive front-hand strategy (split pairs liberally)
   */
  private counterConservativeSetter(
    cards: Card[],
    profile: OpponentProfile
  ): CounterStrategy {
    // Conservative setters have weak front hands
    // Counter: Split pairs liberally to maximize front hand strength
    // Exploit their weak front by winning front consistently

    // Sort cards by strength (high to low)
    const cardsByStrength = [...cards].sort((a, b) =>
      this.getRankValue(b.rank) - this.getRankValue(a.rank)
    );

    // Find all pairs and high cards
    const rankCounts = new Map<string, Card[]>();
    cards.forEach(c => {
      if (!rankCounts.has(c.rank)) rankCounts.set(c.rank, []);
      rankCounts.get(c.rank)!.push(c);
    });

    const pairs = Array.from(rankCounts.values())
      .filter(c => c.length >= 2)
      .sort((a, b) => this.getRankValue(b[0].rank) - this.getRankValue(a[0].rank));

    // Strategy: Put strongest pairs in FRONT (opposite of royalty chaser)
    // Build aggressive front hand from:
    // 1. Strongest pair if available
    // 2. Highest remaining cards to make 3-card hand as strong as possible
    let frontCards: Card[] = [];
    const remainingForMiddleBack = [...cards];

    // Allocate highest pair to front if we have it
    if (pairs.length > 0) {
      const strongestPair = pairs[0];
      frontCards.push(strongestPair[0], strongestPair[1]);
      // Remove pair from remaining
      remainingForMiddleBack.splice(
        remainingForMiddleBack.findIndex(c => c.suit === strongestPair[0].suit && c.rank === strongestPair[0].rank),
        1
      );
      remainingForMiddleBack.splice(
        remainingForMiddleBack.findIndex(c => c.suit === strongestPair[1].suit && c.rank === strongestPair[1].rank),
        1
      );

      // Add one more high card to make 3-card front hand
      const nextCard = remainingForMiddleBack.reduce((max, c) =>
        this.getRankValue(c.rank) > this.getRankValue(max.rank) ? c : max
      );
      frontCards.push(nextCard);
      remainingForMiddleBack.splice(remainingForMiddleBack.indexOf(nextCard), 1);
    } else {
      // No pairs - just take strongest 3 cards for front
      frontCards = cardsByStrength.slice(0, 3);
      remainingForMiddleBack.splice(0, 3);
    }

    // Middle: Allocate remaining strong cards (or second pair if available)
    let middleCards: Card[] = [];
    const remainingByStrength = remainingForMiddleBack.sort((a, b) =>
      this.getRankValue(b.rank) - this.getRankValue(a.rank)
    );

    // If we have a second pair, use it for middle
    if (pairs.length > 1) {
      const secondPair = pairs[1];
      middleCards.push(secondPair[0], secondPair[1]);
      remainingByStrength.splice(
        remainingByStrength.findIndex(c => c.suit === secondPair[0].suit && c.rank === secondPair[0].rank),
        1
      );
      remainingByStrength.splice(
        remainingByStrength.findIndex(c => c.suit === secondPair[1].suit && c.rank === secondPair[1].rank),
        1
      );
    }

    // Fill remaining slots with highest cards
    middleCards.push(...remainingByStrength.slice(0, Math.max(0, 5 - middleCards.length)));
    remainingByStrength.splice(0, Math.max(0, 5 - (pairs.length > 1 ? 2 : 0)));

    // Back: Get whatever is left
    const backCards = remainingByStrength.slice(0, 5);

    // Ensure correct sizes
    const finalFront = frontCards.slice(0, 3);
    const finalMiddle = middleCards.slice(0, 5);
    const finalBack = backCards.slice(0, 5);

    return {
      arrangement: {
        front: { cards: finalFront },
        middle: { cards: finalMiddle },
        back: { cards: finalBack },
      },
      strategy: 'aggressive-front-pair-splitting',
      reasoning: 'Conservative setter has weak front hands. Allocate strongest pairs to front, split remaining cards to maximize front hand strength and win front consistently.',
      expectedEVImprovement: 0.8,
    };
  }

  /**
   * Counter-strategy vs. Front-Hand Gambler
   * Strategy: Concede front, maximize middle/back strength
   */
  private counterFrontHandGambler(
    cards: Card[],
    profile: OpponentProfile
  ): CounterStrategy {
    // Front-hand gamblers over-value front pairs, weakening 5-card hands
    // Counter: Concede front, maximize middle/back strength
    // Win 2/3 hands (middle + back) consistently
    
    return {
      arrangement: {
        front: { cards: cards.slice(0, 3) },
        middle: { cards: cards.slice(3, 8) },
        back: { cards: cards.slice(8, 13) },
      },
      strategy: 'concede-front-maximize-back',
      reasoning: 'Front-hand gambler will have strong front but weak middle/back. Concede front, maximize middle/back to win 2/3 hands.',
      expectedEVImprovement: 0.6,
    };
  }

  /**
   * Counter-strategy vs. Pattern Setter
   * Strategy: Observe pattern, set direct counter
   */
  private counterPatternSetter(
    cards: Card[],
    profile: OpponentProfile
  ): CounterStrategy {
    // Pattern setters are rigid and predictable
    // Counter: Observe their pattern and set direct counter
    
    return {
      arrangement: {
        front: { cards: cards.slice(0, 3) },
        middle: { cards: cards.slice(3, 8) },
        back: { cards: cards.slice(8, 13) },
      },
      strategy: 'pattern-counter',
      reasoning: 'Pattern setter is predictable. Set arrangement that directly counters their observed pattern.',
      expectedEVImprovement: 1.0,
    };
  }

  /**
   * Analyze arrangement to detect tendencies
   */
  private analyzeArrangement(
    arrangement: Arrangement,
    existingTendencies: OpponentTendencies
  ): OpponentTendencies {
    // Calculate hand strengths
    const frontStrength = this.calculateHandStrength(arrangement.front);
    const middleStrength = this.calculateHandStrength(arrangement.middle);
    const backStrength = this.calculateHandStrength(arrangement.back);

    // Detect pair splitting (if front has pair and middle/back also have pairs)
    const frontHasPair = this.hasPair(arrangement.front);
    const middleHasPair = this.hasPair(arrangement.middle);
    const backHasPair = this.hasPair(arrangement.back);
    const pairSplitFrequency = (frontHasPair && (middleHasPair || backHasPair)) ? 1 : 0;

    // Detect royalty chasing (strong back hand with weak front/middle)
    const royaltyChaseFrequency = (backStrength > 70 && frontStrength < 30) ? 1 : 0;

    // Calculate front hand aggression (strength relative to middle/back)
    const frontHandAggression = frontStrength / Math.max(middleStrength, backStrength, 1);

    // Update tendencies (weighted average with existing)
    const weight = 0.3; // New observation weight
    return {
      pairSplitFrequency: existingTendencies.pairSplitFrequency * (1 - weight) + pairSplitFrequency * weight,
      royaltyChaseFrequency: existingTendencies.royaltyChaseFrequency * (1 - weight) + royaltyChaseFrequency * weight,
      frontHandAggression: existingTendencies.frontHandAggression * (1 - weight) + frontHandAggression * weight,
      foulRate: existingTendencies.foulRate, // Updated separately
      averageFrontStrength: existingTendencies.averageFrontStrength * (1 - weight) + frontStrength * weight,
      averageMiddleStrength: existingTendencies.averageMiddleStrength * (1 - weight) + middleStrength * weight,
      averageBackStrength: existingTendencies.averageBackStrength * (1 - weight) + backStrength * weight,
    };
  }

  /**
   * Detect archetype from tendencies
   */
  private detectArchetype(tendencies: OpponentTendencies): PlayerArchetype {
    // Royalty chaser: High royalty chase frequency, high foul rate
    if (tendencies.royaltyChaseFrequency > 0.6 && tendencies.foulRate > 0.15) {
      return 'royalty-chaser';
    }

    // Conservative setter: Low front strength, low pair split frequency
    if (tendencies.averageFrontStrength < 20 && tendencies.pairSplitFrequency < 0.3) {
      return 'conservative-setter';
    }

    // Front-hand gambler: High front aggression, weak middle/back
    if (tendencies.frontHandAggression > 1.2 && tendencies.averageMiddleStrength < 40) {
      return 'front-hand-gambler';
    }

    // Pattern setter: Low variance in tendencies (predictable)
    const variance = this.calculateTendencyVariance(tendencies);
    if (variance < 0.1) {
      return 'pattern-setter';
    }

    return 'unknown';
  }

  /**
   * Calculate tendency variance (for pattern detection)
   */
  private calculateTendencyVariance(tendencies: OpponentTendencies): number {
    // Simplified variance calculation
    const values = [
      tendencies.pairSplitFrequency,
      tendencies.royaltyChaseFrequency,
      tendencies.frontHandAggression,
    ];
    const mean = values.reduce((a, b) => a + b, 0) / values.length;
    const variance = values.reduce((sum, v) => sum + Math.pow(v - mean, 2), 0) / values.length;
    return variance;
  }

  /**
   * Check if hand has a pair
   */
  private hasPair(hand: { cards: Card[] }): boolean {
    const ranks = hand.cards.map(c => c.rank);
    const rankCounts = new Map<string, number>();
    ranks.forEach(r => rankCounts.set(r, (rankCounts.get(r) || 0) + 1));
    return Array.from(rankCounts.values()).some(count => count >= 2);
  }

  /**
   * Calculate hand strength
   */
  private calculateHandStrength(hand: { cards: Card[] }): number {
    // Simplified strength calculation
    return hand.cards.reduce((sum, card) => {
      const rankValue = this.getRankValue(card.rank);
      return sum + rankValue;
    }, 0);
  }

  /**
   * Get rank value
   */
  private getRankValue(rank: string): number {
    const values: Record<string, number> = {
      'A': 14, 'K': 13, 'Q': 12, 'J': 11,
      '10': 10, '9': 9, '8': 8, '7': 7, '6': 6,
      '5': 5, '4': 4, '3': 3, '2': 2,
    };
    return values[rank] || 0;
  }

  /**
   * Create default profile
   */
  private createDefaultProfile(playerId: string): OpponentProfile {
    return {
      playerId,
      archetype: 'unknown',
      tendencies: {
        pairSplitFrequency: 0.5,
        royaltyChaseFrequency: 0.3,
        frontHandAggression: 0.8,
        foulRate: 0.05,
        averageFrontStrength: 30,
        averageMiddleStrength: 50,
        averageBackStrength: 60,
      },
      gamesPlayed: 0,
      lastUpdated: new Date(),
    };
  }

  /**
   * Get opponent profile
   */
  getProfile(playerId: string): OpponentProfile | null {
    return this.profiles.get(playerId) || null;
  }
}

