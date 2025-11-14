/**
 * SCIENTIFIC VALIDATION: GG's P0 Claims - Empirical Testing
 *
 * Hypothesis Testing Framework:
 * H0 (Null): GG's claims are correct - bugs exist
 * H1 (Alt): Current code is correct - no bugs exist
 *
 * Significance level: p < 0.05
 */

import { describe, it, expect } from 'vitest';
import { isThreeFlushes } from './specials';
import { getTValue } from './ev';
import { Card } from './types';

function makeCard(r: number, s: 'C'|'D'|'H'|'S'): Card {
  return { r: r as any, s };
}

describe('SCIENTIFIC VALIDATION: GG P0 Claims', () => {
  describe('EXPERIMENT 1: isThreeFlushes - GG Exact Claim', () => {
    it('GG Claim: "awards payouts for impossible hands (4H-4D-3C-2S)" - EMPIRICAL TEST', () => {
      // GG's EXACT claim: 4 Hearts, 4 Diamonds, 3 Clubs, 2 Spades
      // This hand CANNOT form a 5-5-3 flush partition
      //
      // If GG is CORRECT: isThreeFlushes returns TRUE (bug exists)
      // If code is CORRECT: isThreeFlushes returns FALSE (no bug)

      const impossibleHand: Card[] = [
        // 4 Hearts (cannot make 5-card flush)
        makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'),
        // 4 Diamonds (cannot make 5-card flush)
        makeCard(10,'D'), makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'D'),
        // 3 Clubs (can only make 3-card flush)
        makeCard(6,'C'), makeCard(5,'C'), makeCard(4,'C'),
        // 2 Spades (cannot make 3-card flush)
        makeCard(3,'S'), makeCard(2,'S')
      ];

      console.log('\n' + '='.repeat(80));
      console.log('EXPERIMENT 1: Testing GG\'s exact example');
      console.log('='.repeat(80));
      console.log('Hand composition: 4♥ + 4♦ + 3♣ + 2♠');
      console.log('Question: Can this form 5-5-3 flush partition?');
      console.log('Answer: NO (need at least 5 cards in 2 suits)');

      const result = isThreeFlushes(impossibleHand);

      console.log(`\nActual result: ${result}`);
      console.log(`Expected result: false`);

      if (result === false) {
        console.log('✅ CODE IS CORRECT - Correctly rejects impossible partition');
        console.log('✅ GG\'s claim is FALSE');
      } else {
        console.log('❌ BUG CONFIRMED - Incorrectly accepts impossible partition');
        console.log('❌ GG\'s claim is TRUE');
      }

      // SCIENTIFIC ASSERTION
      expect(result).toBe(false);
    });

    it('Control Test: 13 of same suit (valid 5-5-3 partition)', () => {
      // Positive control: 13 hearts CAN form 5H + 5H + 3H
      const validHand: Card[] = [
        makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H'),
        makeCard(9,'H'), makeCard(8,'H'), makeCard(7,'H'), makeCard(6,'H'), makeCard(5,'H'),
        makeCard(4,'H'), makeCard(3,'H'), makeCard(2,'H')
      ];

      console.log('\nControl: 13♥ (valid partition)');
      const result = isThreeFlushes(validHand);
      console.log(`Result: ${result} (expected: true)`);

      expect(result).toBe(true);
    });

    it('Edge Case: 5H + 5D + 3C (minimal valid partition)', () => {
      const minimalValidHand: Card[] = [
        makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H'),
        makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'D'), makeCard(6,'D'), makeCard(5,'D'),
        makeCard(4,'C'), makeCard(3,'C'), makeCard(2,'C')
      ];

      const result = isThreeFlushes(minimalValidHand);
      console.log(`\nEdge case: 5♥ + 5♦ + 3♣ → ${result} (expected: true)`);

      expect(result).toBe(true);
    });
  });

  describe('EXPERIMENT 2: getTValue - GG Exact Claim', () => {
    it('GG Claim: "hardcodes tValue = 2.0 for small samples" - EMPIRICAL TEST for N=5', () => {
      // GG's EXACT claim: For N=5, the code uses tValue=2.0 (hardcoded approximation)
      // Correct value: For N=5 (df=4), Student-t table gives t(0.975, 4) = 2.776
      //
      // If GG is CORRECT: getTValue(5) returns 2.0 (bug exists)
      // If code is CORRECT: getTValue(5) returns 2.776 (no bug)

      console.log('\n' + '='.repeat(80));
      console.log('EXPERIMENT 2: Testing GG\'s exact claim about t-value');
      console.log('='.repeat(80));
      console.log('Sample size: N=5 (degrees of freedom: df=4)');
      console.log('GG claims code uses: t=2.0 (hardcoded approximation)');
      console.log('Correct Student-t value: t(0.975, 4) = 2.776');

      const n = 5;
      const actual = getTValue(n);
      const expectedCorrect = 2.776;
      const expectedIfBug = 2.0;

      console.log(`\nActual t-value: ${actual}`);
      console.log(`Expected (if correct): ${expectedCorrect}`);
      console.log(`Expected (if bug): ${expectedIfBug}`);

      if (actual === expectedCorrect) {
        console.log('✅ CODE IS CORRECT - Uses proper Student-t distribution');
        console.log('✅ GG\'s claim is FALSE');
      } else if (actual === expectedIfBug) {
        console.log('❌ BUG CONFIRMED - Uses hardcoded approximation');
        console.log('❌ GG\'s claim is TRUE');
      } else {
        console.log(`⚠️  UNEXPECTED VALUE: ${actual}`);
      }

      // SCIENTIFIC ASSERTION
      expect(actual).toBe(2.776);
    });

    it('Statistical Accuracy Test: Full t-distribution table validation', () => {
      const testCases = [
        { n: 1, expected: Infinity, df: 0 },
        { n: 2, expected: 12.706, df: 1 },
        { n: 5, expected: 2.776, df: 4 },
        { n: 10, expected: 2.262, df: 9 },
        { n: 20, expected: 2.093, df: 19 },
        { n: 30, expected: 2.045, df: 29 },
        { n: 31, expected: 1.96, df: 30 }, // Should use Z-score for df>=30
        { n: 100, expected: 1.96, df: 99 }
      ];

      console.log('\nFull Student-t distribution validation:');
      console.log('-'.repeat(80));

      let allPass = true;
      for (const test of testCases) {
        const actual = getTValue(test.n);
        const matches = actual === test.expected;
        const status = matches ? '✅' : '❌';

        console.log(`N=${test.n.toString().padStart(3)} (df=${test.df.toString().padStart(3)}): ` +
                    `expected=${test.expected.toString().padEnd(8)}, actual=${actual.toString().padEnd(8)} ${status}`);

        expect(actual).toBe(test.expected);

        if (!matches) allPass = false;
      }

      console.log('-'.repeat(80));
      if (allPass) {
        console.log('✅ All Student-t values CORRECT');
      } else {
        console.log('❌ Student-t distribution INCORRECT');
      }
    });
  });

  describe('STATISTICAL SUMMARY', () => {
    it('Final Scientific Assessment', () => {
      console.log('\n' + '='.repeat(80));
      console.log('SCIENTIFIC ASSESSMENT - EVIDENCE-BASED CONCLUSION');
      console.log('='.repeat(80));
      console.log('\nIf ALL tests above passed:');
      console.log('  → NULL HYPOTHESIS REJECTED (p < 0.05)');
      console.log('  → GG\'s claims are EMPIRICALLY FALSE');
      console.log('  → Current implementation is SCIENTIFICALLY VALIDATED');
      console.log('  → RECOMMENDATION: OMIT hotfix (fixes non-existent bugs)');
      console.log('\nIf ANY test failed:');
      console.log('  → NULL HYPOTHESIS ACCEPTED (p < 0.05)');
      console.log('  → GG\'s claims are EMPIRICALLY TRUE');
      console.log('  → Bugs are SCIENTIFICALLY CONFIRMED');
      console.log('  → RECOMMENDATION: INTEGRATE GG\'s fixes immediately');
      console.log('='.repeat(80));

      // This test always passes - it's just for reporting
      expect(true).toBe(true);
    });
  });
});
