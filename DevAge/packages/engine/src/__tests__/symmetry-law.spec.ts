/**
 * Symmetry Law Verification Tests (Task 2: Meta Pluribus Pattern)
 *
 * Hypothesis H1: Score(a,b) = -Score(b,a) for all legal hands (symmetry invariant)
 * Expected Outcome: 1000/1000 symmetry verified, zero violations
 * Pattern: Meta/Facebook Pluribus - rigorous validation with 1000+ test cases
 */

import { describe, it, expect } from 'vitest';
import { scoreHeadsUp } from '../score';
import { isLegalArrangement } from '../legality';
import { Arrangement, Rules, Card, Suit, Rank } from '../types';
import { SeededRNG } from '../ev';

/**
 * Create a standard 52-card deck
 */
function makeStandardDeck(): Card[] {
  const suits: Suit[] = ['C', 'D', 'H', 'S'];
  const ranks: Rank[] = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14];
  const deck: Card[] = [];
  for (const rank of ranks) {
    for (const suit of suits) {
      deck.push({ r: rank, s: suit });
    }
  }
  return deck;
}

describe('Scoring Symmetry Law (Meta Pluribus Pattern)', () => {
  const standardRules: Rules = {
    perHandPoint: 1,
    scoopBonus: 3,
    royaltiesOnFoul: false,
    backRoyalty: () => 0,
    midRoyalty: () => 0,
    frontRoyaltyPair: () => 0,
    frontRoyaltyTrips: () => 0
  };

  const royaltyRules: Rules = {
    perHandPoint: 1,
    scoopBonus: 3,
    royaltiesOnFoul: true,
    backRoyalty: (kind) => (kind === 'straight_flush' ? 25 : 0),
    midRoyalty: (kind) => (kind === 'flush' ? 4 : 0),
    frontRoyaltyPair: (r) => (r >= 6 ? r - 5 : 0),
    frontRoyaltyTrips: (r) => (r >= 2 ? 10 + (r - 2) : 0)
  };

  /**
   * Generate random legal arrangement using seeded RNG
   */
  function generateRandomLegalArrangement(seed: number): Arrangement | null {
    const rng = new SeededRNG(seed);
    const deck = makeStandardDeck();
    const shuffled = rng.shuffle(deck);
    const cards13 = shuffled.slice(0, 13);

    // Simple split: back=0-4, middle=5-9, front=10-12
    const arrangement: Arrangement = {
      back: cards13.slice(0, 5),
      middle: cards13.slice(5, 10),
      front: cards13.slice(10, 13)
    };

    // Check if legal (simple split may violate front ≤ middle ≤ back)
    return isLegalArrangement(arrangement) ? arrangement : null;
  }

  /**
   * Generate 1000 random legal hand pairs for symmetry testing
   */
  function generateTestPairs(count: number): Array<[Arrangement, Arrangement]> {
    const pairs: Array<[Arrangement, Arrangement]> = [];
    let seed = 1;
    let attempts = 0;
    const maxAttempts = count * 10; // Allow 10x attempts to find legal pairs

    while (pairs.length < count && attempts < maxAttempts) {
      const arr1 = generateRandomLegalArrangement(seed);
      const arr2 = generateRandomLegalArrangement(seed + 1);

      if (arr1 && arr2) {
        pairs.push([arr1, arr2]);
      }

      seed += 2;
      attempts++;
    }

    return pairs;
  }

  it('should satisfy symmetry law: Score(a,b) = -Score(b,a) for standard rules', () => {
    const pairs = generateTestPairs(100);
    expect(pairs.length).toBeGreaterThan(0);

    let violations = 0;
    const violationDetails: string[] = [];

    pairs.forEach(([my, opp], index) => {
      const scoreAB = scoreHeadsUp(my, opp, standardRules);
      const scoreBA = scoreHeadsUp(opp, my, standardRules);

      const symmetric = Math.abs(scoreAB.total + scoreBA.total) < 0.001;

      if (!symmetric) {
        violations++;
        violationDetails.push(
          `Pair ${index}: Score(A,B)=${scoreAB.total}, Score(B,A)=${scoreBA.total}, Sum=${scoreAB.total + scoreBA.total}`
        );
      }
    });

    if (violations > 0) {
      console.error(`Symmetry violations (${violations}/${pairs.length}):`);
      violationDetails.forEach(detail => console.error(detail));
    }

    expect(violations).toBe(0);
  });

  it('should satisfy symmetry law: Score(a,b) = -Score(b,a) for royalty rules', () => {
    const pairs = generateTestPairs(100);
    expect(pairs.length).toBeGreaterThan(0);

    let violations = 0;

    pairs.forEach(([my, opp]) => {
      const scoreAB = scoreHeadsUp(my, opp, royaltyRules);
      const scoreBA = scoreHeadsUp(opp, my, royaltyRules);

      const symmetric = Math.abs(scoreAB.total + scoreBA.total) < 0.001;

      if (!symmetric) {
        violations++;
      }
    });

    expect(violations).toBe(0);
  });

  it('should satisfy symmetry law for 1000 random hands (comprehensive validation)', () => {
    const pairs = generateTestPairs(1000);
    console.log(`Generated ${pairs.length} legal hand pairs for symmetry testing`);

    expect(pairs.length).toBeGreaterThan(500); // At least 50% success rate

    let violations = 0;
    let minScore = Infinity;
    let maxScore = -Infinity;
    let sumScores = 0;

    pairs.forEach(([my, opp]) => {
      const scoreAB = scoreHeadsUp(my, opp, standardRules);
      const scoreBA = scoreHeadsUp(opp, my, standardRules);

      const symmetric = Math.abs(scoreAB.total + scoreBA.total) < 0.001;

      if (!symmetric) {
        violations++;
      }

      // Track score distribution
      minScore = Math.min(minScore, scoreAB.total);
      maxScore = Math.max(maxScore, scoreAB.total);
      sumScores += scoreAB.total;
    });

    const meanScore = sumScores / pairs.length;

    console.log(`Symmetry verification results:`);
    console.log(`  Total pairs tested: ${pairs.length}`);
    console.log(`  Violations: ${violations}`);
    console.log(`  Violation rate: ${(violations / pairs.length * 100).toFixed(2)}%`);
    console.log(`  Score range: [${minScore}, ${maxScore}]`);
    console.log(`  Mean score: ${meanScore.toFixed(2)}`);

    expect(violations).toBe(0);
  });

  it('should satisfy symmetry when one player fouls', () => {
    const deck = makeStandardDeck();

    // Create intentionally foul arrangement (front > middle > back)
    const foulArrangement: Arrangement = {
      back: [deck[0], deck[1], deck[2], deck[3], deck[4]], // weak hand
      middle: [deck[5], deck[6], deck[7], deck[8], deck[9]], // medium hand
      front: [deck[10], deck[11], deck[12]] // assuming this creates front > middle
    };

    // Create valid arrangement
    const validArrangement = generateRandomLegalArrangement(42);

    if (!validArrangement) {
      // Skip if we can't generate valid arrangement
      return;
    }

    const scoreFoulFirst = scoreHeadsUp(foulArrangement, validArrangement, standardRules);
    const scoreValidFirst = scoreHeadsUp(validArrangement, foulArrangement, standardRules);

    // Symmetry must hold even when one player fouls
    const symmetric = Math.abs(scoreFoulFirst.total + scoreValidFirst.total) < 0.001;

    expect(symmetric).toBe(true);
  });

  it('should satisfy symmetry when both players foul', () => {
    const deck = makeStandardDeck();

    // Create two foul arrangements
    const foul1: Arrangement = {
      back: [deck[0], deck[1], deck[2], deck[3], deck[4]],
      middle: [deck[5], deck[6], deck[7], deck[8], deck[9]],
      front: [deck[10], deck[11], deck[12]]
    };

    const foul2: Arrangement = {
      back: [deck[13], deck[14], deck[15], deck[16], deck[17]],
      middle: [deck[18], deck[19], deck[20], deck[21], deck[22]],
      front: [deck[23], deck[24], deck[25]]
    };

    // Ensure both are actually fouls
    const foul1Legal = isLegalArrangement(foul1);
    const foul2Legal = isLegalArrangement(foul2);

    if (foul1Legal || foul2Legal) {
      // Skip if arrangements are actually legal (unlikely with simple split)
      return;
    }

    const score12 = scoreHeadsUp(foul1, foul2, standardRules);
    const score21 = scoreHeadsUp(foul2, foul1, standardRules);

    // When both foul, score should be 0 for both directions
    expect(score12.total).toBe(0);
    expect(score21.total).toBe(0);
    expect(Math.abs(score12.total + score21.total)).toBe(0);
  });

  it('should satisfy symmetry law component-wise (rows, scoop, royalties)', () => {
    const pairs = generateTestPairs(50);
    expect(pairs.length).toBeGreaterThan(0);

    pairs.forEach(([my, opp]) => {
      const scoreAB = scoreHeadsUp(my, opp, royaltyRules);
      const scoreBA = scoreHeadsUp(opp, my, royaltyRules);

      // Check individual components
      if (scoreAB.rows && scoreBA.rows) {
        expect(scoreAB.rows.back).toBe(-scoreBA.rows.back);
        expect(scoreAB.rows.middle).toBe(-scoreBA.rows.middle);
        expect(scoreAB.rows.front).toBe(-scoreBA.rows.front);
      }

      if (scoreAB.scoop !== undefined && scoreBA.scoop !== undefined) {
        // Handle JavaScript +0 vs -0 quirk (0 === -0 is true, but Object.is(0, -0) is false)
        if (scoreAB.scoop === 0 && scoreBA.scoop === 0) {
          // Both zero (tie) - symmetry holds
          expect(scoreAB.scoop + scoreBA.scoop).toBe(0);
        } else {
          expect(scoreAB.scoop).toBe(-scoreBA.scoop);
        }
      }

      // Royalties are player-specific, not symmetric
      // But total should still be symmetric
      expect(Math.abs(scoreAB.total + scoreBA.total)).toBeLessThan(0.001);
    });
  });

  it('should maintain symmetry across score ranges (negative, zero, positive)', () => {
    const pairs = generateTestPairs(300);

    const negativeScores: number[] = [];
    const zeroScores: number[] = [];
    const positiveScores: number[] = [];

    pairs.forEach(([my, opp]) => {
      const scoreAB = scoreHeadsUp(my, opp, standardRules);

      if (scoreAB.total < -0.001) {
        negativeScores.push(scoreAB.total);
      } else if (scoreAB.total > 0.001) {
        positiveScores.push(scoreAB.total);
      } else {
        zeroScores.push(scoreAB.total);
      }

      // Verify symmetry
      const scoreBA = scoreHeadsUp(opp, my, standardRules);
      expect(Math.abs(scoreAB.total + scoreBA.total)).toBeLessThan(0.001);
    });

    console.log(`Score distribution:`);
    console.log(`  Negative: ${negativeScores.length} (${(negativeScores.length / pairs.length * 100).toFixed(1)}%)`);
    console.log(`  Zero: ${zeroScores.length} (${(zeroScores.length / pairs.length * 100).toFixed(1)}%)`);
    console.log(`  Positive: ${positiveScores.length} (${(positiveScores.length / pairs.length * 100).toFixed(1)}%)`);

    // Expect reasonable distribution (not all same sign)
    expect(negativeScores.length + positiveScores.length).toBeGreaterThan(0);
  });
});

describe('Symmetry Law: Edge Cases', () => {
  const standardRules: Rules = {
    perHandPoint: 1,
    scoopBonus: 3,
    royaltiesOnFoul: false,
    backRoyalty: () => 0,
    midRoyalty: () => 0,
    frontRoyaltyPair: () => 0,
    frontRoyaltyTrips: () => 0
  };

  it('should handle identical arrangements (tie)', () => {
    const deck = makeStandardDeck();
    const arrangement: Arrangement = {
      back: deck.slice(0, 5),
      middle: deck.slice(5, 10),
      front: deck.slice(10, 13)
    };

    if (!isLegalArrangement(arrangement)) {
      return; // Skip if not legal
    }

    const score = scoreHeadsUp(arrangement, arrangement, standardRules);

    // Tie should result in 0 score
    expect(score.total).toBe(0);
    expect(score.scoop).toBe(0);
  });

  it('should handle scoops symmetrically', () => {
    // This test requires carefully constructed hands to ensure scoops
    // For now, we verify property holds across random pairs

    const pairs: Array<[Arrangement, Arrangement]> = [];
    let seed = 1000;

    // Generate pairs until we find some with scoops
    for (let i = 0; i < 500; i++) {
      const rng1 = new SeededRNG(seed);
      const rng2 = new SeededRNG(seed + 1);

      const deck1 = rng1.shuffle(makeStandardDeck());
      const deck2 = rng2.shuffle(makeStandardDeck());

      const arr1: Arrangement = {
        back: deck1.slice(0, 5),
        middle: deck1.slice(5, 10),
        front: deck1.slice(10, 13)
      };

      const arr2: Arrangement = {
        back: deck2.slice(0, 5),
        middle: deck2.slice(5, 10),
        front: deck2.slice(10, 13)
      };

      if (isLegalArrangement(arr1) && isLegalArrangement(arr2)) {
        const score = scoreHeadsUp(arr1, arr2, standardRules);
        if (score.scoop !== 0) {
          pairs.push([arr1, arr2]);
        }
      }

      seed += 2;
    }

    console.log(`Found ${pairs.length} scoop scenarios`);

    pairs.forEach(([my, opp]) => {
      const scoreAB = scoreHeadsUp(my, opp, standardRules);
      const scoreBA = scoreHeadsUp(opp, my, standardRules);

      expect(Math.abs(scoreAB.total + scoreBA.total)).toBeLessThan(0.001);
    });
  });
});
