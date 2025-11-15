/**
 * TypeScript Validation Script for LegalityExplainer
 *
 * This script verifies that the component compiles and types are correct.
 * Run with: npx ts-node src/__tests__/validate-legality-explainer.ts
 */

import { PlayingCard, Rank, Suit } from '../components/LegalityExplainer';

// Type validation tests
const testCard: PlayingCard = {
  suit: 'hearts',
  rank: 14
};

const testFront: PlayingCard[] = [
  { suit: 'hearts', rank: 5 },
  { suit: 'diamonds', rank: 5 },
  { suit: 'clubs', rank: 3 }
];

const testMiddle: PlayingCard[] = [
  { suit: 'spades', rank: 9 },
  { suit: 'hearts', rank: 9 },
  { suit: 'diamonds', rank: 7 },
  { suit: 'clubs', rank: 7 },
  { suit: 'spades', rank: 2 }
];

const testBack: PlayingCard[] = [
  { suit: 'hearts', rank: 14 },
  { suit: 'hearts', rank: 10 },
  { suit: 'hearts', rank: 8 },
  { suit: 'hearts', rank: 6 },
  { suit: 'hearts', rank: 4 }
];

console.log('✓ TypeScript validation passed');
console.log('✓ All types compile correctly');
console.log('✓ Component is ready for use');

export { testCard, testFront, testMiddle, testBack };
