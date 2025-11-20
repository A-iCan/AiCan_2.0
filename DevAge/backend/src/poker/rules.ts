import { FiveKind, Rules, Rank } from './types.js';

// Standard Binh Xap Xam front hand royalties
const frontTripsDefault: Record<Rank, number> = {
  14: 22, 13: 20, 12: 18, 11: 16, 10: 14, 9: 12, 8: 10, 7: 9, 6: 8, 5: 8, 4: 8, 3: 8, 2: 8
};

// Default: no back/middle royalties
function none(_: FiveKind): number { return 0; }

export const DefaultRules: Rules = {
  frontTripsRoyalty: frontTripsDefault,
  backRoyalties: none,
  middleRoyalties: none,
  perHandPoint: 1,
  scoopBonus: 0 // Set to 3 or 6 if your table pays a scoop bonus
};
