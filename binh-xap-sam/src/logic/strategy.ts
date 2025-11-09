// binh-xap-sam/src/logic/strategy.ts

import { calculateHeuristicScore } from './evaluator';

/**
 * @file This file contains the logic for finding the optimal arrangement of a 13-card
 * Chinese Poker hand. It iterates through all possible partitions to find the
 * arrangement with the highest total heuristic score that is not "fouled".
 */

type Card = string;
type Hand = Card[];
type Arrangement = {
  front: Hand;
  middle: Hand;
  back: Hand;
  totalScore: number;
  isValid: boolean;
};

/**
 * A helper function to generate all k-combinations from a given array.
 * @param arr The array of items.
 * @param k The size of the combinations to generate.
 * @returns An array of all k-combinations.
 */
function combinations<T>(arr: T[], k: number): T[][] {
  if (k < 0 || k > arr.length) {
    return [];
  }
  const result: T[][] = [];
  function backtrack(start: number, combination: T[]) {
    if (combination.length === k) {
      result.push([...combination]);
      return;
    }
    for (let i = start; i < arr.length; i++) {
      combination.push(arr[i]);
      backtrack(i + 1, combination);
      combination.pop();
    }
  }
  backtrack(0, []);
  return result;
}

/**
 * Finds the optimal valid arrangement for a 13-card hand.
 * This function is the core of the "Hybrid Nexus" decision engine. It replaces
 * simple heuristics with a comprehensive search for the best possible hand,
 * implicitly handling cases like the "Isolated Kicker Optimization" by finding
 * the arrangement that maximizes the total score.
 *
 * @param thirteenCardHand An array of 13 card strings.
 * @returns An object representing the best valid arrangement found.
 */
export const findOptimalArrangement = (thirteenCardHand: Card[]): Arrangement => {
  if (thirteenCardHand.length !== 13) {
    throw new Error('Exactly 13 cards are required.');
  }

  let bestArrangement: Arrangement | null = null;

  // 1. Generate all possible back hands (combinations of 5 from 13).
  const potentialBackHands = combinations(thirteenCardHand, 5);

  for (const back of potentialBackHands) {
    const remainingAfterBack = thirteenCardHand.filter(card => !back.includes(card));

    // 2. For each back hand, generate all possible middle hands from the remaining 8 cards.
    const potentialMiddleHands = combinations(remainingAfterBack, 5);

    for (const middle of potentialMiddleHands) {
      // 3. The last 3 cards form the front hand.
      const front = remainingAfterBack.filter(card => !middle.includes(card));

      // 4. Score each hand.
      const backScore = calculateHeuristicScore(back);
      const middleScore = calculateHeuristicScore(middle);
      const frontScore = calculateHeuristicScore(front);

      // 5. Check if the arrangement is valid (not fouled).
      const isValid = backScore >= middleScore && middleScore >= frontScore;

      if (isValid) {
        // Use the sum of scores as a simple metric for the "best" arrangement.
        // A more complex scoring system could account for royalties and scooping.
        const totalScore = backScore + middleScore + frontScore;

        if (!bestArrangement || totalScore > bestArrangement.totalScore) {
          bestArrangement = {
            front,
            middle,
            back,
            totalScore,
            isValid: true,
          };
        }
      }
    }
  }

  // If no valid arrangement is found (should be impossible for a 13-card hand),
  // return a default fouled hand.
  if (!bestArrangement) {
    return {
      front: thirteenCardHand.slice(10, 13),
      middle: thirteenCardHand.slice(5, 10),
      back: thirteenCardHand.slice(0, 5),
      totalScore: 0,
      isValid: false,
    };
  }

  return bestArrangement;
};
