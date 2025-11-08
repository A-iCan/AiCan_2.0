/**
 * Opponent Profile Service - SOLID Principles Refactor
 * 
 * Single Responsibility: Generate opponent arrangements for simulation.
 * Dependency Inversion: Depends on IEvaluator abstraction.
 * 
 * @module services/OpponentProfileService
 */

import { Card, Arrangement } from '../types/chinesePoker';
import { IEvaluator } from './HandEvaluator';
import { generateAllCards, GAME_CONSTANTS } from './GameConstants';

/**
 * Opponent Profile Service
 * 
 * Single Responsibility Principle: Only responsible for opponent simulation
 */
export class OpponentProfileService {
  constructor(private readonly evaluator: IEvaluator) {}

  /**
   * Generate random opponent arrangement (for simulation)
   * 
   * Excludes player cards from opponent deck to ensure
   * accurate probability calculations.
   * 
   * @param playerCards Cards already used by the player (to exclude)
   * @returns Random arrangement from remaining deck
   */
  generateRandomOpponentArrangement(playerCards: Card[]): Arrangement {
    // Get remaining deck (exclude player's cards)
    const allCards = generateAllCards();
    const remainingCards = allCards.filter(
      card => !playerCards.some(
        pc => pc.suit === card.suit && pc.rank === card.rank
      )
    );
    
    // Shuffle remaining deck
    const shuffled = this.shuffleArray(remainingCards);
    
    // Reshuffle if not enough cards (Phase 2 fix)
    if (remainingCards.length < GAME_CONSTANTS.CARDS_PER_PLAYER) {
      // This is a simulation context, so we can safely reshuffle
      const newShuffled = this.shuffleArray(allCards);
      return {
        front: { cards: newShuffled.slice(0, GAME_CONSTANTS.FRONT_HAND_SIZE) },
        middle: { cards: newShuffled.slice(GAME_CONSTANTS.FRONT_HAND_SIZE, GAME_CONSTANTS.FRONT_HAND_SIZE + GAME_CONSTANTS.MIDDLE_HAND_SIZE) },
        back: { cards: newShuffled.slice(GAME_CONSTANTS.FRONT_HAND_SIZE + GAME_CONSTANTS.MIDDLE_HAND_SIZE, GAME_CONSTANTS.CARDS_PER_PLAYER) },
      };
    }

    // Generate random arrangement from remaining cards
    return {
      front: { cards: shuffled.slice(0, GAME_CONSTANTS.FRONT_HAND_SIZE) },
      middle: { cards: shuffled.slice(GAME_CONSTANTS.FRONT_HAND_SIZE, GAME_CONSTANTS.FRONT_HAND_SIZE + GAME_CONSTANTS.MIDDLE_HAND_SIZE) },
      back: { cards: shuffled.slice(GAME_CONSTANTS.FRONT_HAND_SIZE + GAME_CONSTANTS.MIDDLE_HAND_SIZE, GAME_CONSTANTS.CARDS_PER_PLAYER) },
    };
  }

  /**
   * Generate multiple random opponent arrangements
   * 
   * @param count Number of opponent arrangements to generate
   * @param playerCards Cards already used by the player (to exclude)
   * @returns Array of random opponent arrangements
   */
  generateRandomOpponentArrangements(
    count: number,
    playerCards: Card[]
  ): Arrangement[] {
    return Array.from({ length: count }, () =>
      this.generateRandomOpponentArrangement(playerCards)
    );
  }

  /**
   * Compare two arrangements (1-6 scoring system)
   * 
   * Scoring:
   * - Win front hand: +1
   * - Win middle hand: +1
   * - Win back hand: +1
   * - Scoop (win all three): +3 bonus
   * 
   * @param our Our arrangement
   * @param opponent Opponent arrangement
   * @returns Score (0-6)
   */
  compareArrangements(our: Arrangement, opponent: Arrangement): number {
    let score = 0;
    
    // Front hand comparison
    if (this.evaluator.compareHands(our.front, opponent.front) > 0) {
      score += GAME_CONSTANTS.HAND_WIN_POINTS;
    }
    
    // Middle hand comparison
    if (this.evaluator.compareHands(our.middle, opponent.middle) > 0) {
      score += GAME_CONSTANTS.HAND_WIN_POINTS;
    }
    
    // Back hand comparison
    if (this.evaluator.compareHands(our.back, opponent.back) > 0) {
      score += GAME_CONSTANTS.HAND_WIN_POINTS;
    }
    
    // Scoop bonus - win all three hands
    const handsWon = score / GAME_CONSTANTS.HAND_WIN_POINTS;
    if (handsWon === 3) {
      score += GAME_CONSTANTS.SCOOP_BONUS;
    }
    
    return score;
  }


  /**
   * Shuffle array using Fisher-Yates algorithm
   */
  private shuffleArray<T>(array: T[]): T[] {
    const shuffled = [...array];
    for (let i = shuffled.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
    }
    return shuffled;
  }
}

