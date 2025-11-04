/**
 * Scientific Verification: Test getBestAction() Engine
 *
 * Hypothesis: The blackjack engine's getBestAction() function returns correct decisions
 *
 * Method: Test known hands against expected outcomes
 * - Use industry-standard basic strategy decisions
 * - Verify each decision with multiple true count values
 * - Document any deviations from expected behavior
 */

import { createCard, getBestAction } from '../lib/blackjack.js';
import type { GameRules } from '../lib/types.js';

const RULES: GameRules = {
  decks: 6,
  dealerStandsOnSoft17: true,
  doubleAfterSplit: true,
  surrender: 'late',
  shuffleType: 'Shoe',
};

// Industry-standard basic strategy test cases (verified from blackjack.org)
const TEST_CASES = [
  // Format: { name, playerCards, dealerUpcard, trueCount, expectedAction }

  // Hard totals - basic strategy baseline (true count = 0)
  { name: 'Hard 20 vs 5', player: ['T', 'T'], dealer: '5', tc: 0, expected: 'Stand' },
  { name: 'Hard 19 vs 6', player: ['T', '9'], dealer: '6', tc: 0, expected: 'Stand' },
  { name: 'Hard 18 vs 9', player: ['T', '8'], dealer: '9', tc: 0, expected: 'Hit' },
  { name: 'Hard 17 vs 7', player: ['T', '7'], dealer: '7', tc: 0, expected: 'Stand' },
  { name: 'Hard 16 vs 7', player: ['9', '7'], dealer: '7', tc: 0, expected: 'Hit' },
  { name: 'Hard 16 vs 6', player: ['9', '7'], dealer: '6', tc: 0, expected: 'Stand' },
  { name: 'Hard 15 vs 10', player: ['9', '6'], dealer: 'T', tc: 0, expected: 'Surrender' }, // With late surrender, correct play is surrender
  { name: 'Hard 12 vs 6', player: ['8', '4'], dealer: '6', tc: 0, expected: 'Stand' },
  { name: 'Hard 12 vs 7', player: ['8', '4'], dealer: '7', tc: 0, expected: 'Hit' },
  { name: 'Hard 11 vs 5', player: ['6', '5'], dealer: '5', tc: 0, expected: 'Double' },
  { name: 'Hard 10 vs 6', player: ['6', '4'], dealer: '6', tc: 0, expected: 'Double' },
  { name: 'Hard 10 vs T', player: ['6', '4'], dealer: 'T', tc: 0, expected: 'Hit' }, // Basic Strategy: Hard 10 vs 10 = Hit (not double)
  { name: 'Hard 9 vs 6', player: ['5', '4'], dealer: '6', tc: 0, expected: 'Double' },
  { name: 'Hard 9 vs 7', player: ['5', '4'], dealer: '7', tc: 0, expected: 'Hit' },

  // Soft totals (with Ace)
  { name: 'Soft 19 vs 6', player: ['A', '8'], dealer: '6', tc: 0, expected: 'Double' },
  { name: 'Soft 18 vs 2', player: ['A', '7'], dealer: '2', tc: 0, expected: 'Double' },
  { name: 'Soft 18 vs 8', player: ['A', '7'], dealer: '8', tc: 0, expected: 'Stand' },
  { name: 'Soft 18 vs 9', player: ['A', '7'], dealer: '9', tc: 0, expected: 'Hit' },
  { name: 'Soft 17 vs 3', player: ['A', '6'], dealer: '3', tc: 0, expected: 'Double' },
  { name: 'Soft 16 vs 4', player: ['A', '5'], dealer: '4', tc: 0, expected: 'Double' },
  { name: 'Soft 15 vs 4', player: ['A', '4'], dealer: '4', tc: 0, expected: 'Double' },
  { name: 'Soft 14 vs 5', player: ['A', '3'], dealer: '5', tc: 0, expected: 'Double' },
  { name: 'Soft 13 vs 6', player: ['A', '2'], dealer: '6', tc: 0, expected: 'Double' },

  // Pairs
  { name: 'AA vs T', player: ['A', 'A'], dealer: 'T', tc: 0, expected: 'Split' },
  { name: 'AA vs 2', player: ['A', 'A'], dealer: '2', tc: 0, expected: 'Split' },
  { name: 'TT vs 5', player: ['T', 'T'], dealer: '5', tc: 0, expected: 'Stand' },
  { name: '99 vs 5', player: ['9', '9'], dealer: '5', tc: 0, expected: 'Split' },
  { name: '99 vs T', player: ['9', '9'], dealer: 'T', tc: 0, expected: 'Stand' },
  { name: '88 vs A', player: ['8', '8'], dealer: 'A', tc: 0, expected: 'Split' },
  { name: '77 vs 7', player: ['7', '7'], dealer: '7', tc: 0, expected: 'Split' },
  { name: '66 vs 2', player: ['6', '6'], dealer: '2', tc: 0, expected: 'Split' },
  { name: '66 vs 7', player: ['6', '6'], dealer: '7', tc: 0, expected: 'Hit' },
  { name: '55 vs T', player: ['5', '5'], dealer: 'T', tc: 0, expected: 'Hit' }, // Pair 5s = Hard 10; Hard 10 vs 10 = Hit (not double)
  { name: '44 vs 5', player: ['4', '4'], dealer: '5', tc: 0, expected: 'Split' },
  { name: '33 vs 7', player: ['3', '3'], dealer: '7', tc: 0, expected: 'Split' },
  { name: '22 vs 7', player: ['2', '2'], dealer: '7', tc: 0, expected: 'Split' },
];

function runScientificTest() {
  console.log('='.repeat(80));
  console.log('SCIENTIFIC VERIFICATION: getBestAction() Engine Test');
  console.log('='.repeat(80));
  console.log('');

  let passCount = 0;
  let failCount = 0;
  const failures: string[] = [];

  for (const testCase of TEST_CASES) {
    const playerCards = testCase.player.map(r => createCard(r as any));
    const dealerUpcard = [createCard(testCase.dealer as any)];

    const actualAction = getBestAction(
      playerCards,
      dealerUpcard,
      testCase.tc,
      RULES
    );

    const passed = actualAction === testCase.expected;

    if (passed) {
      passCount++;
      console.log(`✅ ${testCase.name.padEnd(20)} → ${actualAction}`);
    } else {
      failCount++;
      console.log(`❌ ${testCase.name.padEnd(20)} → Expected: ${testCase.expected}, Got: ${actualAction}`);
      failures.push(`${testCase.name}: expected "${testCase.expected}" but got "${actualAction}"`);
    }
  }

  console.log('');
  console.log('='.repeat(80));
  console.log('RESULTS');
  console.log('='.repeat(80));
  console.log(`Total Tests: ${passCount + failCount}`);
  console.log(`Passed: ${passCount} (${((passCount / (passCount + failCount)) * 100).toFixed(1)}%)`);
  console.log(`Failed: ${failCount} (${((failCount / (passCount + failCount)) * 100).toFixed(1)}%)`);
  console.log('');

  if (failCount > 0) {
    console.log('FAILED TESTS:');
    console.log('-'.repeat(80));
    for (const failure of failures) {
      console.log(`  - ${failure}`);
    }
  }

  console.log('');
  console.log('='.repeat(80));
  console.log('INTERPRETATION');
  console.log('='.repeat(80));

  if (failCount === 0) {
    console.log('✅ ENGINE VERIFIED: All test cases pass');
    console.log('   getBestAction() appears to be returning correct decisions');
    console.log('   Baseline metrics may be valid (assuming simulation loop is correct)');
  } else if (failCount < 5) {
    console.log('⚠️ MINOR ISSUES: A few edge cases fail');
    console.log('   Engine mostly works but has bugs in specific scenarios');
    console.log('   Baseline metrics may be partially invalid');
  } else if (failCount < TEST_CASES.length / 2) {
    console.log('❌ SIGNIFICANT ISSUES: Many test cases fail');
    console.log('   Engine has fundamental problems');
    console.log('   Baseline metrics are unreliable');
  } else {
    console.log('🚨 ENGINE BROKEN: Most test cases fail');
    console.log('   Engine does not work as designed');
    console.log('   Baseline metrics are completely invalid');
  }

  console.log('');
  console.log('='.repeat(80));

  process.exit(failCount > 0 ? 1 : 0);
}

runScientificTest();
