import { findOptimalArrangement } from './services/arrangementOptimizer.ts';
import { Card } from './types.ts';

const testCards: Card[] = [
  { rank: 'A', suit: 'H' },
  { rank: 'K', suit: 'D' },
  { rank: 'Q', suit: 'C' },
  { rank: 'J', suit: 'S' },
  { rank: 'T', suit: 'H' },
  { rank: '9', suit: 'D' },
  { rank: '8', suit: 'C' },
  { rank: '7', suit: 'S' },
  { rank: '6', suit: 'H' },
  { rank: '5', suit: 'D' },
  { rank: '4', suit: 'C' },
  { rank: '3', suit: 'S' },
  { rank: '2', suit: 'H' },
];

console.log('Testing optimizer with 13 cards...');
try {
  const result = findOptimalArrangement(testCards);
  console.log('✅ Result received');
  console.log('  Result type:', typeof result);
  console.log('  Result is null?', result === null);
  console.log('  Result is undefined?', result === undefined);

  if (result) {
    console.log('  Front:', result.frontHand.map(c => c.rank + c.suit));
    console.log('  Middle:', result.middleHand.map(c => c.rank + c.suit));
    console.log('  Bottom:', result.bottomHand.map(c => c.rank + c.suit));
    console.log('  Score:', result.score);
    console.log('  Reasoning:', result.reasoning.substring(0, 80));
  }
} catch (err) {
  console.error('❌ Caught exception');
  console.error('Error:', err);
  console.error('Error type:', typeof err);
  console.error('Is Error?', err instanceof Error);
  if (err instanceof Error) {
    console.error('Message:', err.message);
  } else {
    console.error('String representation:', String(err));
  }
}
