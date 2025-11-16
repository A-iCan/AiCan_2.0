export type Suit = 'C'|'D'|'H'|'S';
export type Rank = 2|3|4|5|6|7|8|9|10|11|12|13|14; // T=10, J=11, Q=12, K=13, A=14
export type Card = { r: Rank; s: Suit };
export type CardStr = string; // e.g., "AH", "TD"

export type FiveKind =
  | 'straight_flush' | 'four' | 'full_house' | 'flush'
  | 'straight' | 'trips' | 'two_pair' | 'pair' | 'high';

export type ThreeKind = 'trips' | 'pair' | 'high';

export type FiveEval = { kind: FiveKind; key: number[]; cards?: Card[] };
export type ThreeEval = { kind: ThreeKind; key: number[]; groupRank?: number; cards?: Card[] };

export interface Arrangement {
  back: Card[];   // 5
  middle: Card[]; // 5
  front: Card[];  // 3
}

export interface Rules {
  perHandPoint: number;     // baseline per-row point, usually 1
  scoopBonus: number;       // e.g., 3 for 1-6 system
  royaltiesOnFoul: boolean; // do royalties apply when one side fouls? often false
  backRoyalty: (k: FiveKind, key: number[]) => number;
  midRoyalty:  (k: FiveKind, key: number[]) => number;
  frontRoyaltyPair:  (pairRank: Rank) => number;  // e.g., 66+=1..9
  frontRoyaltyTrips: (tripRank: Rank) => number;  // e.g., 222+=10..22
  specials?: Array<{ name: string; payout: number; detector: (all13: Card[]) => boolean; precedence: number }>;
}

export type ScoreBreakdown = {
  foul: boolean;
  rows?: { back: number; middle: number; front: number };
  scoop?: 1|-1|0;
  myRoyalties?: number;
  oppRoyalties?: number;
  total: number;
};

export type EVResult = {
  mean: number;
  sd: number;
  n: number;
  pScoop: number;
  ci95: [number, number]; // 95% confidence interval for mean
  convergence: boolean;    // Has the estimate converged? (CI width < 0.5)
  seed?: number;           // Optional seed for reproducibility (Task 5: DeepMind pattern)
};

