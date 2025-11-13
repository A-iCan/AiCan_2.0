import { Card } from './types';

export function isSixPairs(cs: Card[]): boolean {
  const m = new Map<number, number>(); cs.forEach(c=>m.set(c.r,(m.get(c.r)??0)+1));
  let pairs=0; for (const c of m.values()) pairs += Math.floor(c/2);
  return pairs >= 6;
}

export function isThreeStraights(cs: Card[]): boolean {
  // Check if 13 cards can form: 5-card straight (back), 5-card straight (middle), 3-card straight (front)
  // Algorithm: Backtracking with early termination

  if (cs.length !== 13) return false;

  const ranks = cs.map(c => c.r).sort((a, b) => a - b);

  // Helper: Check if 5 ranks can form a straight
  function isStraight5(rs: number[]): boolean {
    if (rs.length !== 5) return false;
    const sorted = [...new Set(rs)].sort((a, b) => a - b);
    if (sorted.length !== 5) return false;
    // Check normal straight
    if (sorted.every((r, i) => i === 0 || r === sorted[i - 1] + 1)) return true;
    // Check wheel (A-2-3-4-5)
    if (sorted[0] === 2 && sorted[1] === 3 && sorted[2] === 4 && sorted[3] === 5 && sorted[4] === 14) return true;
    return false;
  }

  // Helper: Check if 3 ranks can form a straight
  function isStraight3(rs: number[]): boolean {
    if (rs.length !== 3) return false;
    const sorted = [...new Set(rs)].sort((a, b) => a - b);
    if (sorted.length !== 3) return false;
    return sorted.every((r, i) => i === 0 || r === sorted[i - 1] + 1);
  }

  // Generate all C(13, 5) combinations for back
  function* combinations<T>(arr: T[], k: number): Generator<T[]> {
    if (k === 0) { yield []; return; }
    if (k > arr.length) return;
    for (let i = 0; i <= arr.length - k; i++) {
      for (const combo of combinations(arr.slice(i + 1), k - 1)) {
        yield [arr[i], ...combo];
      }
    }
  }

  // Try all possible back hand assignments
  for (const backIndices of combinations([...Array(13).keys()], 5)) {
    const backRanks = backIndices.map(i => ranks[i]);
    if (!isStraight5(backRanks)) continue;

    // Try all possible middle hand assignments from remaining 8
    const remainingIndices = [...Array(13).keys()].filter(i => !backIndices.includes(i));
    for (const midIndices of combinations(remainingIndices, 5)) {
      const midRanks = midIndices.map(i => ranks[i]);
      if (!isStraight5(midRanks)) continue;

      // Check if remaining 3 form a straight
      const frontIndices = remainingIndices.filter(i => !midIndices.includes(i));
      const frontRanks = frontIndices.map(i => ranks[i]);
      if (isStraight3(frontRanks)) return true;
    }
  }

  return false;
}

/**
 * isThreeFlushes - Rigorous implementation based on partitioning.
 * Checks if the 13 cards can be partitioned into 5-card, 5-card, and 3-card flushes.
 * Handles cases where flushes share the same suit (e.g., 13 Hearts).
 *
 * @param cs - Array of 13 cards
 * @returns true if cards can form valid 5-5-3 flush partition
 *
 * Algorithm: Try all valid combinations of two 5-card flushes (allowing same suit),
 * then verify remaining 3 cards can form a 3-card flush.
 */
export function isThreeFlushes(cs: Card[]): boolean {
  if (cs.length !== 13) return false;

  // Calculate suit counts
  const suits: Record<string, number> = cs.reduce((acc, c) => {
    const suit = c.s as string; // Ensure type safety
    acc[suit] = (acc[suit] ?? 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  const suitKeys = Object.keys(suits);

  // Helper to check if remaining cards can form a 3-card flush
  const canMake3CardFlush = (remainingSuits: Record<string, number>): boolean => {
    for (const suit in remainingSuits) {
      if (Object.prototype.hasOwnProperty.call(remainingSuits, suit) && remainingSuits[suit] >= 3) {
        return true;
      }
    }
    return false;
  };

  // Try all combinations (including same suit) for the two 5-card flushes
  for (let i = 0; i < suitKeys.length; i++) {
    const suit1 = suitKeys[i];
    if (suits[suit1] >= 5) {
      // Use Suit 1 for the first 5-card flush
      const remainingAfter1 = { ...suits };
      remainingAfter1[suit1] -= 5;

      // Iterate from i to avoid redundant permutations (order of 5-card flushes doesn't matter)
      for (let j = i; j < suitKeys.length; j++) {
        const suit2 = suitKeys[j];
        // Check if the remaining counts allow a second 5-card flush
        if (Object.prototype.hasOwnProperty.call(remainingAfter1, suit2) && remainingAfter1[suit2] >= 5) {
          // Use Suit 2 for the second 5-card flush
          const remainingAfter2 = { ...remainingAfter1 };
          remainingAfter2[suit2] -= 5;

          // Check if the remaining 3 cards can form a 3-card flush
          if (canMake3CardFlush(remainingAfter2)) {
            return true;
          }
        }
      }
    }
  }

  return false;
}

export function isDragon(cs: Card[]): boolean {
  // 13-card straight A..K (any suits). Requires exact partition check; use robust implementation in future.
  const ranks = new Set(cs.map(c=>c.r));
  const need = new Set([2,3,4,5,6,7,8,9,10,11,12,13,14]);
  for (const r of need) if (!ranks.has(r)) return false; return true;
}

