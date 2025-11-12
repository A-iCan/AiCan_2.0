import { FiveKind, Rank, Rules } from './types';

export const ClosedFaceBaseline: Rules = {
  perHandPoint: 1,
  scoopBonus: 3,
  royaltiesOnFoul: false,
  backRoyalty: (k) => ({ straight:2, flush:4, full_house:6, four:8, straight_flush:10 }[k] ?? 0),
  midRoyalty:  (k) => ({ straight:4, flush:8, full_house:12, four:16, straight_flush:20 }[k] ?? 0),
  frontRoyaltyPair: (r: Rank) => ({ 14:9,13:8,12:7,11:6,10:5,9:4,8:3,7:2,6:1 }[r] ?? 0),
  frontRoyaltyTrips: (r: Rank) => ({ 14:22,13:20,12:18,11:16,10:14,9:12,8:10,7:9 }[r] ?? 8),
  specials: []
};

