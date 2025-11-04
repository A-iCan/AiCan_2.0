
import {
  randomStrategy,
  greedyStrategy,
  balancedStrategy,
  runOptimizer,
  Card,
  Arrangement,
} from '../src/ArrangementOptimizer';

// --- Test Utilities ---

// Simple assertion function
function assert(condition: boolean, message: string) {
  if (condition) {
    console.log(`✅ PASS: ${message}`);
  } else {
    console.error(`❌ FAIL: ${message}`);
    process.exit(1);
  }
}

// Generates a mock hand of 13 cards
function generateMockCards(): Card[] {
  return [
    { suit: 'H', rank: 'A' }, { suit: 'H', rank: 'K' }, { suit: 'H', rank: 'Q' },
    { suit: 'D', rank: 'J' }, { suit: 'D', rank: '10' }, { suit: 'D', rank: '9' },
    { suit: 'C', rank: '8' }, { suit: 'C', rank: '7' }, { suit: 'C', rank: '6' },
    { suit: 'S', rank: '5' }, { suit: 'S', rank: '4' }, { suit: 'S', rank: '3' },
    { suit: 'S', rank: '2' },
  ];
}

// --- Test Suite ---

async function runArrangementOptimizerTests() {
  console.log('🧪 Running ArrangementOptimizer Tests');

  // Test 1: Random Strategy
  console.log('\n- Testing Random Strategy...');
  const mockCards = generateMockCards();
  const randomArrangement = randomStrategy(mockCards);
  assert(randomArrangement.hand1.length === 3, 'Hand 1 has 3 cards');
  assert(randomArrangement.hand2.length === 5, 'Hand 2 has 5 cards');
  assert(randomArrangement.hand3.length === 5, 'Hand 3 has 5 cards');

  // Test 2: Greedy Strategy
  console.log('\n- Testing Greedy Strategy...');
  const greedyArrangement = greedyStrategy(mockCards);
  assert(greedyArrangement.hand1[0].rank === 'A', 'Greedy hand 1 starts with Ace');
  assert(greedyArrangement.hand2[0].rank === 'J', 'Greedy hand 2 starts with Jack');
  assert(greedyArrangement.hand3[0].rank === '6', 'Greedy hand 3 starts with 6');

  // Test 3: Balanced Strategy
  console.log('\n- Testing Balanced Strategy...');
  const balancedArrangement = balancedStrategy(mockCards);
  assert(balancedArrangement.hand1.length === 3, 'Balanced hand 1 has 3 cards');
  assert(balancedArrangement.hand2.length === 5, 'Balanced hand 2 has 5 cards');
  assert(balancedArrangement.hand3.length === 5, 'Balanced hand 3 has 5 cards');

  // Test 4: Run Optimizer
  console.log('\n- Testing runOptimizer...');
  const results = runOptimizer(randomStrategy, 10);
  assert(results.length === 10, 'runOptimizer runs for 10 iterations');

  console.log('\n🎉 All ArrangementOptimizer tests completed successfully!');
}

runArrangementOptimizerTests();
