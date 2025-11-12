import { describe, it, expect } from 'vitest';
import { adaptiveBeam, handComplexity } from './adaptiveBeam';
import { Card } from './types';

function makeCard(r: number, s: 'C'|'D'|'H'|'S'): Card {
  return { r: r as any, s };
}

describe('Adaptive Beam Search', () => {
  describe('adaptiveBeam', () => {
    it('selects wide beam for straight flush potential', () => {
      // 5 hearts including A-K-Q-J-T (straight flush potential)
      const cards: Card[] = [
        makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H'),
        makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'C'), makeCard(6,'C'),
        makeCard(5,'S'), makeCard(4,'S'), makeCard(3,'S'), makeCard(2,'S')
      ];
      const params = adaptiveBeam(cards);
      expect(params.backTopK).toBe(200);
      expect(params.middleTopK).toBe(200);
    });

    it('selects wide beam for quads', () => {
      const cards: Card[] = [
        makeCard(14,'H'), makeCard(14,'D'), makeCard(14,'C'), makeCard(14,'S'), // Four aces
        makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'D'), makeCard(10,'D'),
        makeCard(9,'C'), makeCard(8,'C'), makeCard(7,'S'), makeCard(6,'S'), makeCard(5,'S')
      ];
      const params = adaptiveBeam(cards);
      expect(params.backTopK).toBe(200);
      expect(params.middleTopK).toBe(200);
    });

    it('selects standard beam for multiple pairs', () => {
      const cards: Card[] = [
        makeCard(14,'H'), makeCard(14,'D'), // Pair A
        makeCard(13,'H'), makeCard(13,'D'), // Pair K
        makeCard(12,'H'), makeCard(12,'D'), // Pair Q
        makeCard(11,'C'), makeCard(10,'C'), makeCard(9,'S'),
        makeCard(8,'S'), makeCard(7,'S'), makeCard(6,'S'), makeCard(5,'S')
      ];
      const params = adaptiveBeam(cards);
      expect(params.backTopK).toBe(80);
      expect(params.middleTopK).toBe(80);
    });

    it('selects standard beam for trips', () => {
      const cards: Card[] = [
        makeCard(14,'H'), makeCard(14,'D'), makeCard(14,'C'), // Trips A
        makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'D'), makeCard(10,'D'),
        makeCard(9,'C'), makeCard(8,'C'), makeCard(7,'S'), makeCard(6,'S'),
        makeCard(5,'S'), makeCard(4,'S')
      ];
      const params = adaptiveBeam(cards);
      expect(params.backTopK).toBe(80);
      expect(params.middleTopK).toBe(80);
    });

    it('selects narrow beam for low-variance hand', () => {
      // Mostly high cards, no pairs, suits distributed (no flush potential)
      const cards: Card[] = [
        makeCard(14,'H'), makeCard(13,'D'), makeCard(12,'C'), makeCard(11,'S'),
        makeCard(10,'H'), makeCard(9,'D'), makeCard(8,'C'), makeCard(7,'S'),
        makeCard(6,'H'), makeCard(5,'D'), makeCard(4,'C'), makeCard(3,'S'), makeCard(2,'H')
      ];
      const params = adaptiveBeam(cards);
      expect(params.backTopK).toBe(30);
      expect(params.middleTopK).toBe(30);
    });

    it('throws error for non-13-card input', () => {
      const cards: Card[] = [
        makeCard(14,'H'), makeCard(13,'D'), makeCard(12,'H')
      ];
      expect(() => adaptiveBeam(cards)).toThrow('adaptiveBeam requires exactly 13 cards');
    });
  });

  describe('handComplexity', () => {
    it('returns low complexity for high-card hand', () => {
      const cards: Card[] = [
        makeCard(14,'H'), makeCard(13,'D'), makeCard(12,'C'), makeCard(11,'S'),
        makeCard(10,'H'), makeCard(9,'D'), makeCard(8,'C'), makeCard(7,'S'),
        makeCard(6,'H'), makeCard(5,'D'), makeCard(4,'C'), makeCard(3,'S'), makeCard(2,'H')
      ];
      const complexity = handComplexity(cards);
      expect(complexity).toBeLessThan(20);
    });

    it('returns medium complexity for hand with pairs', () => {
      const cards: Card[] = [
        makeCard(14,'H'), makeCard(14,'D'),
        makeCard(13,'H'), makeCard(13,'D'),
        makeCard(12,'C'), makeCard(12,'S'),
        makeCard(11,'C'), makeCard(10,'C'), makeCard(9,'S'),
        makeCard(8,'S'), makeCard(7,'H'), makeCard(6,'D'), makeCard(5,'H')
      ];
      const complexity = handComplexity(cards);
      expect(complexity).toBeGreaterThanOrEqual(30);
      expect(complexity).toBeLessThanOrEqual(50);
    });

    it('returns high complexity for straight flush potential', () => {
      const cards: Card[] = [
        makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H'),
        makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'C'), makeCard(6,'C'),
        makeCard(5,'S'), makeCard(4,'S'), makeCard(3,'S'), makeCard(2,'S')
      ];
      const complexity = handComplexity(cards);
      expect(complexity).toBeGreaterThanOrEqual(30);
    });

    it('returns very high complexity for quads with flush potential', () => {
      const cards: Card[] = [
        makeCard(14,'H'), makeCard(14,'D'), makeCard(14,'C'), makeCard(14,'S'), // Quads
        makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H'), makeCard(9,'H'), // 5 hearts (flush)
        makeCard(8,'C'), makeCard(7,'C'), makeCard(6,'S'), makeCard(5,'S')
      ];
      const complexity = handComplexity(cards);
      expect(complexity).toBeGreaterThanOrEqual(55);
    });

    it('caps complexity at 100', () => {
      // Construct a maximally complex hand
      const cards: Card[] = [
        makeCard(14,'H'), makeCard(14,'D'), makeCard(14,'C'), makeCard(14,'S'), // Quads (25)
        makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H'), makeCard(9,'H'), // 5 hearts flush (30)
        makeCard(8,'D'), makeCard(7,'D'), makeCard(6,'D'), makeCard(5,'D') // 4 diamonds
      ];
      const complexity = handComplexity(cards);
      expect(complexity).toBeLessThanOrEqual(100);
    });

    it('returns consistent results for same hand', () => {
      const cards: Card[] = [
        makeCard(14,'H'), makeCard(14,'D'),
        makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'D'), makeCard(10,'D'),
        makeCard(9,'C'), makeCard(8,'C'), makeCard(7,'S'), makeCard(6,'S'),
        makeCard(5,'S'), makeCard(4,'S'), makeCard(3,'S')
      ];
      const c1 = handComplexity(cards);
      const c2 = handComplexity(cards);
      expect(c1).toBe(c2);
    });
  });
});
