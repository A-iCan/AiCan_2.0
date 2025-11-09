export type Suit = 'S' | 'H' | 'D' | 'C';
export type Rank = '2'|'3'|'4'|'5'|'6'|'7'|'8'|'9'|'T'|'J'|'Q'|'K'|'A';
export type Card = `${Rank}${Suit}`;

export interface ArrangeRequest {
  cards: Card[];           // exactly 13
  k?: number;              // top-k (default 3)
}

export interface Hand3 { cards: Card[] } // 3-card front
export interface Hand5 { cards: Card[] } // 5-card mid/back

export interface Candidate {
  front: Hand3;
  middle: Hand5;
  back: Hand5;
  foul: boolean;
  royalties: number;       // total royalties (signed)
  rationale: string;       // short human explanation
  score_estimate?: number; // optional heuristic placeholder
  ev?: number;             // Monte-Carlo EV (expected value)
}

export interface ArrangeResponse {
  candidates: Candidate[];
}

export interface SimulateRequest {
  arrangement: Candidate;                 // chosen candidate
  opponent_prior?: 'random'|'tight'|'loose';
  rollouts?: number;                      // default 2000
}

export interface SimulateResponse {
  ev: number;
  variance: number;
  ci90: [number, number];
  foul_risk: number;
  samples: number;
  prior: string;
}

