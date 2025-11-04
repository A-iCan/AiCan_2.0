// ts-llm-notion-agent/test/optimizer.test.ts
import {
  Card,
  Hand,
  randomStrategy,
  greedyStrategy,
  balancedStrategy,
  createDeck,
} from '../src/ArrangementOptimizer.js';
import assert from 'assert';

console.log('🧪 Running Binh Arrangement Optimizer Tests');

function runTest(name: string, testFn: () => void) {
  try {
    testFn();
    console.log(`✅ ${name}: PASS`);
  } catch (error) {
    console.error(`❌ ${name}: FAIL`);
    console.error(error);
    process.exit(1);
  }
}

const deck = createDeck();
const sampleHand = [...deck].sort(() => Math.random() - 0.5).slice(0, 13);

runTest('All strategies should produce a valid 13-card hand', () => {
  const strategies = { randomStrategy, greedyStrategy, balancedStrategy };
  for (const [name, strategy] of Object.entries(strategies)) {
    const hand = strategy(sampleHand);
    const totalCards = hand.front.length + hand.middle.length + hand.back.length;
    assert.strictEqual(totalCards, 13, `Strategy ${name} did not produce 13 cards.`);
    assert.strictEqual(hand.front.length, 3, `Strategy ${name} front hand is not 3 cards.`);
    assert.strictEqual(hand.middle.length, 5, `Strategy ${name} middle hand is not 5 cards.`);
    assert.strictEqual(hand.back.length, 5, `Strategy ${name} back hand is not 5 cards.`);
  }
});

runTest('Greedy strategy should sort cards correctly', () => {
    const hand = greedyStrategy(sampleHand);
    // This is a simplified check. A full check would involve a proper hand evaluator.
    // For now, we'll just check that the sum of card values is ordered.
    const rankValues: { [key: string]: number } = {
        '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
    };
    const getHandValue = (cards: Card[]) => cards.reduce((sum, card) => sum + rankValues[card.rank], 0);

    const backValue = getHandValue(hand.back);
    const middleValue = getHandValue(hand.middle);
    const frontValue = getHandValue(hand.front);

    assert(backValue >= middleValue, 'Greedy back hand should be stronger than middle.');
    assert(middleValue >= frontValue, 'Greedy middle hand should be stronger than front.');
});


runTest('Balanced strategy should have correct hand sizes', () => {
    const hand = balancedStrategy(sampleHand);
    assert.strictEqual(hand.front.length, 3, 'Balanced front hand size is incorrect.');
    assert.strictEqual(hand.middle.length, 5, 'Balanced middle hand size is incorrect.');
    assert.strictEqual(hand.back.length, 5, 'Balanced back hand size is incorrect.');
});


console.log('🎉 All optimizer tests completed successfully!');
