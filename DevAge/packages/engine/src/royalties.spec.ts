import { describe, it, expect } from 'vitest';
import { ClosedFaceBaseline, OpenFaceBaseline, ProgressiveRoyalties, ConservativeRules } from './royalties';

describe('Royalty Tables', () => {
  describe('ClosedFaceBaseline', () => {
    describe('frontRoyaltyPair', () => {
      it('pays correct royalties for pair 66', () => {
        expect(ClosedFaceBaseline.frontRoyaltyPair(6)).toBe(1);
      });

      it('pays correct royalties for pair 77', () => {
        expect(ClosedFaceBaseline.frontRoyaltyPair(7)).toBe(2);
      });

      it('pays correct royalties for pair AA', () => {
        expect(ClosedFaceBaseline.frontRoyaltyPair(14)).toBe(9);
      });

      it('pays 0 for pair below 66', () => {
        expect(ClosedFaceBaseline.frontRoyaltyPair(5)).toBe(0);
        expect(ClosedFaceBaseline.frontRoyaltyPair(2)).toBe(0);
      });
    });

    describe('frontRoyaltyTrips', () => {
      it('pays correct royalties for trips 222', () => {
        expect(ClosedFaceBaseline.frontRoyaltyTrips(2)).toBe(8);
      });

      it('pays correct royalties for trips 333', () => {
        expect(ClosedFaceBaseline.frontRoyaltyTrips(3)).toBe(8);
      });

      it('pays correct royalties for trips 777', () => {
        expect(ClosedFaceBaseline.frontRoyaltyTrips(7)).toBe(9);
      });

      it('pays correct royalties for trips AAA', () => {
        expect(ClosedFaceBaseline.frontRoyaltyTrips(14)).toBe(22);
      });

      it('pays correct royalties for trips KKK', () => {
        expect(ClosedFaceBaseline.frontRoyaltyTrips(13)).toBe(20);
      });
    });

    describe('backRoyalty', () => {
      it('pays 2 for straight', () => {
        expect(ClosedFaceBaseline.backRoyalty('straight')).toBe(2);
      });

      it('pays 4 for flush', () => {
        expect(ClosedFaceBaseline.backRoyalty('flush')).toBe(4);
      });

      it('pays 6 for full house', () => {
        expect(ClosedFaceBaseline.backRoyalty('full_house')).toBe(6);
      });

      it('pays 8 for four of a kind', () => {
        expect(ClosedFaceBaseline.backRoyalty('four')).toBe(8);
      });

      it('pays 10 for straight flush', () => {
        expect(ClosedFaceBaseline.backRoyalty('straight_flush')).toBe(10);
      });

      it('pays 0 for pair, two pair, trips, high', () => {
        expect(ClosedFaceBaseline.backRoyalty('pair')).toBe(0);
        expect(ClosedFaceBaseline.backRoyalty('two_pair')).toBe(0);
        expect(ClosedFaceBaseline.backRoyalty('trips')).toBe(0);
        expect(ClosedFaceBaseline.backRoyalty('high')).toBe(0);
      });
    });

    describe('midRoyalty', () => {
      it('pays double back royalties', () => {
        expect(ClosedFaceBaseline.midRoyalty('straight')).toBe(4);
        expect(ClosedFaceBaseline.midRoyalty('flush')).toBe(8);
        expect(ClosedFaceBaseline.midRoyalty('full_house')).toBe(12);
        expect(ClosedFaceBaseline.midRoyalty('four')).toBe(16);
        expect(ClosedFaceBaseline.midRoyalty('straight_flush')).toBe(20);
      });
    });

    it('has correct base settings', () => {
      expect(ClosedFaceBaseline.perHandPoint).toBe(1);
      expect(ClosedFaceBaseline.scoopBonus).toBe(3);
      expect(ClosedFaceBaseline.royaltiesOnFoul).toBe(false);
    });

    it('has special hands defined', () => {
      expect(ClosedFaceBaseline.specials).toBeDefined();
      expect(ClosedFaceBaseline.specials?.length).toBe(4);
      expect(ClosedFaceBaseline.specials?.map(s => s.name)).toEqual([
        'Six Pairs',
        'Three Straights',
        'Three Flushes',
        'Dragon'
      ]);
    });
  });

  describe('OpenFaceBaseline', () => {
    it('has higher royalties for premium hands', () => {
      expect(OpenFaceBaseline.backRoyalty('four')).toBe(10);
      expect(OpenFaceBaseline.backRoyalty('straight_flush')).toBe(15);
      expect(OpenFaceBaseline.midRoyalty('four')).toBe(20);
      expect(OpenFaceBaseline.midRoyalty('straight_flush')).toBe(30);
    });

    it('has trips royalty in middle', () => {
      expect(OpenFaceBaseline.midRoyalty('trips')).toBe(2);
    });

    it('has progressive front trips royalties', () => {
      expect(OpenFaceBaseline.frontRoyaltyTrips(2)).toBe(10);
      expect(OpenFaceBaseline.frontRoyaltyTrips(14)).toBe(22);
    });

    it('has no special hands', () => {
      expect(OpenFaceBaseline.specials).toEqual([]);
    });
  });

  describe('ProgressiveRoyalties', () => {
    it('has higher scoop bonus', () => {
      expect(ProgressiveRoyalties.scoopBonus).toBe(6);
    });

    it('has significantly higher royalties', () => {
      expect(ProgressiveRoyalties.backRoyalty('straight')).toBe(3);
      expect(ProgressiveRoyalties.backRoyalty('flush')).toBe(6);
      expect(ProgressiveRoyalties.backRoyalty('full_house')).toBe(10);
      expect(ProgressiveRoyalties.backRoyalty('four')).toBe(15);
      expect(ProgressiveRoyalties.backRoyalty('straight_flush')).toBe(25);
    });

    it('has higher middle royalties', () => {
      expect(ProgressiveRoyalties.midRoyalty('straight')).toBe(6);
      expect(ProgressiveRoyalties.midRoyalty('flush')).toBe(12);
      expect(ProgressiveRoyalties.midRoyalty('straight_flush')).toBe(50);
    });

    it('has higher front pair royalties', () => {
      expect(ProgressiveRoyalties.frontRoyaltyPair(14)).toBe(12); // AA
      expect(ProgressiveRoyalties.frontRoyaltyPair(6)).toBe(4);   // 66
    });

    it('has higher front trips royalties', () => {
      expect(ProgressiveRoyalties.frontRoyaltyTrips(14)).toBe(30); // AAA
      expect(ProgressiveRoyalties.frontRoyaltyTrips(2)).toBe(8);   // 222
    });

    it('has higher special hand payouts', () => {
      const sixPairs = ProgressiveRoyalties.specials?.find(s => s.name === 'Six Pairs');
      const dragon = ProgressiveRoyalties.specials?.find(s => s.name === 'Dragon');
      expect(sixPairs?.payout).toBe(6);
      expect(dragon?.payout).toBe(26);
    });
  });

  describe('ConservativeRules', () => {
    it('has no back royalties', () => {
      expect(ConservativeRules.backRoyalty('straight')).toBe(0);
      expect(ConservativeRules.backRoyalty('flush')).toBe(0);
      expect(ConservativeRules.backRoyalty('straight_flush')).toBe(0);
    });

    it('has no middle royalties', () => {
      expect(ConservativeRules.midRoyalty('straight')).toBe(0);
      expect(ConservativeRules.midRoyalty('flush')).toBe(0);
    });

    it('has no front pair royalties', () => {
      expect(ConservativeRules.frontRoyaltyPair(14)).toBe(0);
      expect(ConservativeRules.frontRoyaltyPair(6)).toBe(0);
    });

    it('has only front trips royalties', () => {
      expect(ConservativeRules.frontRoyaltyTrips(14)).toBe(10);
      expect(ConservativeRules.frontRoyaltyTrips(2)).toBe(2);
    });

    it('has no special hands', () => {
      expect(ConservativeRules.specials).toEqual([]);
    });
  });
});
