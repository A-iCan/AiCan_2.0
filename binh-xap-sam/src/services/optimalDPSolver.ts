/**
 * Phase 6A Optimal Dynamic Programming Solver for Binh Xap Sam
 * 
 * Replaces greedy algorithm with EV-based global optimization.
 * Implements Monte Carlo simulation for EV estimation.
 * 
 * Goal: Improve BSX ROI from -87.42% to -65% (22pp improvement)
 * 
 * @module services/optimalDPSolver
 */

import { Card, Hand, Arrangement } from '../types/chinesePoker';

/**
 * Expected Value calculation result
 */
export interface EVResult {
  ev: number;
  arrangement: Arrangement;
  scoopProbability: number;
  foulProbability: number;
  confidence: number; // 0-1, based on simulation sample size
}

/**
 * Configuration for EV calculation
 */
export interface EVConfig {
  numSimulations?: number; // Monte Carlo simulations (default: 10000)
  opponentCount?: number; // Number of opponents (default: 3 for 4-player)
  timeBudgetMs?: number; // Max time for calculation (default: 2000ms)
}

/**
 * Optimal DP Solver - EV-based global optimization
 */
export class OptimalDPSolver {
  private readonly defaultSimulations = 10000;
  private readonly defaultOpponentCount = 3;
  private readonly defaultTimeBudgetMs = 2000;

  /**
   * Calculate EV for a given arrangement
   * Uses Monte Carlo simulation with 1-6 scoring system
   */
  async calculateEV(
    arrangement: Arrangement,
    config: EVConfig = {},
    playerCards?: Card[] // CRITICAL FIX: Track player cards to exclude from opponent simulation
  ): Promise<EVResult> {
    const {
      numSimulations = this.defaultSimulations,
      opponentCount = this.defaultOpponentCount,
      timeBudgetMs = this.defaultTimeBudgetMs,
    } = config;

    // Extract player cards from arrangement if not provided
    const usedCards = playerCards || [
      ...arrangement.front.cards,
      ...arrangement.middle.cards,
      ...arrangement.back.cards,
    ];

    const startTime = Date.now();
    let simulations = 0;
    let totalEV = 0;
    let scoopCount = 0;
    let foulCount = 0;

    // Monte Carlo simulation
    while (simulations < numSimulations && Date.now() - startTime < timeBudgetMs) {
      const result = this.simulateGame(arrangement, opponentCount, usedCards);
      totalEV += result.ev;
      if (result.scoop) scoopCount++;
      if (result.foul) foulCount++;
      simulations++;
    }

    const avgEV = totalEV / simulations;
    const scoopProbability = scoopCount / simulations;
    const foulProbability = foulCount / simulations;
    const confidence = Math.min(1, simulations / numSimulations);

    return {
      ev: avgEV,
      arrangement,
      scoopProbability,
      foulProbability,
      confidence,
    };
  }

  /**
   * Simulate a single game outcome
   */
  private simulateGame(
    arrangement: Arrangement,
    opponentCount: number,
    playerCards: Card[] // CRITICAL FIX: Exclude player cards from opponent deck
  ): {
    ev: number;
    scoop: boolean;
    foul: boolean;
  } {
    // Check for foul (catastrophic penalty)
    if (this.isFoul(arrangement)) {
      return {
        ev: -18, // Catastrophic penalty in 4-player game
        scoop: false,
        foul: true,
      };
    }

    // Generate random opponent arrangements from remaining deck
    const opponentArrangements = Array.from({ length: opponentCount }, () =>
      this.generateRandomOpponentArrangement(playerCards)
    );

    // Calculate scores vs each opponent
    let totalScore = 0;
    let wins = 0;

    for (const opponent of opponentArrangements) {
      const score = this.compareArrangements(arrangement, opponent);
      totalScore += score;
      if (score === 6) wins++;
    }

    const scoop = wins === opponentCount;
    const ev = totalScore / opponentCount; // Average EV per opponent

    return { ev, scoop, foul: false };
  }

  /**
   * Check if arrangement is a foul (Back < Middle < Front)
   */
  private isFoul(arrangement: Arrangement): boolean {
    const frontStrength = this.calculateHandStrength(arrangement.front);
    const middleStrength = this.calculateHandStrength(arrangement.middle);
    const backStrength = this.calculateHandStrength(arrangement.back);

    return !(backStrength >= middleStrength && middleStrength >= frontStrength);
  }

  /**
   * Calculate hand strength (higher = stronger)
   */
  private calculateHandStrength(hand: Hand): number {
    // Simplified strength calculation
    // In production, this should use full Chinese Poker hand ranking
    const handType = this.getHandType(hand);
    const baseStrength = this.getBaseStrength(handType);
    const kickerStrength = this.getKickerStrength(hand);
    return baseStrength + kickerStrength;
  }

  /**
   * Get hand type (pair, two-pair, flush, etc.)
   */
  private getHandType(hand: Hand): string {
    // Simplified - implement full Chinese Poker hand detection
    const ranks = hand.cards.map(c => c.rank);
    const suits = hand.cards.map(c => c.suit);
    
    const rankCounts = new Map<string, number>();
    ranks.forEach(r => rankCounts.set(r, (rankCounts.get(r) || 0) + 1));
    
    const suitCounts = new Map<string, number>();
    suits.forEach(s => suitCounts.set(s, (suitCounts.get(s) || 0) + 1));
    
    const maxSuitCount = Math.max(...Array.from(suitCounts.values()));
    const pairCount = Array.from(rankCounts.values()).filter(c => c === 2).length;
    
    if (maxSuitCount >= 5) return 'flush';
    if (pairCount >= 2) return 'two-pair';
    if (pairCount === 1) return 'pair';
    return 'high-card';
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
    // Simplified - sum of card ranks
    return hand.cards.reduce((sum, card) => sum + this.getRankValue(card.rank), 0) / 100;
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

  /**
   * Compare two arrangements (1-6 scoring system)
   */
  private compareArrangements(our: Arrangement, opponent: Arrangement): number {
    let score = 0;
    
    // Front hand comparison (1 unit)
    if (this.compareHands(our.front, opponent.front) > 0) score += 1;
    
    // Middle hand comparison (1 unit)
    if (this.compareHands(our.middle, opponent.middle) > 0) score += 1;
    
    // Back hand comparison (1 unit)
    if (this.compareHands(our.back, opponent.back) > 0) score += 1;
    
    // Scoop bonus (3 units) - win all three hands
    if (score === 3) score += 3;
    
    return score;
  }

  /**
   * Compare two hands (returns >0 if hand1 > hand2)
   */
  private compareHands(hand1: Hand, hand2: Hand): number {
    const strength1 = this.calculateHandStrength(hand1);
    const strength2 = this.calculateHandStrength(hand2);
    return strength1 - strength2;
  }

  /**
   * Generate random opponent arrangement (for simulation)
   * CRITICAL FIX: Exclude player cards from opponent deck
   */
  private generateRandomOpponentArrangement(playerCards: Card[]): Arrangement {
    // Get remaining deck (52 cards - player's 13 cards = 39 cards)
    const allCards = this.generateAllCards();
    const remainingCards = allCards.filter(
      card => !playerCards.some(
        pc => pc.suit === card.suit && pc.rank === card.rank
      )
    );
    
    // Shuffle remaining deck
    const shuffled = this.shuffleArray(remainingCards);
    
    // Generate random arrangement from remaining cards
    return {
      front: { cards: shuffled.slice(0, 3) },
      middle: { cards: shuffled.slice(3, 8) },
      back: { cards: shuffled.slice(8, 13) },
    };
  }

  /**
   * Generate all 52 cards
   */
  private generateAllCards(): Card[] {
    const suits = ['♠', '♥', '♦', '♣'];
    const ranks = ['A', 'K', 'Q', 'J', '10', '9', '8', '7', '6', '5', '4', '3', '2'];
    const cards: Card[] = [];
    
    for (const suit of suits) {
      for (const rank of ranks) {
        cards.push({ suit, rank });
      }
    }
    
    return cards;
  }

  /**
   * Shuffle array (Fisher-Yates)
   */
  private shuffleArray<T>(array: T[]): T[] {
    const shuffled = [...array];
    for (let i = shuffled.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
    }
    return shuffled;
  }

  /**
   * Find optimal arrangement using DP with EV optimization
   */
  async findOptimalArrangement(
    cards: Card[],
    config: EVConfig = {}
  ): Promise<EVResult> {
    if (cards.length !== 13) {
      throw new Error('Must provide exactly 13 cards');
    }

    // Generate all valid arrangements
    const arrangements = this.generateAllArrangements(cards);
    
    // Calculate EV for each arrangement
    const evResults: EVResult[] = [];
    const startTime = Date.now();
    const { timeBudgetMs = this.defaultTimeBudgetMs } = config;

    for (const arrangement of arrangements) {
      if (Date.now() - startTime >= timeBudgetMs) break;
      
      const evResult = await this.calculateEV(arrangement, {
        ...config,
        numSimulations: Math.floor((config.numSimulations || this.defaultSimulations) / arrangements.length),
      }, cards); // CRITICAL FIX: Pass player cards to exclude from simulation
      evResults.push(evResult);
    }

    // Return arrangement with highest EV
    if (evResults.length === 0) {
      throw new Error('Failed to generate any valid arrangements');
    }
    evResults.sort((a, b) => b.ev - a.ev);
    return evResults[0];
  }

  /**
   * Generate all valid arrangements (3-5-5 structure)
   * PERFORMANCE FIX: Limit combinations to prevent timeout
   */
  private generateAllArrangements(cards: Card[]): Arrangement[] {
    const arrangements: Arrangement[] = [];
    
    // Generate combinations of 3 cards for front (C(13,3) = 286)
    const frontCombos = this.combinations(cards, 3);
    
    // Limit to top 20 front combinations by card strength (performance optimization)
    const sortedFrontCombos = frontCombos
      .map(combo => ({
        combo,
        strength: combo.reduce((sum, card) => sum + this.getRankValue(card.rank), 0),
      }))
      .sort((a, b) => b.strength - a.strength)
      .slice(0, 20)
      .map(item => item.combo);
    
    for (const frontCards of sortedFrontCombos) {
      const remainingCards = cards.filter(c => 
        !frontCards.some(fc => fc.suit === c.suit && fc.rank === c.rank)
      );
      
      // Generate combinations of 5 cards for middle (C(10,5) = 252)
      const middleCombos = this.combinations(remainingCards, 5);
      
      // Limit to top 10 middle combinations (performance optimization)
      const sortedMiddleCombos = middleCombos
        .map(combo => ({
          combo,
          strength: combo.reduce((sum, card) => sum + this.getRankValue(card.rank), 0),
        }))
        .sort((a, b) => b.strength - a.strength)
        .slice(0, 10)
        .map(item => item.combo);
      
      for (const middleCards of sortedMiddleCombos) {
        const backCards = remainingCards.filter(c => 
          !middleCards.some(mc => mc.suit === c.suit && mc.rank === c.rank)
        );
        
        arrangements.push({
          front: { cards: frontCards },
          middle: { cards: middleCards },
          back: { cards: backCards },
        });
      }
    }
    
    return arrangements; // Max 20 * 10 = 200 arrangements (was 72,072)
  }

  /**
   * Generate combinations (n choose k)
   */
  private combinations<T>(array: T[], k: number): T[][] {
    if (k === 0) return [[]];
    if (k > array.length) return [];
    
    const result: T[][] = [];
    
    for (let i = 0; i <= array.length - k; i++) {
      const head = array[i];
      const tail = array.slice(i + 1);
      const tailCombos = this.combinations(tail, k - 1);
      
      for (const combo of tailCombos) {
        result.push([head, ...combo]);
      }
    }
    
    return result;
  }
}

