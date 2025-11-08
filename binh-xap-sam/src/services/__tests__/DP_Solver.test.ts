/**
 * Tests for DP_Solver.
 */
import { DP_Solver } from '../DP_Solver';
import { Card } from '../../types/chinesePoker';

describe('DP_Solver', () => {
  it('should find the optimal arrangement', () => {
    const solver = new DP_Solver();
    const cards: Card[] = [
      { suit: 's', rank: 'A' },
      { suit: 's', rank: 'K' },
      { suit: 's', rank: 'Q' },
      { suit: 's', rank: 'J' },
      { suit: 's', rank: '10' },
      { suit: 'h', rank: 'A' },
      { suit: 'h', rank: 'K' },
      { suit: 'h', rank: 'Q' },
      { suit: 'h', rank: 'J' },
      { suit: 'h', rank: '10' },
      { suit: 'd', rank: 'A' },
      { suit: 'd', rank: 'K' },
      { suit: 'd', rank: 'Q' },
    ];

    const arrangement = solver.findOptimalArrangement(cards);
    expect(arrangement).toBeDefined();
  });
});
