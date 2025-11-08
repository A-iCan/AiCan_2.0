/**
 * Tests for HandArrangementService.
 */
import { HandArrangementService } from '../HandArrangement';
import { Card } from '../../types/chinesePoker';

describe('HandArrangementService', () => {
  it('should generate a valid number of arrangements', () => {
    const service = new HandArrangementService();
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

    const arrangements = service.generateValidArrangements(cards);
    expect(arrangements.length).toBeGreaterThan(0);
  });
});
