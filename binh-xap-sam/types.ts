
export enum InputMode {
  None,
  Camera,
  Screen,
}

export interface Hand {
  cards: string[];
  handType: string;
}

export interface AnalysisResult {
  frontHand: Hand;
  middleHand: Hand;
  backHand: Hand;
  reasoning: string;
}

// Card representation for manual input
export type Rank = 'A' | '2' | '3' | '4' | '5' | '6' | '7' | '8' | '9' | 'T' | 'J' | 'Q' | 'K';
export type Suit = 'H' | 'D' | 'C' | 'S';

export interface Card {
  rank: Rank;
  suit: Suit;
}

// Manual card input state
export interface ManualCardState {
  manualCards: (Card & { id: string; timestamp: number })[];
  showManualInput: boolean;
}

// Phase 6B: Opponent archetype (re-exported for convenience)
export enum OpponentArchetype {
  Aggressive = 'AGGRESSIVE',
  Conservative = 'CONSERVATIVE',
  Balanced = 'BALANCED',
  Adaptive = 'ADAPTIVE',
  Unknown = 'UNKNOWN',
}
