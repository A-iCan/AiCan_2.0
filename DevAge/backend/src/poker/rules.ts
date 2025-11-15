import { FiveKind, Rules, Rank } from './types.js';

// Standard Binh Xap Xam front hand royalties
const frontTripsDefault: Record<Rank, number> = {
  14: 22, 13: 20, 12: 18, 11: 16, 10: 14, 9: 12, 8: 10, 7: 9, 6: 8, 5: 8, 4: 8, 3: 8, 2: 8
};

// Default: no back/middle royalties
function none(_: FiveKind): number { return 0; }

// Base royalty table for middle/back hands
function getBaseRoyalty(kind: FiveKind): number {
  const royaltyTable: Record<FiveKind, number> = {
    'straight_flush': 30,
    'four': 20,
    'full_house': 12,
    'flush': 8,
    'straight': 4,
    'trips': 2,
    'two_pair': 0,
    'pair': 0,
    'high': 0
  };
  return royaltyTable[kind];
}

export const DefaultRules: Rules = {
  frontTripsRoyalty: frontTripsDefault,
  backRoyalties: none,
  middleRoyalties: none,
  perHandPoint: 1,
  scoopBonus: 0 // Set to 3 or 6 if your table pays a scoop bonus
};

/**
 * TASK 006: Vietnamese Variant - Doubled Middle Royalties
 *
 * Hypothesis H10: Vietnamese variant applies 2x multiplier to middle hand royalties
 *
 * Best Practice: Open/Closed Principle - Extend, don't modify
 */
export const VietnameseRules: Rules = {
  ...DefaultRules,
  backRoyalties: (kind: FiveKind) => getBaseRoyalty(kind),
  middleRoyalties: (kind: FiveKind) => getBaseRoyalty(kind) * 2, // Vietnamese: 2x middle
  scoopBonus: 6 // Vietnamese variant typically uses 6-point scoop bonus
};
