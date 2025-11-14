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

  // Regression tests for PR #1019 bugs
  describe('getTValue (Codex Bug #1019)', () => {
    it('uses the correct Student-t value for small N (N=5, df=4)', () => {
      // N=5, so df=4. t-value should be 2.776
      const n = 5;
      const t = getTValue(n);
      expect(t).toBe(2.776);
    });

    it('uses the Z-score (1.96) for large N (N>30)', () => {
      const n = 100; // N > 30
      const t = getTValue(n);
      expect(t).toBe(1.96);
    });

    it('returns Infinity for N=1 (undefined CI)', () => {
      const n = 1;
      const t = getTValue(n);
      expect(t).toBe(Infinity);
    });

    it('uses correct t-value for N=10 (df=9)', () => {
      const n = 10;
      const t = getTValue(n);
      expect(t).toBe(2.262);
    });
  });
});
