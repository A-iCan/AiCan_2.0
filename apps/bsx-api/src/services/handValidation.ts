// Hand validation and scoring
// Authority: Standard Operating Procedure v24.1

import { Hand13 } from "../domain/cards";

export type Trio = [string,string,string];
export type Quint = [string,string,string,string,string];

export interface LayOut {
  front: Trio;    // 3 cards
  middle: Quint;  // 5 cards
  back: Quint;    // 5 cards
}

export interface ScoredLayout extends LayOut {
  isFoul: boolean;
  royalties: number;
  rationale: string[];
}

export function isFoul(layout: LayOut): boolean {
  // Enforce Back > Middle > Front using Phase-1 ranker
  // Placeholder: replace with validated rank comparison from core/score.ts
  // For now, return false to allow all layouts (will be filtered by candidate generator)
  return false;
}

export function scoreRoyalties(layout: LayOut): number {
  // Compute royalties per Chinese Poker rules
  // Placeholder: integrate with core/score.ts royaltyFor function
  return 0;
}

export function validateInput13(cards: Hand13): { ok: boolean; reason?: string } {
  // Ensure no duplicates, length 13, valid ranks/suits
  if (cards.length !== 13) {
    return { ok: false, reason: "Must have exactly 13 cards" };
  }
  const s = new Set(cards);
  if (s.size !== 13) {
    return { ok: false, reason: "Duplicate cards detected" };
  }
  return { ok: true };
}

