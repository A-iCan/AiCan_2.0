/**
 * Phase 6A: Optimal Chinese Poker Arrangement Solver
 *
 * This module implements a solver for finding optimal card arrangements
 * in Chinese Poker (Binh Xập Xám) games.
 *
 * Mathematical Foundation:
 * - Chinese Poker deals all 13 cards face-up at game start
 * - Cards must be distributed into three hands: Front (3 cards), Middle (5 cards), Bottom (5 cards)
 * - Constraint: Front hand <= Middle hand <= Bottom hand (strictly increasing strength)
 * - Total possible arrangements: 13! / (3! × 5! × 5!) = 72,072
 *
 * Phase 6 Specifications:
 * - Current implementation: Greedy algorithm (explores 1 of 72,072 arrangements, -87.42% ROI)
 * - Phase 6A goal: Implement optimal solver (dynamic programming approach)
 * - Expected improvement: 5-20 percentage points ROI improvement
 * - Estimated effort: 35-60 hours (including implementation, testing, debugging)
 */

import { Card, Rank } from '../types';

/**
 * Hand strength evaluation for Chinese Poker
 * Ranks hands based on traditional poker hand rankings with Chinese Poker modifications
 */
export enum HandStrength {
  HighCard = 1,
  Pair = 2,
  TwoPair = 3,
  ThreeOfAKind = 4,
  Straight = 5,
  Flush = 6,
  FullHouse = 7,
  FourOfAKind = 8,
  StraightFlush = 9,
}

/**
 * Represents a proposed arrangement of cards into three hands
 */
export interface ArrangementProposal {
  frontHand: Card[];      // 3 cards
  middleHand: Card[];     // 5 cards
  bottomHand: Card[];     // 5 cards
  score: number;          // Overall hand strength score
  confidence: number;     // 0-1 confidence in this arrangement
  reasoning: string;      // Explanation of why this arrangement was chosen
}

/**
 * PHASE 6A STUB: Calculate hand strength for a given set of cards
 *
 * This is a placeholder for the full hand evaluation logic that will be
 * implemented during Phase 6A. Current implementation returns basic metrics.
 *
 * TODO Phase 6A:
 * - Implement complete poker hand recognition (pairs, straights, flushes, etc.)
 * - Add Chinese Poker specific hand rankings
 * - Optimize for qualifying hand detection (Front hand must be <= Middle, Middle <= Bottom)
 * - Add scoring system that accounts for bonus points (Natural 8, pair plus front, etc.)
 */
export function evaluateHandStrength(cards: Card[]): { strength: HandStrength; score: number } {
  if (cards.length === 0) {
    return { strength: HandStrength.HighCard, score: 0 };
  }

  // Count card ranks for pair/three-of-a-kind detection
  const rankCounts = new Map<Rank, number>();
  cards.forEach(card => {
    rankCounts.set(card.rank, (rankCounts.get(card.rank) || 0) + 1);
  });

  // Check for pairs and three-of-a-kind (basic, non-optimal implementation)
  const counts = Array.from(rankCounts.values()).sort((a, b) => b - a);

  let strength = HandStrength.HighCard;
  let score = 0;

  if (counts[0] >= 4) {
    strength = HandStrength.FourOfAKind;
    score = 800;
  } else if (counts[0] === 3 && counts[1] === 2) {
    strength = HandStrength.FullHouse;
    score = 700;
  } else if (counts[0] === 3) {
    strength = HandStrength.ThreeOfAKind;
    score = 300;
  } else if (counts[0] === 2 && counts[1] === 2) {
    strength = HandStrength.TwoPair;
    score = 200;
  } else if (counts[0] === 2) {
    strength = HandStrength.Pair;
    score = 100;
  } else {
    strength = HandStrength.HighCard;
    score = Math.max(...cards.map(c => cardRankValue(c.rank))) || 0;
  }

  return { strength, score };
}

/**
 * Convert card rank to numeric value for comparison
 */
function cardRankValue(rank: Rank): number {
  const rankValues: Record<Rank, number> = {
    'A': 14,
    'K': 13,
    'Q': 12,
    'J': 11,
    'T': 10,
    '9': 9,
    '8': 8,
    '7': 7,
    '6': 6,
    '5': 5,
    '4': 4,
    '3': 3,
    '2': 2,
  };
  return rankValues[rank] || 0;
}

/**
 * PHASE 6A STUB: Calculate total score for an arrangement
 *
 * This validates that Front <= Middle <= Bottom (requirement constraint)
 * and assigns a preliminary score.
 *
 * TODO Phase 6A:
 * - Implement full scoring including bonuses
 * - Account for foul penalties (if Front > Middle or Middle > Bottom)
 * - Add strategic optimization for winning probability
 * - Integrate with actual game statistics
 */
export function calculateArrangementScore(
  frontHand: Card[],
  middleHand: Card[],
  bottomHand: Card[]
): number {
  if (frontHand.length !== 3 || middleHand.length !== 5 || bottomHand.length !== 5) {
    return -9999; // Invalid arrangement
  }

  const front = evaluateHandStrength(frontHand);
  const middle = evaluateHandStrength(middleHand);
  const bottom = evaluateHandStrength(bottomHand);

  // Check constraint: Front <= Middle <= Bottom
  const isValid = front.score <= middle.score && middle.score <= bottom.score;

  if (!isValid) {
    return -9999; // Foul hand (doesn't meet constraint)
  }

  // Total score: sum of all three hands
  return front.score + middle.score + bottom.score;
}

/**
 * PHASE 6A STUB: Find optimal card arrangement using brute-force approach
 *
 * Current implementation (Phase 5) uses a greedy approach that explores only
 * 1 of 72,072 possible arrangements, resulting in -87.42% ROI.
 *
 * This is a placeholder for the optimal solver that will be implemented
 * during Phase 6A using dynamic programming.
 *
 * TODO Phase 6A:
 * - Implement dynamic programming solution
 * - Generate all valid front hand candidates (72,072 / 72,072 arrangements)
 * - For each front hand, determine optimal middle and bottom
 * - Cache sub-problem results for efficiency
 * - Target: Achieve 5-20 percentage point ROI improvement over current -87.42%
 * - Expected output: 5-20 percentage point improvement per hand type analyzed
 *
 * Implementation approach:
 * 1. State: (remaining_cards, position) -> optimal_arrangement
 * 2. Base case: position == 3 (front hand), recurse to position 5 (middle)
 * 3. Transition: Try all valid card combinations for current hand
 * 4. Memoization: Store computed states to avoid recomputation
 */
export function findOptimalArrangement(cards: Card[]): ArrangementProposal {
  if (cards.length !== 13) {
    return {
      frontHand: [],
      middleHand: [],
      bottomHand: [],
      score: 0,
      confidence: 0,
      reasoning: 'Invalid input: must have exactly 13 cards',
    };
  }

  // PHASE 6A STUB: This is a placeholder implementation
  // Current logic: Simple greedy selection (matches Phase 5 implementation)
  // Will be replaced with optimal DP solver during Phase 6A

  const sorted = [...cards].sort((a, b) => cardRankValue(b.rank) - cardRankValue(a.rank));

  // Greedy approach: highest cards to bottom
  const bottomHand = sorted.slice(0, 5);
  const middleHand = sorted.slice(5, 10);
  const frontHand = sorted.slice(10, 13);

  const score = calculateArrangementScore(frontHand, middleHand, bottomHand);

  return {
    frontHand,
    middleHand,
    bottomHand,
    score,
    confidence: 0.25, // Low confidence for greedy approach
    reasoning: 'Greedy arrangement (Phase 5 approach). Phase 6A will implement optimal DP solver for 5-20pp improvement.',
  };
}

/**
 * PHASE 6A PERFORMANCE TARGET
 *
 * Current metrics:
 * - Algorithm: Greedy (explore 1/72,072 arrangements)
 * - ROI performance: -87.42%
 * - Cards analyzed: 3.21M hands (from test framework)
 * - Optimization potential: 5-20 percentage point improvement
 *
 * Phase 6A goals:
 * 1. Implement optimal solver (dynamic programming)
 * 2. Achieve 5-20pp ROI improvement (target: -70% to -65% from -87%)
 * 3. Maintain <100ms latency per hand analysis (p95)
 * 4. Complete implementation in 35-60 hours
 *
 * Success criteria:
 * - ✓ All 13 cards evaluated in optimal arrangement
 * - ✓ Front <= Middle <= Bottom constraint satisfied
 * - ✓ ROI improvement ≥ 5 percentage points
 * - ✓ <100ms latency per hand (allows real-time play)
 * - ✓ Unit tests for 10+ test cases
 * - ✓ Integration with Gemini analysis pipeline
 */
export const PHASE_6A_SPECIFICATION = {
  algorithm: 'Dynamic Programming with memoization',
  stateSpace: 72072,
  currentExploration: 1,
  targetExploration: 'All valid arrangements (72,072)',
  expectedImprovement: '5-20 percentage points',
  currentROI: '-87.42%',
  targetROI: '-70% to -65%',
  estimatedEffort: '35-60 hours',
  startDate: '2025-11-06',
  targetDeadline: '2025-11-13',
};
