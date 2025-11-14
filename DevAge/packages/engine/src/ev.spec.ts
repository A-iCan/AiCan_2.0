import { describe, it, expect } from 'vitest';
import { estimateEV, getTValue } from './ev';
import { Card, Arrangement } from './types';
import { ClosedFaceBaseline } from './royalties';
import { parseCard, parse13 } from './cards';

function makeCard(r: number, s: 'C'|'D'|'H'|'S'): Card {
  return { r: r as any, s };
}

// Helper to create a standard 52-card deck
function createDeck(): Card[] {
  const deck: Card[] = [];
  const suits: ('C'|'D'|'H'|'S')[] = ['C', 'D', 'H', 'S'];
  for (let r = 2; r <= 14; r++) {
    for (const s of suits) {
      deck.push(makeCard(r, s));
    }
  }
  return deck;
}

describe('EV Estimation with Confidence Intervals', () => {
  describe('estimateEV', () => {
    it('returns zero EV for empty samples', () => {
      const myArrangement: Arrangement = {
        back: [makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H')],
        middle: [makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'D'), makeCard(6,'D'), makeCard(5,'D')],
        front: [makeCard(4,'C'), makeCard(3,'C'), makeCard(2,'C')]
      };
      const result = estimateEV(myArrangement, ClosedFaceBaseline, [], createDeck());

      expect(result.mean).toBe(0);
      expect(result.sd).toBe(0);
      expect(result.n).toBe(0);
      expect(result.pScoop).toBe(0);
      expect(result.ci95).toEqual([0, 0]);
      expect(result.convergence).toBe(false);
    });

    it('includes confidence interval in result', () => {
      const myArrangement: Arrangement = {
        back: [makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H')],
        middle: [makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'D'), makeCard(6,'D'), makeCard(5,'D')],
        front: [makeCard(4,'C'), makeCard(3,'C'), makeCard(2,'C')]
      };

      // Create sample opponent hands (just a few for testing)
      const samples: Card[][] = [
        [
          makeCard(14,'D'), makeCard(13,'D'), makeCard(12,'D'), makeCard(11,'D'), makeCard(10,'D'),
          makeCard(9,'C'), makeCard(8,'C'), makeCard(7,'C'), makeCard(6,'C'), makeCard(5,'C'),
          makeCard(4,'S'), makeCard(3,'S'), makeCard(2,'S')
        ],
        [
          makeCard(14,'C'), makeCard(14,'S'), makeCard(13,'C'), makeCard(12,'C'), makeCard(11,'C'),
          makeCard(9,'S'), makeCard(8,'S'), makeCard(7,'S'), makeCard(6,'S'), makeCard(5,'S'),
          makeCard(4,'H'), makeCard(3,'H'), makeCard(2,'H')
        ]
      ];

      const result = estimateEV(myArrangement, ClosedFaceBaseline, samples, createDeck());

      expect(result.ci95).toBeDefined();
      expect(result.ci95[0]).toBeLessThanOrEqual(result.mean);
      expect(result.ci95[1]).toBeGreaterThanOrEqual(result.mean);
    });

    it('indicates convergence status', () => {
      const myArrangement: Arrangement = {
        back: [makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H')],
        middle: [makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'D'), makeCard(6,'D'), makeCard(5,'D')],
        front: [makeCard(4,'C'), makeCard(3,'C'), makeCard(2,'C')]
      };

      const samples: Card[][] = [
        [
          makeCard(14,'D'), makeCard(13,'D'), makeCard(12,'D'), makeCard(11,'D'), makeCard(10,'D'),
          makeCard(9,'C'), makeCard(8,'C'), makeCard(7,'C'), makeCard(6,'C'), makeCard(5,'C'),
          makeCard(4,'S'), makeCard(3,'S'), makeCard(2,'S')
        ]
      ];

      const result = estimateEV(myArrangement, ClosedFaceBaseline, samples, createDeck());

      expect(result.convergence).toBeDefined();
      expect(typeof result.convergence).toBe('boolean');
    });

    it('converges with identical samples', () => {
      const myArrangement: Arrangement = {
        back: [makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H')],
        middle: [makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'D'), makeCard(6,'D'), makeCard(5,'D')],
        front: [makeCard(4,'C'), makeCard(4,'S'), makeCard(3,'C')]
      };

      // Create 10 identical opponent hands for consistent EV
      const sampleHand = [
        makeCard(14,'D'), makeCard(13,'D'), makeCard(12,'D'), makeCard(11,'D'), makeCard(10,'D'),
        makeCard(9,'C'), makeCard(8,'C'), makeCard(7,'C'), makeCard(6,'C'), makeCard(5,'C'),
        makeCard(4,'D'), makeCard(3,'S'), makeCard(2,'S')
      ];
      const samples: Card[][] = Array(10).fill(sampleHand);

      const result = estimateEV(myArrangement, ClosedFaceBaseline, samples, createDeck());

      // With identical samples, SD should be 0 and CI width should be 0
      expect(result.sd).toBe(0);
      expect(result.convergence).toBe(true);
      expect(result.ci95[1] - result.ci95[0]).toBeLessThan(0.5);
    });

    it('calculates pScoop correctly', () => {
      const myArrangement: Arrangement = {
        back: [makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H')],
        middle: [makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'D'), makeCard(6,'D'), makeCard(5,'D')],
        front: [makeCard(4,'C'), makeCard(4,'S'), makeCard(4,'D')]
      };

      const samples: Card[][] = [
        [
          makeCard(14,'D'), makeCard(13,'D'), makeCard(12,'D'), makeCard(11,'D'), makeCard(10,'D'),
          makeCard(9,'C'), makeCard(8,'C'), makeCard(7,'C'), makeCard(6,'C'), makeCard(5,'C'),
          makeCard(3,'H'), makeCard(3,'S'), makeCard(2,'S')
        ],
        [
          makeCard(14,'C'), makeCard(14,'S'), makeCard(13,'C'), makeCard(12,'C'), makeCard(11,'C'),
          makeCard(9,'S'), makeCard(8,'S'), makeCard(7,'S'), makeCard(6,'S'), makeCard(5,'S'),
          makeCard(3,'D'), makeCard(3,'C'), makeCard(2,'H')
        ]
      ];

      const result = estimateEV(myArrangement, ClosedFaceBaseline, samples, createDeck());

      expect(result.pScoop).toBeGreaterThanOrEqual(0);
      expect(result.pScoop).toBeLessThanOrEqual(1);
    });

    it('has wider CI with high variance samples', () => {
      const myArrangement: Arrangement = {
        back: [makeCard(7,'H'), makeCard(7,'D'), makeCard(6,'H'), makeCard(6,'D'), makeCard(5,'H')],
        middle: [makeCard(9,'D'), makeCard(8,'D'), makeCard(4,'C'), makeCard(3,'C'), makeCard(2,'C')],
        front: [makeCard(14,'C'), makeCard(13,'C'), makeCard(12,'C')]
      };

      const samples: Card[][] = [
        // Strong opponent hand
        [
          makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H'),
          makeCard(14,'D'), makeCard(13,'D'), makeCard(12,'D'), makeCard(11,'D'), makeCard(10,'D'),
          makeCard(14,'S'), makeCard(13,'S'), makeCard(12,'S')
        ],
        // Weak opponent hand
        [
          makeCard(9,'H'), makeCard(8,'H'), makeCard(7,'C'), makeCard(6,'C'), makeCard(5,'C'),
          makeCard(9,'C'), makeCard(8,'C'), makeCard(4,'H'), makeCard(3,'H'), makeCard(2,'H'),
          makeCard(9,'S'), makeCard(8,'S'), makeCard(7,'S')
        ]
      ];

      const result = estimateEV(myArrangement, ClosedFaceBaseline, samples, createDeck());

      // High variance should lead to wider CI
      const ciWidth = result.ci95[1] - result.ci95[0];
      expect(ciWidth).toBeGreaterThan(0);
    });
  });

  describe('getTValue - Student-t Distribution (PR #1019 regression tests)', () => {
    it('returns correct Student-t value for N=5 (df=4, t=2.776)', () => {
      // PR #1019 bug: Used hardcoded t=2.0 instead of rigorous lookup
      // N=5 → df=4 → t(0.975, 4) = 2.776
      const t = getTValue(5);
      expect(t).toBe(2.776);
    });

    it('returns correct Student-t value for N=10 (df=9, t=2.262)', () => {
      // N=10 → df=9 → t(0.975, 9) = 2.262
      const t = getTValue(10);
      expect(t).toBe(2.262);
    });

    it('returns Z-score (1.96) for large N (N>30)', () => {
      // For N > 30 (df >= 30), Normal distribution approximation is valid
      const t100 = getTValue(100);
      expect(t100).toBe(1.96);

      const t50 = getTValue(50);
      expect(t50).toBe(1.96);
    });

    it('returns Student-t value for N=30 (df=29, t=2.045)', () => {
      // N=30 still uses table lookup (df=29 < 30)
      const t = getTValue(30);
      expect(t).toBe(2.045);
    });

    it('returns Infinity for N=1 (CI undefined)', () => {
      // With N=1, sample std dev is undefined, CI is infinite
      const t = getTValue(1);
      expect(t).toBe(Infinity);
    });

    it('returns Infinity for N=0 (invalid)', () => {
      const t = getTValue(0);
      expect(t).toBe(Infinity);
    });
  });
});
