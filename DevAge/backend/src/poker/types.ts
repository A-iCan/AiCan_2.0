// T=10, J=11, Q=12, K=13, A=14
export type Rank = 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14;
export type Suit = 'C' | 'D' | 'H' | 'S';
export type Card = `${'2'|'3'|'4'|'5'|'6'|'7'|'8'|'9'|'T'|'J'|'Q'|'K'|'A'}${Suit}`;

export type FiveKind =
  | 'straight_flush'
  | 'four'
  | 'full_house'
  | 'flush'
  | 'straight'
  | 'trips'
  | 'two_pair'
  | 'pair'
  | 'high';

export interface Rules {
  // Front royalties (trips only by default)
  frontTripsRoyalty: Record<Rank, number>;
  backRoyalties?: (fiveKind: FiveKind) => number;
  middleRoyalties?: (fiveKind: FiveKind) => number;
  perHandPoint: number; // usually 1
  scoopBonus: number;   // set 0 if your table has no scoop
}

// Lexicographical strength representation
export interface Strength5 {
  cat: number; // 8..0 (sf..high)
  key: number[]; // tie-break (kickers, pair ranks, etc.)
  kind: FiveKind;
}

export interface Strength3 {
  cat: number; // 2..0 (trips..high)
  key: number[]; // tie-break (pair rank, kicker, high run)
  kind: 'trips' | 'pair' | 'high';
}
