// binh-xap-sam/src/logic/evaluator.ts

/**
 * @file This file contains the Quantitative Evaluator for the Hybrid Nexus architecture.
 * It is responsible for calculating a heuristicScore for a given hand of cards.
 */
import * as PokerEvaluator from 'poker-evaluator';

/**
 * Calculates a heuristic score for a given hand.
 * The score is based on the hand's rank, with higher ranks getting higher scores.
 *
 * @param hand An array of card strings (e.g., ['As', 'Kd', 'Qh']).
 * @returns A number representing the heuristic score of the hand.
 */
export const calculateHeuristicScore = (hand: string[]): number => {
  if (hand.length < 3 || hand.length > 7) {
    // PokerEvaluator only supports 3, 5, 6, and 7 card hands.
    // Return a score of 0 for invalid hands.
    return 0;
  }

  const handEvaluation = PokerEvaluator.evalHand(hand);

  // The handEvaluation object contains a `handRank` property, which is a number
  // from 1 (highest) to 7462 (lowest). We can invert this to create a simple
  // heuristic score.
  return 7462 - handEvaluation.handRank;
};
