
// Defs for card suits and ranks
const suits = ['H', 'D', 'C', 'S'];
const ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A'];

// Represents a card
interface Card {
  suit: string;
  rank: string;
}

// Represents a hand of cards
type Hand = Card[];

// Represents a complete arrangement of 13 cards into 3 hands
interface Arrangement {
  hand1: Hand;
  hand2: Hand;
  hand3: Hand;
}

// --- Strategy Implementations ---

// Randomly arranges the cards
function randomStrategy(cards: Card[]): Arrangement {
  const shuffled = cards.sort(() => Math.random() - 0.5);
  return {
    hand1: shuffled.slice(0, 3),
    hand2: shuffled.slice(3, 8),
    hand3: shuffled.slice(8, 13),
  };
}

// Arranges cards with the strongest ones first
function greedyStrategy(cards: Card[]): Arrangement {
  const sorted = cards.sort((a, b) => ranks.indexOf(b.rank) - ranks.indexOf(a.rank));
  return {
    hand1: sorted.slice(0, 3),
    hand2: sorted.slice(3, 8),
    hand3: sorted.slice(8, 13),
  };
}

// Balances the strength of the hands
function balancedStrategy(cards: Card[]): Arrangement {
    const sorted = cards.sort((a, b) => ranks.indexOf(b.rank) - ranks.indexOf(a.rank));
    const hand1: Hand = [];
    const hand2: Hand = [];
    const hand3: Hand = [];

    // Distribute cards to ensure balanced hands of sizes 3, 5, and 5
    hand1.push(sorted[0]);
    hand2.push(sorted[1]);
    hand3.push(sorted[2]);

    hand2.push(sorted[3]);
    hand3.push(sorted[4]);

    hand1.push(sorted[5]);
    hand2.push(sorted[6]);
    hand3.push(sorted[7]);

    hand2.push(sorted[8]);
    hand3.push(sorted[9]);

    hand1.push(sorted[10]);
    hand2.push(sorted[11]);
    hand3.push(sorted[12]);

    return { hand1, hand2, hand3 };
}

// --- Main Optimizer ---

// Runs the given strategy for a number of iterations and returns the results
function runOptimizer(strategy: (cards: Card[]) => Arrangement, iterations: number): Arrangement[] {
  const results: Arrangement[] = [];
  for (let i = 0; i < iterations; i++) {
    const deck = suits.flatMap(suit => ranks.map(rank => ({ suit, rank })));
    const shuffled = deck.sort(() => Math.random() - 0.5);
    const cards = shuffled.slice(0, 13);
    results.push(strategy(cards));
  }
  return results;
}

export {
  randomStrategy,
  greedyStrategy,
  balancedStrategy,
  runOptimizer,
  Card,
  Arrangement,
  Hand,
};
