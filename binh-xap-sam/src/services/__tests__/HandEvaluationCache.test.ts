/**
 * Tests for HandEvaluationCache.
 */
import { HandEvaluationCache } from '../HandEvaluationCache';
import { Card, Hand } from '../../types/chinesePoker';

describe('HandEvaluationCache', () => {
  it('should cache hand evaluations', () => {
    const cache = new HandEvaluationCache();
    const cards: Card[] = [
      { suit: 's', rank: 'A' },
      { suit: 's', rank: 'K' },
      { suit: 's', rank: 'Q' },
      { suit: 's', rank: 'J' },
      { suit: 's', rank: '10' },
    ];
    const hand: Hand = { cards };
    const key = cache.getCacheKey(cards);

    cache.set(key, hand);
    const cachedHand = cache.get(key);

    expect(cachedHand).toEqual(hand);
  });
});
