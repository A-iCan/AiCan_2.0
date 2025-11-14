/**
 * Tests for Phase 6A Optimal DP Solver
 */

import { ArrangementOptimizer } from '../services/arrangementOptimizer';
import { Card } from '../types/chinesePoker';

describe('ArrangementOptimizer', () => {
  let optimizer: ArrangementOptimizer;

  beforeEach(() => {
    optimizer = new ArrangementOptimizer();
  });

  test('should optimize arrangement for 13 cards', async () => {
    const cards: Card[] = [
      { suit: '♠', rank: 'A' },
      { suit: '♠', rank: 'K' },
      { suit: '♠', rank: 'Q' },
      { suit: '♠', rank: 'J' },
      { suit: '♠', rank: '10' },
      { suit: '♥', rank: 'A' },
      { suit: '♥', rank: 'K' },
      { suit: '♦', rank: 'A' },
      { suit: '♦', rank: 'K' },
      { suit: '♣', rank: 'A' },
      { suit: '♣', rank: 'K' },
      { suit: '♣', rank: 'Q' },
      { suit: '♣', rank: 'J' },
    ];

    const result = await optimizer.optimize(cards, {
      numSimulations: 1000, // Reduced for test speed
      timeBudgetMs: 1000,
    });

    expect(result).toBeDefined();
    expect(result.arrangement).toBeDefined();
    expect(result.arrangement.front.cards).toHaveLength(3);
    expect(result.arrangement.middle.cards).toHaveLength(5);
    expect(result.arrangement.back.cards).toHaveLength(5);
    expect(result.ev).toBeDefined();
    expect(result.scoopProbability).toBeGreaterThanOrEqual(0);
    expect(result.scoopProbability).toBeLessThanOrEqual(1);
    expect(result.foulProbability).toBeGreaterThanOrEqual(0);
    expect(result.foulProbability).toBeLessThanOrEqual(1);
    expect(result.shouldSurrender).toBeDefined();
    expect(result.confidence).toBeGreaterThanOrEqual(0);
    expect(result.confidence).toBeLessThanOrEqual(1);
  });

  test('should reject invalid card count', async () => {
    const cards: Card[] = [
      { suit: '♠', rank: 'A' },
      { suit: '♠', rank: 'K' },
    ];

    await expect(optimizer.optimize(cards)).rejects.toThrow('Must provide exactly 13 cards');
  });

  test('should not produce foul arrangements', async () => {
    const cards: Card[] = Array.from({ length: 13 }, (_, i) => ({
      suit: ['♠', '♥', '♦', '♣'][i % 4],
      rank: ['A', 'K', 'Q', 'J', '10', '9', '8', '7', '6', '5', '4', '3', '2'][i],
    }));

    const result = await optimizer.optimize(cards, {
      numSimulations: 1000,
      timeBudgetMs: 1000,
    });

    // Verify arrangement is not a foul
    const frontStrength = calculateHandStrength(result.arrangement.front);
    const middleStrength = calculateHandStrength(result.arrangement.middle);
    const backStrength = calculateHandStrength(result.arrangement.back);

    expect(backStrength).toBeGreaterThanOrEqual(middleStrength);
    expect(middleStrength).toBeGreaterThanOrEqual(frontStrength);
  });
});

/**
 * Helper function to calculate hand strength
 */
function calculateHandStrength(hand: { cards: Card[] }): number {
  // Simplified strength calculation
  return hand.cards.reduce((sum, card) => {
    const rankValue = getRankValue(card.rank);
    return sum + rankValue;
  }, 0);
}

function getRankValue(rank: string): number {
  const values: Record<string, number> = {
    'A': 14, 'K': 13, 'Q': 12, 'J': 11,
    '10': 10, '9': 9, '8': 8, '7': 7, '6': 6,
    '5': 5, '4': 4, '3': 3, '2': 2,
  };
  return values[rank] || 0;
}

