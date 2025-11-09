// Temporary stub for bsx-engine until package is properly set up
export type RankByEVOptions = {
  k: number;
  sims: number;
  rulesVersion: string;
  opponentArchetype: 'GTO' | 'Conservative' | 'RoyaltyChaser';
  opponents: number;
};

export type ArrangementResult = {
  frontHand: string[];
  midHand: string[];
  backHand: string[];
  ev: {
    mean: number;
    stdev: number;
    ci95: [number, number];
    sims: number;
    pScooped: number;
  };
  foul: boolean;
  royaltiesTotal: number;
  rationale: string[];
};

export function rankByEV(cards: string[], options: RankByEVOptions): ArrangementResult[] {
  // Stub implementation - returns empty array for now
  // TODO: Implement actual EV-based ranking
  console.warn('[bsx-engine] Using stub implementation');
  return [];
}
