// TypeScript interfaces for BSX API (Phase-2)
// Authority: Standard Operating Procedure v24.1

export interface ArrangeRequest {
  cards: string[];           // exactly 13, e.g., ["AS","KD","3H",...]
  variant?: "standard" | "house";
  stakes?: { unit: number }; // display-only economics
  opponent_prior_id?: string;
  k?: number;                 // default 5
  constraints?: {
    avoid_foul?: boolean;     // default true
    prefer_royalties?: boolean;
  };
}

export interface CandidateHand {
  front: string[];  // 3
  middle: string[]; // 5
  back: string[];   // 5
  is_foul: boolean;
  royalties: { front: number; middle: number; back: number; total: number };
  heuristics_used: string[];  // traceability
}

export interface ArrangeResponse {
  candidates: Array<{
    hand: CandidateHand;
    ev_units: number;
    variance_units2: number;
    foul_risk_pct: number;
    ci90: [number, number];   // lower, upper
    rationale: string;        // concise explanation
    seed?: string;
  }>;
  telemetry: { rollout_used: number; ms: number; model: string; prior?: string };
}

export interface SimulateRequest {
  cards: string[];       // 13
  candidate: CandidateHand;
  rollout: { samples: number; opponents: number }; // e.g., 10k, 2
  opponent_prior_id?: string;
}

export interface SimulateResponse {
  ev_units: number;
  variance_units2: number;
  histogram?: Array<{ bin: string; freq: number }>;
  foul_risk_pct: number;
  ms: number;
}

export interface OpponentProfile {
  id: string;
  style: "random" | "tight" | "loose";
  params: Record<string, number>; // e.g., split_pair_bias, royalty_chase_bias
  updated_at: string;             // ISO8601
}

export interface BSXTelemetry {
  type: "bsx_eval";
  ts: string;                      // ISO8601
  input_cards: string;            // redacted_hash
  k: number;
  rollout_samples: number;
  ev_units: number;
  variance: number;
  foul_risk_pct: number;
  model_routing: { strategy: string; execution: string };
  latency_ms: number;
  quota_snapshot: Record<string, number>;
}

