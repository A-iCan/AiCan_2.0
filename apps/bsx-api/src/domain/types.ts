export type Card = string;
export type Suit = 'S' | 'H' | 'D' | 'C';
export type Rank = '2'|'3'|'4'|'5'|'6'|'7'|'8'|'9'|'T'|'J'|'Q'|'K'|'A';

export interface Arrangement {
  front: { cards: Card[], class?: string };
  middle: { cards: Card[], class?: string };
  back: { cards: Card[], class?: string };
  scoreTotal?: number;
  royalties?: { front: number, middle: number, back: number };
  rationale?: string;
  asIO?: () => any;
}

export interface EvaluateOpts {
  rollouts: number;
  players: number;
  opponent_prior?: "random" | "tight" | "loose";
  opponent_profile_id?: string;
}

export interface SimulateResponse {
  ev_units: number;
  ev_ci_95: [number, number];
  variance: number;
  foul_risk_pct: number;
  samples: number;
  prior: string;
}

// Placeholder functions - integrate with Phase-1 service layer
export function enumerateSplits(cards: Card[]): Arrangement[] {
  // TODO: Integrate with Phase-1 arrangementOptimizer
  return [{
    front: { cards: cards.slice(0, 3), class: "high" },
    middle: { cards: cards.slice(3, 8), class: "pair" },
    back: { cards: cards.slice(8, 13), class: "two_pair" },
    scoreTotal: 0,
    royalties: { front: 0, middle: 0, back: 0 },
    rationale: "Placeholder arrangement",
    asIO: function() {
      return {
        top: this.front.cards,
        middle: this.middle.cards,
        back: this.back.cards
      };
    }
  }];
}

export function isLegalTriple(arr: Arrangement): boolean {
  // TODO: Integrate with Phase-1 validateArrangement
  // Back must be >= Middle; Middle must be >= Front
  return true; // Placeholder
}

export function sampleOpponentsFromRemainder(arrangement: Arrangement, opts: EvaluateOpts): any {
  // TODO: Integrate with Phase-1 gameSimulator
  return { front: [], middle: [], back: [] };
}

export function scoreMatchup(arrangement: Arrangement, opponent: any, players: number): { evUnits: number, foul: boolean } {
  // TODO: Integrate with Phase-1 scoring logic
  return { evUnits: 0, foul: false };
}

