/**
 * Hand Permutation Service - SOLID Principles Refactor
 * 
 * Single Responsibility: Generate all valid hand arrangements (3-5-5 structure).
 * Open/Closed Principle: Can be extended with different permutation strategies.
 * 
 * @module services/HandPermutationService
 */

import { Card, Arrangement } from '../types/chinesePoker';
import { IEvaluator } from './HandEvaluator';
import { DEFAULT_PERMUTATION_LIMITS, GAME_CONSTANTS } from './GameConstants';
import { HandStrengthCalculator } from './HandStrengthCalculator';
import { SuitDistributionAnalyzer } from './SuitDistributionAnalyzer';

/**
 * Configuration for arrangement generation
 */
export interface PermutationConfig {
  maxFrontCombinations?: number; // Limit front combinations for performance (default: 20)
  maxMiddleCombinations?: number; // Limit middle combinations for performance (default: 10)
}

/**
 * Hand Permutation Service
 *
 * Single Responsibility Principle: Only responsible for generating arrangements
 * Improved with intelligent limiting using hand strength and suit diversity scoring
 */
export class HandPermutationService {
  private readonly defaultMaxFront = DEFAULT_PERMUTATION_LIMITS.MAX_FRONT_COMBINATIONS;
  private readonly defaultMaxMiddle = DEFAULT_PERMUTATION_LIMITS.MAX_MIDDLE_COMBINATIONS;
  private readonly strengthCalculator: HandStrengthCalculator;
  private readonly suitAnalyzer: SuitDistributionAnalyzer;

  constructor(private readonly evaluator: IEvaluator) {
    this.strengthCalculator = new HandStrengthCalculator(evaluator);
    this.suitAnalyzer = new SuitDistributionAnalyzer();
  }

  /**
   * Generate all valid arrangements (3-5-5 structure)
   * 
   * PERFORMANCE OPTIMIZATION: Limits combinations to prevent timeout
   * 
   * @param cards 13 cards to arrange
   * @param config Optional configuration for limiting combinations
   * @returns Array of valid arrangements
   */
  generateAllArrangements(
    cards: Card[],
    config: PermutationConfig = {}
  ): Arrangement[] {
    // Guard: Prevent undefined .length crash (P0 fix)
    if (!cards || !Array.isArray(cards)) {
      throw new Error(`Invalid cards input: expected array, received ${typeof cards}`);
    }
    
    if (cards.length !== GAME_CONSTANTS.CARDS_PER_PLAYER) {
      throw new Error(`Must provide exactly ${GAME_CONSTANTS.CARDS_PER_PLAYER} cards`);
    }

    const {
      maxFrontCombinations = this.defaultMaxFront,
      maxMiddleCombinations = this.defaultMaxMiddle,
    } = config;

    const arrangements: Arrangement[] = [];
    
    // Generate combinations for front hand
    const frontCombos = this.combinations(cards, GAME_CONSTANTS.FRONT_HAND_SIZE);
    
    // Limit to top N front combinations by intelligent scoring (performance optimization)
    // Score = 60% hand strength + 40% suit diversity
    const sortedFrontCombos = frontCombos
      .map((combo) => {
        const arrangement = {
          front: { cards: combo },
          middle: { cards: [] }, // Will fill in middle later
          back: { cards: [] }, // Will fill in back later
        };
        const strength = this.strengthCalculator.calculateArrangementStrength(
          arrangement
        );
        const suitDiversity = this.suitAnalyzer.calculateSuitDiversity(
          arrangement
        );
        // Weighted score: 60% strength + 40% suit diversity
        const score = strength * 0.6 + suitDiversity * 0.4;
        return { combo, score };
      })
      .sort((a, b) => b.score - a.score)
      .slice(0, maxFrontCombinations)
      .map((item) => item.combo);
    
    for (const frontCards of sortedFrontCombos) {
      const remainingCards = cards.filter(c => 
        !frontCards.some(fc => fc.suit === c.suit && fc.rank === c.rank)
      );
      
      // Generate combinations for middle hand
      const middleCombos = this.combinations(remainingCards, GAME_CONSTANTS.MIDDLE_HAND_SIZE);
      
      // Limit to top N middle combinations by intelligent scoring (performance optimization)
      // Score = 60% hand strength + 40% suit diversity
      const sortedMiddleCombos = middleCombos
        .map((combo) => {
          const arrangement = {
            front: { cards: frontCards },
            middle: { cards: combo },
            back: { cards: [] }, // Will fill in back later
          };
          const strength = this.strengthCalculator.calculateArrangementStrength(
            arrangement
          );
          const suitDiversity = this.suitAnalyzer.calculateSuitDiversity(
            arrangement
          );
          // Weighted score: 60% strength + 40% suit diversity
          const score = strength * 0.6 + suitDiversity * 0.4;
          return { combo, score };
        })
        .sort((a, b) => b.score - a.score)
        .slice(0, maxMiddleCombinations)
        .map((item) => item.combo);
      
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
    
    return arrangements;
  }

  /**
   * Generate combinations (n choose k)
   * 
   * @param array Array to generate combinations from
   * @param k Number of elements in each combination
   * @returns Array of all combinations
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

