import GameEngine, { Suit, Rank, Card } from './GameEngine.js';
import assert from 'assert';
import fs from 'fs';

// --- Test Data ---

const createHand = (ranks: Rank[], suit: Suit = Suit.Hearts): Card[] => {
  return ranks.map(rank => ({ rank, suit }));
};

const straightFlush = createHand([Rank.Ace, Rank.King, Rank.Queen, Rank.Jack, Rank.Ten], Suit.Spades);

const validArrangement: Card[] = [
    // Front (3 cards) - High Card
    { suit: Suit.Hearts, rank: Rank.Two },
    { suit: Suit.Diamonds, rank: Rank.Three },
    { suit: Suit.Clubs, rank: Rank.Five },
    // Middle (5 cards) - Pair of Sixes
    { suit: Suit.Hearts, rank: Rank.Six },
    { suit: Suit.Diamonds, rank: Rank.Six },
    { suit: Suit.Clubs, rank: Rank.Seven },
    { suit: Suit.Spades, rank: Rank.Eight },
    { suit: Suit.Hearts, rank: Rank.Nine },
    // Back (5 cards) - Flush
    { suit: Suit.Clubs, rank: Rank.Ace },
    { suit: Suit.Clubs, rank: Rank.King },
    { suit: Suit.Clubs, rank: Rank.Queen },
    { suit: Suit.Clubs, rank: Rank.Jack },
    { suit: Suit.Clubs, rank: Rank.Two },
];

const weakerValidArrangement: Card[] = [
    // Front (3 cards) - High Card 4-high
    { suit: Suit.Hearts, rank: Rank.Two },
    { suit: Suit.Diamonds, rank: Rank.Three },
    { suit: Suit.Clubs, rank: Rank.Four },
    // Middle (5 cards) - Pair of Fives
    { suit: Suit.Hearts, rank: Rank.Five },
    { suit: Suit.Diamonds, rank: Rank.Five },
    { suit: Suit.Clubs, rank: Rank.Seven },
    { suit: Suit.Spades, rank: Rank.Eight },
    { suit: Suit.Hearts, rank: Rank.Nine },
    // Back (5 cards) - Pair of Kings
    { suit: Suit.Clubs, rank: Rank.King },
    { suit: Suit.Hearts, rank: Rank.King },
    { suit: Suit.Clubs, rank: Rank.Queen },
    { suit: Suit.Clubs, rank: Rank.Jack },
    { suit: Suit.Clubs, rank: Rank.Two },
];

const invalidArrangement: Card[] = [
    // Front (3 cards) - Three of a Kind (too strong)
    { suit: Suit.Hearts, rank: Rank.Ace },
    { suit: Suit.Diamonds, rank: Rank.Ace },
    { suit: Suit.Clubs, rank: Rank.Ace },
    // Middle (5 cards) - Pair of Sixes
    { suit: Suit.Hearts, rank: Rank.Six },
    { suit: Suit.Diamonds, rank: Rank.Six },
    { suit: Suit.Clubs, rank: Rank.Seven },
    { suit: Suit.Spades, rank: Rank.Eight },
    { suit: Suit.Hearts, rank: Rank.Nine },
    // Back (5 cards) - High Card (FIXED: was a flush)
    { suit: Suit.Hearts, rank: Rank.King },
    { suit: Suit.Clubs, rank: Rank.Ten },
    { suit: Suit.Clubs, rank: Rank.Five },
    { suit: Suit.Clubs, rank: Rank.Three },
    { suit: Suit.Clubs, rank: Rank.Two },
];

// --- Tests ---

const tests = [
  // --- Deal Validation (10 tests) ---
  {
    name: 'deal() should return 4 hands',
    test: () => {
      const gameEngine = new GameEngine();
      const hands = gameEngine.deal();
      assert.strictEqual(hands.length, 4);
    }
  },
  {
    name: 'deal() should return hands of 13 cards each',
    test: () => {
      const gameEngine = new GameEngine();
      const hands = gameEngine.deal();
      hands.forEach(hand => {
        assert.strictEqual(hand.length, 13);
      });
    }
  },
    {
    name: 'deal() should not deal duplicate cards',
    test: () => {
      const gameEngine = new GameEngine();
      const hands = gameEngine.deal();
      const allCards = hands.flat();
      const uniqueCards = new Set(allCards.map(card => JSON.stringify(card)));
      assert.strictEqual(allCards.length, uniqueCards.size);
    }
  },
  {
    name: 'deal() should deal all 52 cards',
    test: () => {
        const gameEngine = new GameEngine();
        const hands = gameEngine.deal();
        const allCards = hands.flat();
        assert.strictEqual(allCards.length, 52);
    }
  },
    {
    name: 'deal() hands should not contain null or undefined cards',
    test: () => {
        const gameEngine = new GameEngine();
        const hands = gameEngine.deal();
        hands.forEach(hand => {
            hand.forEach(card => {
                assert.ok(card !== null && card !== undefined);
            });
        });
    }
  },
  {
    name: 'GameEngine constructor should create a deck of 52 cards',
    test: () => {
        const gameEngine = new GameEngine();
        assert.strictEqual(gameEngine.deck.length, 52);
    }
  },
  {
    name: 'deal() should reduce the deck size to 0 after dealing',
    test: () => {
        const gameEngine = new GameEngine();
        gameEngine.deal();
        assert.strictEqual(gameEngine.deck.length, 0);
    }
  },
    {
    name: "deal() card objects should have 'suit' and 'rank' properties",
    test: () => {
        const gameEngine = new GameEngine();
        const hands = gameEngine.deal();
        hands.forEach(hand => {
            hand.forEach(card => {
                assert.ok(card.hasOwnProperty('suit'));
                assert.ok(card.hasOwnProperty('rank'));
            });
        });
    }
  },
  {
    name: "deal() card 'suit' property should be a number",
    test: () => {
        const gameEngine = new GameEngine();
        const hands = gameEngine.deal();
        hands.forEach(hand => {
            hand.forEach(card => {
                assert.strictEqual(typeof card.suit, 'number');
            });
        });
    }
  },
  {
    name: "deal() card 'rank' property should be a number",
    test: () => {
        const gameEngine = new GameEngine();
        const hands = gameEngine.deal();
        hands.forEach(hand => {
            hand.forEach(card => {
                assert.strictEqual(typeof card.rank, 'number');
            });
        });
    }
  },

  // --- Arrangement Checking (5 tests) ---
  {
    name: 'checkArrangement() should return true for a valid arrangement',
    test: () => {
        const gameEngine = new GameEngine();
        assert.strictEqual(gameEngine.checkArrangement(validArrangement), true);
    }
  },
  {
    name: 'checkArrangement() should return false for an invalid arrangement (back < middle)',
    test: () => {
        const gameEngine = new GameEngine();
        assert.strictEqual(gameEngine.checkArrangement(invalidArrangement), false);
    }
  },
    {
    name: 'checkArrangement() should return false for a hand not equal to 13 cards',
    test: () => {
        const gameEngine = new GameEngine();
        const shortHand = validArrangement.slice(0, 12);
        assert.strictEqual(gameEngine.checkArrangement(shortHand), false);
    }
  },
    {
      name: 'checkArrangement() should return true for a simple valid arrangement',
      test: () => {
          const gameEngine = new GameEngine();
          const hand: Card[] = [
              // Front: K high
              { suit: Suit.Hearts, rank: Rank.King },
              { suit: Suit.Diamonds, rank: Rank.Queen },
              { suit: Suit.Clubs, rank: Rank.Jack },
              // Middle: Pair of Twos
              { suit: Suit.Hearts, rank: Rank.Two },
              { suit: Suit.Diamonds, rank: Rank.Two },
              { suit: Suit.Clubs, rank: Rank.Seven },
              { suit: Suit.Spades, rank: Rank.Eight },
              { suit: Suit.Hearts, rank: Rank.Nine },
              // Back: Pair of Threes
              { suit: Suit.Clubs, rank: Rank.Three },
              { suit: Suit.Hearts, rank: Rank.Three },
              { suit: Suit.Spades, rank: Rank.Queen },
              { suit: Suit.Spades, rank: Rank.Jack },
              { suit: Suit.Spades, rank: Rank.Two },
          ];
          assert.strictEqual(gameEngine.checkArrangement(hand), true, "A simple valid arrangement should pass");
      }
  },
    {
      name: 'checkArrangement() should handle edge case with Ace-low straight',
      test: () => {
          const gameEngine = new GameEngine();
          const aceLowStraight = createHand([Rank.Ace, Rank.Two, Rank.Three, Rank.Four, Rank.Five]);
          const hand = [...validArrangement.slice(0,3), ...aceLowStraight, ...straightFlush];
          assert.strictEqual(gameEngine.checkArrangement(hand), true);
      }
  },

  // --- Game Flow (5 tests) ---
  {
      name: 'compareHands() should return positive score when player 1 wins',
      test: () => {
          const gameEngine = new GameEngine();
          assert.ok(gameEngine.compareHands(validArrangement, weakerValidArrangement) > 0);
      }
  },
    {
      name: 'compareHands() should return negative score when player 2 wins',
      test: () => {
          const gameEngine = new GameEngine();
          assert.ok(gameEngine.compareHands(weakerValidArrangement, validArrangement) < 0);
      }
  },
  {
      name: 'compareHands() should return 0 for identical hands',
       test: () => {
          const gameEngine = new GameEngine();
          assert.strictEqual(gameEngine.compareHands(validArrangement, validArrangement), 0);
      }
  },
    {
      name: 'evaluateHand() should correctly identify a Straight Flush',
      test: () => {
          const gameEngine = new GameEngine();
          const result = gameEngine.evaluateHand(straightFlush);
          assert.strictEqual(result.rank, 8); // HandRank.StraightFlush
      }
  },
  {
      name: 'evaluateHand() should throw an error for invalid hand size',
      test: () => {
          const gameEngine = new GameEngine();
          assert.throws(() => gameEngine.evaluateHand(createHand([Rank.Ace, Rank.Two])), Error);
      }
  }
];

// --- Test Runner ---

const results = {
  success: true,
  numTests: tests.length,
  testResults: []
};

tests.forEach(test => {
  try {
    test.test();
    results.testResults.push({
      name: test.name,
      passed: true
    });
  } catch (error) {
    results.success = false;
    results.testResults.push({
      name: test.name,
      passed: false,
      error: error.message
    });
  }
});

fs.writeFileSync('binh0-results-integration-tests.json', JSON.stringify(results, null, 2));

if (!results.success) {
  console.error(`${results.testResults.filter(r => !r.passed).length} of ${results.numTests} tests failed.`);
  process.exit(1);
} else {
  console.log(`All ${results.numTests} tests passed.`);
}
