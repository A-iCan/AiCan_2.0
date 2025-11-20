import { FiveKind, Rank, Rules } from './types';
import { isSixPairs, isThreeStraights, isThreeFlushes, isDragon } from './specials';

export const ClosedFaceBaseline: Rules = {
  perHandPoint: 1,
  scoopBonus: 3,
  royaltiesOnFoul: false,
  backRoyalty: (k: FiveKind) => ({ straight:2, flush:4, full_house:6, four:8, straight_flush:10 } as Record<FiveKind, number>)[k] ?? 0,
  midRoyalty:  (k: FiveKind) => ({ straight:4, flush:8, full_house:12, four:16, straight_flush:20 } as Record<FiveKind, number>)[k] ?? 0,
  frontRoyaltyPair: (r: Rank) => ({ 14:9,13:8,12:7,11:6,10:5,9:4,8:3,7:2,6:1 } as Record<Rank, number>)[r] ?? 0,
  frontRoyaltyTrips: (r: Rank) => ({
    14:22, // AAA
    13:20, // KKK
    12:18, // QQQ
    11:16, // JJJ
    10:14, // TTT
    9:12,  // 999
    8:10,  // 888
    7:9,   // 777
    6:8,   // 666
    5:8,   // 555
    4:8,   // 444
    3:8,   // 333
    2:8    // 222
  } as Record<Rank, number>)[r] ?? 0,
  specials: [
    { name: 'Six Pairs', payout: 3, detector: isSixPairs, precedence: 1 },
    { name: 'Three Straights', payout: 3, detector: isThreeStraights, precedence: 2 },
    { name: 'Three Flushes', payout: 3, detector: isThreeFlushes, precedence: 3 },
    { name: 'Dragon', payout: 13, detector: isDragon, precedence: 4 }
  ]
};

// Open Face Chinese Poker variant (lower thresholds due to sequential play)
export const OpenFaceBaseline: Rules = {
  perHandPoint: 1,
  scoopBonus: 3,
  royaltiesOnFoul: false,
  backRoyalty: (k: FiveKind) => ({ straight:2, flush:4, full_house:6, four:10, straight_flush:15 } as Record<FiveKind, number>)[k] ?? 0,
  midRoyalty:  (k: FiveKind) => ({ trips:2, straight:4, flush:8, full_house:12, four:20, straight_flush:30 } as Record<FiveKind, number>)[k] ?? 0,
  frontRoyaltyPair: (r: Rank) => ({ 14:9,13:8,12:7,11:6,10:5,9:4,8:3,7:2,6:1 } as Record<Rank, number>)[r] ?? 0,
  frontRoyaltyTrips: (r: Rank) => ({
    14:22,13:21,12:20,11:19,10:18,9:17,8:16,7:15,6:14,5:13,4:12,3:11,2:10
  } as Record<Rank, number>)[r] ?? 0,
  specials: [] // Special hands typically not used in Open Face
};

// Progressive royalties (higher payouts for premium hands)
export const ProgressiveRoyalties: Rules = {
  perHandPoint: 1,
  scoopBonus: 6, // Higher scoop bonus
  royaltiesOnFoul: false,
  backRoyalty: (k: FiveKind) => ({ straight:3, flush:6, full_house:10, four:15, straight_flush:25 } as Record<FiveKind, number>)[k] ?? 0,
  midRoyalty:  (k: FiveKind) => ({ straight:6, flush:12, full_house:20, four:30, straight_flush:50 } as Record<FiveKind, number>)[k] ?? 0,
  frontRoyaltyPair: (r: Rank) => ({ 14:12,13:11,12:10,11:9,10:8,9:7,8:6,7:5,6:4 } as Record<Rank, number>)[r] ?? 0,
  frontRoyaltyTrips: (r: Rank) => ({
    14:30,13:28,12:26,11:24,10:22,9:20,8:18,7:16,6:14,5:12,4:10,3:9,2:8
  } as Record<Rank, number>)[r] ?? 0,
  specials: [
    { name: 'Six Pairs', payout: 6, detector: isSixPairs, precedence: 1 },
    { name: 'Three Straights', payout: 6, detector: isThreeStraights, precedence: 2 },
    { name: 'Three Flushes', payout: 6, detector: isThreeFlushes, precedence: 3 },
    { name: 'Dragon', payout: 26, detector: isDragon, precedence: 4 }
  ]
};

// Conservative rules (no royalties except front trips)
export const ConservativeRules: Rules = {
  perHandPoint: 1,
  scoopBonus: 3,
  royaltiesOnFoul: false,
  backRoyalty: (_: FiveKind) => 0, // No back royalties
  midRoyalty: (_: FiveKind) => 0,  // No middle royalties
  frontRoyaltyPair: (_: Rank) => 0, // No pair royalties
  frontRoyaltyTrips: (r: Rank) => ({
    14:10,13:9,12:8,11:7,10:6,9:5,8:4,7:3,6:2,5:2,4:2,3:2,2:2
  } as Record<Rank, number>)[r] ?? 0,
  specials: [] // No special hands
};

