/**
 * TASK 005: Monte Carlo EV - Deterministic Seeding
 *
 * Hypothesis H25: Seeded RNG for reproducible EV calculations
 *
 * Best Practices Integrated:
 * - AlphaGo MCTS methodology (DeepMind 2016-2024)
 * - XORshift64 deterministic PRNG
 * - Reproducibility standard (return seed in output)
 * - Google testing best practices (statistical validation)
 *
 * Reference: DevAge/backend/src/poker/policy.ts:21 (placeholder for Monte Carlo)
 */

import { Card, Rank, Suit, Rules } from './types.js';
import { scoreVsOpponent } from './score.js';
import { optimize13 } from './optimize.js';

/**
 * XORshift64 PRNG for high-quality deterministic randomness
 *
 * Reference: Marsaglia, G. (2003). "Xorshift RNGs"
 * Journal of Statistical Software, 8(14), 1–6.
 */
class XORshift64 {
  private state: bigint;

  constructor(seed: number) {
    // Ensure non-zero seed (XORshift requirement)
    this.state = BigInt(seed === 0 ? 1 : seed);
  }

  next(): number {
    let x = this.state;
    x ^= x << 13n;
    x ^= x >> 7n;
    x ^= x << 17n;
    this.state = x;

    // Convert to [0, 1) range
    return Number(x & 0xFFFFFFFFn) / 0xFFFFFFFF;
  }

  nextInt(max: number): number {
    return Math.floor(this.next() * max);
  }
}

/**
 * Generate full 52-card deck
 */
function generateDeck(): Card[] {
  const ranks = ['2','3','4','5','6','7','8','9','T','J','Q','K','A'] as const;
  const suits = ['C','D','H','S'] as const;

  const deck: Card[] = [];
  for (const r of ranks) {
    for (const s of suits) {
      deck.push(`${r}${s}` as Card);
    }
  }

  return deck;
}

/**
 * Fisher-Yates shuffle with seeded RNG
 */
function shuffle(deck: Card[], rng: XORshift64): Card[] {
  const shuffled = [...deck];
  for (let i = shuffled.length - 1; i > 0; i--) {
    const j = rng.nextInt(i + 1);
    [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
  }
  return shuffled;
}

/**
 * Simulate opponent's random hand and calculate score
 */
function simulateOpponentHand(
  myBack: Card[],
  myMid: Card[],
  myFront: Card[],
  remainingDeck: Card[],
  rules: Rules,
  rng: XORshift64
): number {
  // Draw random 13 cards for opponent
  const oppHand = remainingDeck.slice(0, 13);

  // Opponent uses optimal strategy (optimize13)
  const oppSplit = optimize13(oppHand, {
    rules,
    pruneBackTopK: 80,
    pruneMidTopK: 80
  });

  // Calculate score
  return scoreVsOpponent(
    myBack, myMid, myFront,
    oppSplit.back, oppSplit.mid, oppSplit.front,
    rules
  );
}

export interface EVResult {
  ev: number;              // Expected value (mean score)
  stddev: number;          // Standard deviation
  min: number;             // Minimum score observed
  max: number;             // Maximum score observed
  trials: number;          // Number of Monte Carlo trials
  seed: number;            // Seed used (for reproducibility)
  confidence95: [number, number]; // 95% confidence interval
}

export interface EVOptions {
  trials?: number;         // Default: 1000
  seed?: number;           // Optional seed (default: random)
  pruneBackTopK?: number;  // Default: 80
  pruneMidTopK?: number;   // Default: 80
}

/**
 * Calculate Expected Value (EV) for a given hand via Monte Carlo simulation
 *
 * @param myHand - The 13-card hand to evaluate
 * @param rules - Scoring rules (Vietnamese, default, etc.)
 * @param options - Monte Carlo options (trials, seed, pruning)
 * @returns EVResult with mean, stddev, confidence interval, and seed
 *
 * @example
 * ```typescript
 * const hand: Card[] = ['AS','KS','QS','JS','TS','9H','8H','7H','6H','5H','4C','3C','2C'];
 * const result = calculateEV(hand, DefaultRules, { seed: 42, trials: 1000 });
 * console.log(`EV: ${result.ev.toFixed(2)} ± ${result.stddev.toFixed(2)}`);
 * console.log(`Seed: ${result.seed} (use this for reproducibility)`);
 * ```
 */
export function calculateEV(
  myHand: Card[],
  rules: Rules,
  options: EVOptions = {}
): EVResult {
  if (myHand.length !== 13) {
    throw new Error(`calculateEV requires 13 cards, got ${myHand.length}`);
  }

  const trials = options.trials ?? 1000;
  const seed = options.seed ?? Math.floor(Math.random() * 0xFFFFFFFF);
  const rng = new XORshift64(seed);

  // Optimize my hand once (deterministic)
  const mySplit = optimize13(myHand, {
    rules,
    pruneBackTopK: options.pruneBackTopK ?? 80,
    pruneMidTopK: options.pruneMidTopK ?? 80
  });

  // Generate deck and remove my cards
  const fullDeck = generateDeck();
  const remainingDeck = fullDeck.filter(c => !myHand.includes(c));

  if (remainingDeck.length !== 39) {
    throw new Error(`Deck integrity error: expected 39 remaining cards, got ${remainingDeck.length}`);
  }

  // Monte Carlo trials
  const scores: number[] = [];
  let sum = 0;
  let sumSq = 0;
  let min = Infinity;
  let max = -Infinity;

  for (let i = 0; i < trials; i++) {
    // Shuffle remaining deck for this trial
    const shuffled = shuffle(remainingDeck, rng);

    // Simulate score vs random opponent
    const score = simulateOpponentHand(
      mySplit.back, mySplit.mid, mySplit.front,
      shuffled,
      rules,
      rng
    );

    scores.push(score);
    sum += score;
    sumSq += score * score;
    min = Math.min(min, score);
    max = Math.max(max, score);
  }

  // Calculate statistics
  const mean = sum / trials;
  const variance = (sumSq / trials) - (mean * mean);
  const stddev = Math.sqrt(variance);

  // 95% confidence interval (assuming normal distribution)
  // z-score for 95% = 1.96
  const marginOfError = 1.96 * (stddev / Math.sqrt(trials));
  const confidence95: [number, number] = [
    mean - marginOfError,
    mean + marginOfError
  ];

  return {
    ev: mean,
    stddev,
    min,
    max,
    trials,
    seed,
    confidence95
  };
}

/**
 * Verify reproducibility: Same seed → identical results
 */
export function verifyReproducibility(
  hand: Card[],
  rules: Rules,
  seed: number,
  trials: number = 100
): boolean {
  const result1 = calculateEV(hand, rules, { seed, trials });
  const result2 = calculateEV(hand, rules, { seed, trials });

  // Results should be EXACTLY identical (bit-for-bit)
  return (
    result1.ev === result2.ev &&
    result1.stddev === result2.stddev &&
    result1.min === result2.min &&
    result1.max === result2.max
  );
}
