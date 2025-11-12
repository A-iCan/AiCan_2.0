import { describe, it, expect } from 'vitest';
import { scoreHeadsUp } from './score';
import { Card, Arrangement } from './types';
import { ClosedFaceBaseline } from './royalties';

function makeCard(r: number, s: 'C'|'D'|'H'|'S'): Card {
  return { r: r as any, s };
}

describe('Scoring System', () => {
  describe('scoreHeadsUp', () => {
    it('awards points for winning each row', () => {
      const my: Arrangement = {
        back: [makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H')],
        middle: [makeCard(9,'D'), makeCard(9,'H'), makeCard(9,'C'), makeCard(8,'D'), makeCard(7,'D')],
        front: [makeCard(6,'C'), makeCard(6,'S'), makeCard(6,'D')]
      };

      const opp: Arrangement = {
        back: [makeCard(14,'D'), makeCard(13,'D'), makeCard(12,'D'), makeCard(11,'D'), makeCard(9,'S')],
        middle: [makeCard(8,'C'), makeCard(8,'H'), makeCard(7,'C'), makeCard(6,'H'), makeCard(5,'H')],
        front: [makeCard(5,'C'), makeCard(5,'S'), makeCard(5,'D')]
      };

      const result = scoreHeadsUp(my, opp, ClosedFaceBaseline);

      expect(result.foul).toBe(false);
      expect(result.rows?.back).toBe(1); // My straight flush > their flush
      expect(result.rows?.middle).toBe(1); // My trips 9 > their pair 8
      expect(result.rows?.front).toBe(1); // My trips 6 > their trips 5
      expect(result.scoop).toBe(1); // Won all three rows
      expect(result.total).toBeGreaterThan(0);
    });

    it('correctly calculates scoop bonus', () => {
      const my: Arrangement = {
        back: [makeCard(14,'H'), makeCard(14,'D'), makeCard(14,'C'), makeCard(13,'H'), makeCard(13,'D')],
        middle: [makeCard(12,'H'), makeCard(12,'D'), makeCard(11,'H'), makeCard(11,'D'), makeCard(10,'H')],
        front: [makeCard(9,'C'), makeCard(9,'S'), makeCard(9,'D')]
      };

      const opp: Arrangement = {
        back: [makeCard(8,'H'), makeCard(8,'D'), makeCard(7,'H'), makeCard(7,'D'), makeCard(6,'H')],
        middle: [makeCard(8,'C'), makeCard(7,'C'), makeCard(6,'C'), makeCard(5,'C'), makeCard(4,'C')],
        front: [makeCard(5,'S'), makeCard(5,'D'), makeCard(4,'D')]
      };

      const result = scoreHeadsUp(my, opp, ClosedFaceBaseline);

      expect(result.scoop).toBe(1);
      expect(result.total).toBeGreaterThanOrEqual(6); // 3 rows + 3 scoop bonus
    });

    it('handles ties correctly (no points awarded)', () => {
      const my: Arrangement = {
        back: [makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H')],
        middle: [makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'D'), makeCard(6,'D'), makeCard(5,'D')],
        front: [makeCard(4,'C'), makeCard(4,'S'), makeCard(3,'C')]
      };

      const opp: Arrangement = {
        back: [makeCard(14,'D'), makeCard(13,'D'), makeCard(12,'D'), makeCard(11,'D'), makeCard(10,'D')],
        middle: [makeCard(9,'C'), makeCard(8,'C'), makeCard(7,'C'), makeCard(6,'C'), makeCard(5,'C')],
        front: [makeCard(4,'H'), makeCard(4,'D'), makeCard(3,'D')]
      };

      const result = scoreHeadsUp(my, opp, ClosedFaceBaseline);

      expect(result.rows?.back).toBe(0); // Tie
      expect(result.rows?.middle).toBe(0); // Tie
      expect(result.rows?.front).toBe(0); // Tie
      expect(result.scoop).toBe(0);
    });

    it('penalizes fouled hand (illegal arrangement)', () => {
      const my: Arrangement = {
        back: [makeCard(9,'H'), makeCard(8,'H'), makeCard(7,'H'), makeCard(6,'H'), makeCard(5,'H')], // Straight flush
        middle: [makeCard(14,'D'), makeCard(14,'C'), makeCard(14,'S'), makeCard(13,'D'), makeCard(13,'C')], // Full house
        front: [makeCard(12,'C'), makeCard(12,'S'), makeCard(11,'C')] // Pair
      };
      // This is FOULED: middle (full house) > back (straight flush) - ILLEGAL!

      const opp: Arrangement = {
        back: [makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H')],
        middle: [makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'D'), makeCard(6,'D'), makeCard(4,'D')],
        front: [makeCard(5,'C'), makeCard(4,'C'), makeCard(3,'C')]
      };

      const result = scoreHeadsUp(my, opp, ClosedFaceBaseline);

      expect(result.foul).toBe(true);
      expect(result.scoop).toBe(-1);
      expect(result.total).toBeLessThan(0); // Penalty
    });

    it('awards win when opponent fouls', () => {
      const my: Arrangement = {
        back: [makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H')],
        middle: [makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'D'), makeCard(6,'D'), makeCard(5,'D')],
        front: [makeCard(4,'C'), makeCard(4,'S'), makeCard(3,'C')]
      };

      const opp: Arrangement = {
        // FOULED: front > middle
        back: [makeCard(14,'D'), makeCard(14,'C'), makeCard(14,'S'), makeCard(13,'D'), makeCard(13,'C')],
        middle: [makeCard(9,'H'), makeCard(8,'H'), makeCard(7,'C'), makeCard(6,'C'), makeCard(5,'C')],
        front: [makeCard(12,'C'), makeCard(12,'S'), makeCard(12,'D')] // Trips in front, but only pair in middle
      };

      const result = scoreHeadsUp(my, opp, ClosedFaceBaseline);

      expect(result.foul).toBe(false);
      expect(result.scoop).toBe(1);
      expect(result.total).toBeGreaterThan(0); // Win all rows + scoop
    });

    it('calculates royalties correctly', () => {
      const my: Arrangement = {
        back: [makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H')], // Straight flush: +10
        middle: [makeCard(9,'D'), makeCard(9,'H'), makeCard(9,'C'), makeCard(9,'S'), makeCard(8,'D')], // Four of a kind: +16
        front: [makeCard(7,'C'), makeCard(7,'S'), makeCard(7,'D')] // Trips 777: +9
      };

      const opp: Arrangement = {
        back: [makeCard(14,'D'), makeCard(13,'D'), makeCard(12,'D'), makeCard(11,'D'), makeCard(9,'S')],
        middle: [makeCard(8,'C'), makeCard(8,'H'), makeCard(7,'H'), makeCard(6,'H'), makeCard(5,'H')],
        front: [makeCard(6,'C'), makeCard(5,'C'), makeCard(4,'C')]
      };

      const result = scoreHeadsUp(my, opp, ClosedFaceBaseline);

      expect(result.myRoyalties).toBe(10 + 16 + 9); // 35 total royalties
      expect(result.total).toBeGreaterThan(30); // Should include royalties in total
    });

    it('handles opponent royalties', () => {
      const my: Arrangement = {
        back: [makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(9,'H')],
        middle: [makeCard(8,'D'), makeCard(7,'D'), makeCard(6,'D'), makeCard(5,'D'), makeCard(4,'D')],
        front: [makeCard(10,'C'), makeCard(9,'S'), makeCard(8,'C')]
      };

      const opp: Arrangement = {
        back: [makeCard(14,'D'), makeCard(14,'C'), makeCard(14,'S'), makeCard(13,'D'), makeCard(13,'C')], // Full house: +6
        middle: [makeCard(12,'C'), makeCard(12,'D'), makeCard(11,'C'), makeCard(11,'D'), makeCard(10,'H')], // Two pair: 0
        front: [makeCard(9,'C'), makeCard(9,'D'), makeCard(8,'S')] // Pair 99: +4
      };

      const result = scoreHeadsUp(my, opp, ClosedFaceBaseline);

      expect(result.oppRoyalties).toBe(6 + 0 + 4); // 10 total
      expect(result.total).toBeLessThan(0); // Should lose points due to opponent royalties
    });

    it('handles both players fouled', () => {
      const my: Arrangement = {
        // Fouled: middle > back
        back: [makeCard(9,'H'), makeCard(8,'H'), makeCard(7,'H'), makeCard(6,'H'), makeCard(5,'H')],
        middle: [makeCard(14,'D'), makeCard(14,'C'), makeCard(14,'S'), makeCard(13,'D'), makeCard(13,'C')],
        front: [makeCard(12,'C'), makeCard(11,'C'), makeCard(10,'C')]
      };

      const opp: Arrangement = {
        // Also fouled: front > middle
        back: [makeCard(14,'H'), makeCard(13,'H'), makeCard(12,'H'), makeCard(11,'H'), makeCard(10,'H')],
        middle: [makeCard(9,'D'), makeCard(8,'D'), makeCard(7,'D'), makeCard(6,'D'), makeCard(4,'D')],
        front: [makeCard(9,'C'), makeCard(9,'S'), makeCard(9,'D')]
      };

      const result = scoreHeadsUp(my, opp, ClosedFaceBaseline);

      expect(result.foul).toBe(true); // My hand is fouled
      expect(result.total).toBe(0); // Both fouled = push
    });
  });
});
