/**
 * Unit tests for GTOHeuristics service.
 */

import { GTOHeuristics } from '../GTOHeuristics';
import { Card } from '../../types/chinesePoker';
import { HandEvaluator } from '../HandEvaluator';

describe('GTOHeuristics', () => {
  let heuristics: GTOHeuristics;
  let evaluator: HandEvaluator;

  beforeEach(() => {
    evaluator = new HandEvaluator();
    heuristics = new GTOHeuristics(evaluator);
  });

  describe('applyFivePairHeuristic', () => {
    it('should return null if the hand does not contain 5 pairs', () => {
      const cards: Card[] = [
        { suit: 'c', rank: 'A' }, { suit: 'd', rank: 'A' },
        { suit: 'c', rank: 'K' }, { suit: 'd', rank: 'K' },
        { suit: 'c', rank: 'Q' }, { suit: 'd', rank: 'Q' },
        { suit: 'c', rank: 'J' }, { suit: 'd', rank: 'J' },
        { suit: 'c', rank: 'T' }, { suit: 's', rank: '9' },
        { suit: 'h', rank: '8' }, { suit: 'c', rank: '7' },
        { suit: 'd', rank: '6' },
      ];
      const result = heuristics.apply(cards);
      expect(result).toBeNull();
    });

    it('should correctly apply the 5-pair setting rule', () => {
        const cards: Card[] = [
            { suit: 'c', rank: 'A' }, { suit: 'd', rank: 'A' },
            { suit: 'c', rank: 'K' }, { suit: 'd', rank: 'K' },
            { suit: 'c', rank: 'Q' }, { suit: 'd', rank: 'Q' },
            { suit: 'c', rank: 'J' }, { suit: 'd', rank: 'J' },
            { suit: 'c', rank: 'T' }, { suit: 'd', rank: 'T' },
            { suit: 's', rank: '9' },
            { suit: 'h', rank: '8' },
            { suit: 'c', rank: '7' },
        ];

        const result = heuristics.apply(cards);
        expect(result).not.toBeNull();

        // Front: Highest Pair (A) + Highest Kicker (9)
        expect(result.front.cards).toHaveLength(3);
        expect(result.front.cards.filter(c => c.rank === 'A').length).toBe(2);
        expect(result.front.cards.filter(c => c.rank === '9').length).toBe(1);

        // Middle: 3rd (Q) & 4th (J) pairs + Kicker (8)
        expect(result.middle.cards).toHaveLength(5);
        expect(result.middle.cards.filter(c => c.rank === 'Q').length).toBe(2);
        expect(result.middle.cards.filter(c => c.rank === 'J').length).toBe(2);
        expect(result.middle.cards.filter(c => c.rank === '8').length).toBe(1);

        // Back: 2nd (K) & 5th (T) pairs + Kicker (7)
        expect(result.back.cards).toHaveLength(5);
        expect(result.back.cards.filter(c => c.rank === 'K').length).toBe(2);
        expect(result.back.cards.filter(c => c.rank === 'T').length).toBe(2);
        expect(result.back.cards.filter(c => c.rank === '7').length).toBe(1);
    });
  });
});
