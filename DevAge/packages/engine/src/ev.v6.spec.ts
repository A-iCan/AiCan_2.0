/**
 * V6 GTO-Ops: Comprehensive Test Suite for Statistical Solver
 * 
 * Tests the rigorous statistical solver with focus on:
 * - Statistical correctness (confidence intervals, convergence)
 * - Variance reduction effectiveness
 * - Convergence rate validation
 * - Backward compatibility
 */

import { describe, it, expect } from 'vitest';
import { estimateEVV6, estimateEV } from './ev.v6';
import { Card, Arrangement } from './types';
import { ClosedFaceBaseline } from './royalties';

function makeCard(r: number, s: 'C' | 'D' | 'H' | 'S'): Card {
  return { r: r as any, s };
}

function createDeck(): Card[] {
  const deck: Card[] = [];
  const suits: ('C' | 'D' | 'H' | 'S')[] = ['C', 'D', 'H', 'S'];
  for (let r = 2; r <= 14; r++) {
    for (const s of suits) {
      deck.push(makeCard(r, s));
    }
  }
  return deck;
}

describe('V6 GTO-Ops: Statistical Solver', () => {
  describe('estimateEVV6', () => {
    it('returns zero EV for empty samples', () => {
      const myArrangement: Arrangement = {
        back: [
          makeCard(14, 'H'), makeCard(13, 'H'), makeCard(12, 'H'), makeCard(11, 'H'), makeCard(10, 'H'),
        ],
        middle: [
          makeCard(9, 'D'), makeCard(8, 'D'), makeCard(7, 'D'), makeCard(6, 'D'), makeCard(5, 'D'),
        ],
        front: [makeCard(4, 'C'), makeCard(3, 'C'), makeCard(2, 'C')],
      };

      const result = estimateEVV6(myArrangement, ClosedFaceBaseline, [], createDeck(), {
        minSamples: 1,
        maxSamples: 10,
      });

      expect(result.mean).toBe(0);
      expect(result.sd).toBe(0);
      expect(result.n).toBe(0);
      expect(result.pScoop).toBe(0);
      expect(result.ci95).toEqual([0, 0]);
      expect(result.convergence).toBe(false);
    });

    it('includes enhanced statistical metrics', () => {
      const myArrangement: Arrangement = {
        back: [
          makeCard(14, 'H'), makeCard(13, 'H'), makeCard(12, 'H'), makeCard(11, 'H'), makeCard(10, 'H'),
        ],
        middle: [
          makeCard(9, 'D'), makeCard(8, 'D'), makeCard(7, 'D'), makeCard(6, 'D'), makeCard(5, 'D'),
        ],
        front: [makeCard(4, 'C'), makeCard(3, 'C'), makeCard(2, 'C')],
      };

      const samples: Card[][] = [
        [
          makeCard(14, 'D'), makeCard(13, 'D'), makeCard(12, 'D'), makeCard(11, 'D'), makeCard(10, 'D'),
          makeCard(9, 'C'), makeCard(8, 'C'), makeCard(7, 'C'), makeCard(6, 'C'), makeCard(5, 'C'),
          makeCard(4, 'S'), makeCard(3, 'S'), makeCard(2, 'S'),
        ],
      ];

      const result = estimateEVV6(myArrangement, ClosedFaceBaseline, samples, createDeck());

      expect(result.varianceReduction).toBeDefined();
      expect(result.convergenceRate).toBeDefined();
      expect(typeof result.varianceReduction).toBe('number');
      expect(typeof result.convergenceRate).toBe('number');
    });

    it('detects convergence with sufficient samples', () => {
      const myArrangement: Arrangement = {
        back: [
          makeCard(14, 'H'), makeCard(13, 'H'), makeCard(12, 'H'), makeCard(11, 'H'), makeCard(10, 'H'),
        ],
        middle: [
          makeCard(9, 'D'), makeCard(8, 'D'), makeCard(7, 'D'), makeCard(6, 'D'), makeCard(5, 'D'),
        ],
        front: [makeCard(4, 'C'), makeCard(4, 'S'), makeCard(3, 'C')],
      };

      // Create identical samples for deterministic convergence
      const sampleHand = [
        makeCard(14, 'D'), makeCard(13, 'D'), makeCard(12, 'D'), makeCard(11, 'D'), makeCard(10, 'D'),
        makeCard(9, 'C'), makeCard(8, 'C'), makeCard(7, 'C'), makeCard(6, 'C'), makeCard(5, 'C'),
        makeCard(4, 'D'), makeCard(3, 'S'), makeCard(2, 'S'),
      ];
      const samples: Card[][] = Array(50).fill(sampleHand);

      const result = estimateEVV6(myArrangement, ClosedFaceBaseline, samples, createDeck(), {
        minSamples: 30,
        convergenceThreshold: 0.5,
      });

      // With identical samples, should converge
      expect(result.sd).toBe(0);
      expect(result.convergence).toBe(true);
      expect(result.ci95[1] - result.ci95[0]).toBeLessThan(0.5);
    });

    it('respects maxSamples limit', () => {
      const myArrangement: Arrangement = {
        back: [
          makeCard(14, 'H'), makeCard(13, 'H'), makeCard(12, 'H'), makeCard(11, 'H'), makeCard(10, 'H'),
        ],
        middle: [
          makeCard(9, 'D'), makeCard(8, 'D'), makeCard(7, 'D'), makeCard(6, 'D'), makeCard(5, 'D'),
        ],
        front: [makeCard(4, 'C'), makeCard(3, 'C'), makeCard(2, 'C')],
      };

      const sampleHand = [
        makeCard(14, 'D'), makeCard(13, 'D'), makeCard(12, 'D'), makeCard(11, 'D'), makeCard(10, 'D'),
        makeCard(9, 'C'), makeCard(8, 'C'), makeCard(7, 'C'), makeCard(6, 'C'), makeCard(5, 'C'),
        makeCard(4, 'S'), makeCard(3, 'S'), makeCard(2, 'S'),
      ];
      const samples: Card[][] = Array(200).fill(sampleHand);

      const result = estimateEVV6(myArrangement, ClosedFaceBaseline, samples, createDeck(), {
        maxSamples: 100,
      });

      expect(result.n).toBeLessThanOrEqual(100);
    });

    it('calculates variance reduction correctly', () => {
      const myArrangement: Arrangement = {
        back: [
          makeCard(14, 'H'), makeCard(13, 'H'), makeCard(12, 'H'), makeCard(11, 'H'), makeCard(10, 'H'),
        ],
        middle: [
          makeCard(9, 'D'), makeCard(8, 'D'), makeCard(7, 'D'), makeCard(6, 'D'), makeCard(5, 'D'),
        ],
        front: [makeCard(4, 'C'), makeCard(3, 'C'), makeCard(2, 'C')],
      };

      const samples: Card[][] = [
        [
          makeCard(14, 'D'), makeCard(13, 'D'), makeCard(12, 'D'), makeCard(11, 'D'), makeCard(10, 'D'),
          makeCard(9, 'C'), makeCard(8, 'C'), makeCard(7, 'C'), makeCard(6, 'C'), makeCard(5, 'C'),
          makeCard(4, 'S'), makeCard(3, 'S'), makeCard(2, 'S'),
        ],
        [
          makeCard(14, 'C'), makeCard(14, 'S'), makeCard(13, 'C'), makeCard(12, 'C'), makeCard(11, 'C'),
          makeCard(9, 'S'), makeCard(8, 'S'), makeCard(7, 'S'), makeCard(6, 'S'), makeCard(5, 'S'),
          makeCard(4, 'H'), makeCard(3, 'H'), makeCard(2, 'H'),
        ],
      ];

      const result = estimateEVV6(myArrangement, ClosedFaceBaseline, samples, createDeck(), {
        useVarianceReduction: true,
      });

      expect(result.varianceReduction).toBeGreaterThanOrEqual(1.0);
    });
  });

  describe('Backward Compatibility', () => {
    it('estimateEV wrapper maintains compatibility', () => {
      const myArrangement: Arrangement = {
        back: [
          makeCard(14, 'H'), makeCard(13, 'H'), makeCard(12, 'H'), makeCard(11, 'H'), makeCard(10, 'H'),
        ],
        middle: [
          makeCard(9, 'D'), makeCard(8, 'D'), makeCard(7, 'D'), makeCard(6, 'D'), makeCard(5, 'D'),
        ],
        front: [makeCard(4, 'C'), makeCard(3, 'C'), makeCard(2, 'C')],
      };

      const samples: Card[][] = [
        [
          makeCard(14, 'D'), makeCard(13, 'D'), makeCard(12, 'D'), makeCard(11, 'D'), makeCard(10, 'D'),
          makeCard(9, 'C'), makeCard(8, 'C'), makeCard(7, 'C'), makeCard(6, 'C'), makeCard(5, 'C'),
          makeCard(4, 'S'), makeCard(3, 'S'), makeCard(2, 'S'),
        ],
      ];

      const result = estimateEV(myArrangement, ClosedFaceBaseline, samples, createDeck());

      // Should have all required fields
      expect(result.mean).toBeDefined();
      expect(result.sd).toBeDefined();
      expect(result.n).toBeDefined();
      expect(result.pScoop).toBeDefined();
      expect(result.ci95).toBeDefined();
      expect(result.convergence).toBeDefined();
      expect(result.varianceReduction).toBeDefined();
      expect(result.convergenceRate).toBeDefined();
    });
  });
});

