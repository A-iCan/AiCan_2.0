import { describe, it, expect, vi } from 'vitest';
import { estimateEV } from './ev';
import { Card, Arrangement, Rules, ScoreBreakdown } from './types';

// Mock the external dependencies
vi.mock('./enumerate', () => ({
  enumerateArrangements: vi.fn(),
}));

vi.mock('./score', () => ({
  scoreHeadsUp: vi.fn(),
}));

const { enumerateArrangements } = await import('./enumerate');
const { scoreHeadsUp } = await import('./score');

// Helper function to create cards
function makeCard(r: number, s: 'C'|'D'|'H'|'S'): Card {
  return { r: r as any, s };
}

// Mock Rules object
const mockRules: Rules = {
  perHandPoint: 1,
  scoopBonus: 3,
  royaltiesOnFoul: false,
  backRoyalty: () => 0,
  midRoyalty: () => 0,
  frontRoyaltyTrips: () => 0,
  frontRoyaltyPair: () => 0,
  toString: () => 'mockRules',
};

// Mock Arrangement
const mockArrangement: Arrangement = {
  back: [makeCard(2,'C'), makeCard(3,'C'), makeCard(4,'C'), makeCard(5,'C'), makeCard(6,'C')],
  middle: [makeCard(2,'D'), makeCard(3,'D'), makeCard(4,'D'), makeCard(5,'D'), makeCard(7,'D')],
  front: [makeCard(2,'H'), makeCard(3,'H'), makeCard(8,'H')],
};

describe('estimateEV', () => {

  it('should return zeroed result for no samples', () => {
    const result = estimateEV(mockArrangement, mockRules, [], []);
    expect(result).toEqual({
      mean: 0,
      sd: 0,
      n: 0,
      pScoop: 0,
      ci95: [0, 0],
      convergence: false,
    });
  });

  it('should calculate EV for a single sample with 0 sd', () => {
    const opponentHand = [makeCard(14, 'S'), makeCard(13, 'S'), makeCard(12, 'S'), makeCard(11, 'S'), makeCard(10, 'S'), makeCard(9, 'S'), makeCard(8, 'S'), makeCard(7, 'S'), makeCard(6, 'S'), makeCard(5, 'S'), makeCard(4, 'S'), makeCard(3, 'S'), makeCard(2, 'S')];
    const opponentArrangement = { ...mockArrangement, front: [makeCard(9,'H'), makeCard(10,'H'), makeCard(11,'H')]};

    (enumerateArrangements as any).mockReturnValue([opponentArrangement]);
    (scoreHeadsUp as any).mockReturnValue({ total: 5, scoop: 1 } as ScoreBreakdown);

    const result = estimateEV(mockArrangement, mockRules, [opponentHand], []);
    expect(result.n).toBe(1);
    expect(result.mean).toBe(5);
    expect(result.sd).toBe(0);
    expect(result.pScoop).toBe(1);
  });

  it('should calculate EV correctly for multiple samples', () => {
    const opponentHand1 = [makeCard(14, 'S'), makeCard(13, 'S'), makeCard(12, 'S'), makeCard(11, 'S'), makeCard(10, 'S'), makeCard(9, 'S'), makeCard(8, 'S'), makeCard(7, 'S'), makeCard(6, 'S'), makeCard(5, 'S'), makeCard(4, 'S'), makeCard(3, 'S'), makeCard(2, 'S')];
    const opponentHand2 = [...opponentHand1];

    const opponentArrangement = { ...mockArrangement, front: [makeCard(9,'H'), makeCard(10,'H'), makeCard(11,'H')]};

    (enumerateArrangements as any).mockReturnValue([
        { ...mockArrangement, front: [makeCard(9,'H'), makeCard(10,'H'), makeCard(11,'H')] },
        { ...mockArrangement, front: [makeCard(9,'C'), makeCard(10,'C'), makeCard(11,'C')] },
    ]);
    (scoreHeadsUp as any).mockImplementation((a: Arrangement, b: Arrangement) => {
        // my arrangement vs opponent's
        if (a.middle[4].s === 'D') {
            if (b.front[0].s === 'H') return { total: 10, scoop: 1 };
            if (b.front[0].s === 'C') return { total: -2, scoop: -1 };
        }
        // opponent's arrangement vs mine
        if (a.front[0].s === 'H') return { total: -10, scoop: -1 };
        if (a.front[0].s === 'C') return { total: 2, scoop: 1 };
        return { total: 0, scoop: 0 };
    });

    const result = estimateEV(mockArrangement, mockRules, [opponentHand1, opponentHand2], []);

    expect(result.n).toBe(2);
    expect(result.mean).toBeCloseTo(-2); // opponent will always choose the winning hand
    expect(result.sd).toBeCloseTo(0);
    expect(result.pScoop).toBe(0);
  });

  it('should calculate confidence interval correctly', () => {
    const opponentHand = [makeCard(14, 'S'), makeCard(13, 'S'), makeCard(12, 'S'), makeCard(11, 'S'), makeCard(10, 'S'), makeCard(9, 'S'), makeCard(8, 'S'), makeCard(7, 'S'), makeCard(6, 'S'), makeCard(5, 'S'), makeCard(4, 'S'), makeCard(3, 'S'), makeCard(2, 'S')];
    const samples = Array(100).fill(opponentHand);
    const opponentArrangements = [
        { ...mockArrangement, front: [makeCard(9,'H'), makeCard(10,'H'), makeCard(11,'H')] },
        { ...mockArrangement, front: [makeCard(9,'C'), makeCard(10,'C'), makeCard(11,'C')] },
    ];

    (enumerateArrangements as any).mockReturnValue(opponentArrangements);

    const scores = Array.from({ length: 100 }, (_, i) => (i % 2 === 0 ? 5 : -5));
    let scoreCounter = 0;
    (scoreHeadsUp as any).mockImplementation((a: Arrangement, b: Arrangement) => {
        if (a.middle[4].s === 'D') { // my arrangement
            return { total: scores[scoreCounter++], scoop: 0 };
        }
        return { total: -scores[scoreCounter], scoop: 0 }; // opponent check
    });


    const result = estimateEV(mockArrangement, mockRules, samples, []);
    expect(result.mean).toBeCloseTo(0);
    expect(result.sd).toBeCloseTo(5.025);

    // t-value for 99 degrees of freedom at 95% confidence is approx 1.984
    const expectedMarginOfError = 1.984 * (result.sd / Math.sqrt(100));
    expect(result.ci95[0]).toBeCloseTo(0 - expectedMarginOfError);
    expect(result.ci95[1]).toBeCloseTo(0 + expectedMarginOfError);
  });

  it('should handle a single sample correctly for CI', () => {
    const opponentHand = [makeCard(14, 'S'), makeCard(13, 'S'), makeCard(12, 'S'), makeCard(11, 'S'), makeCard(10, 'S'), makeCard(9, 'S'), makeCard(8, 'S'), makeCard(7, 'S'), makeCard(6, 'S'), makeCard(5, 'S'), makeCard(4, 'S'), makeCard(3, 'S'), makeCard(2, 'S')];
    const opponentArrangement = { ...mockArrangement, front: [makeCard(9,'H'), makeCard(10,'H'), makeCard(11,'H')]};

    (enumerateArrangements as any).mockReturnValue([opponentArrangement]);
    (scoreHeadsUp as any).mockReturnValue({ total: 10, scoop: 1 } as ScoreBreakdown);

    const result = estimateEV(mockArrangement, mockRules, [opponentHand], []);
    expect(result.n).toBe(1);
    expect(result.mean).toBe(10);
    expect(result.sd).toBe(0);
    expect(result.ci95[0]).toBe(10);
    expect(result.ci95[1]).toBe(10);
  });
});
