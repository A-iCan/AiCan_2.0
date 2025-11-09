// api/src/services/scoring.ts

// Native ranking + royalties for Chinese Poker (Binh Xap Xam).

// Uses poker-evaluator for 3/5-card ranking (Two Plus Two LUT).

import PokerEvaluator = require("poker-evaluator");
import type { Card } from "../domain/types";

// ---------- Card normalization ----------

const RANKS = ["2","3","4","5","6","7","8","9","T","J","Q","K","A"];
const SUITS = ["S","H","D","C"];

function normCard(c: Card): string {
  // Accepts "10H" or "TH", case-insensitive; converts to evaluator format "Th"
  const s = c.toString().trim();
  const suit = s.slice(-1).toLowerCase(); // s/h/d/c
  let rank = s.slice(0, s.length - 1).toUpperCase();
  if (rank === "10") rank = "T";
  if (!SUITS.map(x=>x.toLowerCase()).includes(suit)) throw new Error(`Bad suit in ${c}`);
  if (!RANKS.includes(rank)) throw new Error(`Bad rank in ${c}`);
  return `${rank}${suit}`;
}

function norm3(cards: Card[]): string[] { if (cards.length !== 3) throw new Error("need 3"); return cards.map(normCard); }
function norm5(cards: Card[]): string[] { if (cards.length !== 5) throw new Error("need 5"); return cards.map(normCard); }

// ---------- Rank structures ----------

export type RankTuple = { category: number; handRank: number; handName: string };

// 5-card and 3-card ranks using poker-evaluator
export function handRank5(cards5: Card[]): RankTuple {
  const res = PokerEvaluator.evalHand(norm5(cards5));
  // handType: 1..9 (9 straight flush), handRank: tie-break index (library specific)
  return { category: res.handType, handRank: res.handRank, handName: res.handName };
}

export function handRank3(cards3: Card[]): RankTuple {
  const res = PokerEvaluator.evalHand(norm3(cards3));
  // Evaluator already treats 3-card hands as High/Pair/Trips (no straight/flush). (See npm docs)
  return { category: res.handType, handRank: res.handRank, handName: res.handName };
}

// ---------- Comparators ----------

export function compare5(a: Card[], b: Card[]): number {
  const ra = handRank5(a), rb = handRank5(b);
  if (ra.category !== rb.category) return Math.sign(ra.category - rb.category);
  if (ra.handRank !== rb.handRank) return Math.sign(ra.handRank - rb.handRank);
  return 0;
}

export function compare3(a: Card[], b: Card[]): number {
  const ra = handRank3(a), rb = handRank3(b);
  if (ra.category !== rb.category) return Math.sign(ra.category - rb.category);
  if (ra.handRank !== rb.handRank) return Math.sign(ra.handRank - rb.handRank);
  return 0;
}

// ---------- Royalties (Golden Nugget / common table) ----------

// Source: Golden Nugget Las Vegas 2025 live-action rules; mirrored by multiple OFC/Chinese Poker guides.
// Back (5): Straight +2, Flush +4, Full +6, Quads +10, SF +15, Royal +25
// Middle (5): Trips +2, Straight +4, Flush +8, Full +12, Quads +20, SF +30, Royal +50
// Top (3): pairs 66..AA => +1..+9; trips 222..AAA => +10..+22

const ORDER = "23456789TJQKA";
const idx = (r: string) => ORDER.indexOf(r);

function rankCounts(cards: Card[]): Map<string, number> {
  const m = new Map<string, number>();
  for (const c of cards) {
    let r = c.slice(0, c.length - 1).toUpperCase();
    if (r === "10") r = "T";
    m.set(r, (m.get(r) || 0) + 1);
  }
  return m;
}

function isFlush(cards: Card[]): boolean {
  const s = cards.map(c => c.slice(-1).toUpperCase());
  return s.every(x => x === s[0]);
}

function isRoyal(cards: Card[]): boolean {
  const ranks = new Set(cards.map(c => (c.slice(0, c.length - 1).toUpperCase() === "10" ? "T" : c.slice(0, c.length - 1).toUpperCase())));
  return ["T","J","Q","K","A"].every(r => ranks.has(r)) && isFlush(cards);
}

export function royalties5(cards5: Card[], row: "back" | "middle"): number {
  const r = handRank5(cards5);
  const name = r.handName; // "straight flush" | "four of a kind" | "full house" | "flush" | "straight" | ...
  if (row === "back") {
    if (name === "straight flush") return isRoyal(cards5) ? 25 : 15;
    if (name === "four of a kind") return 10;
    if (name === "full house") return 6;
    if (name === "flush") return 4;
    if (name === "straight") return 2;
    return 0;
  } else {
    if (name === "straight flush") return isRoyal(cards5) ? 50 : 30;
    if (name === "four of a kind") return 20;
    if (name === "full house") return 12;
    if (name === "flush") return 8;
    if (name === "straight") return 4;
    // Trips specifically score +2 in the middle
    const counts = Array.from(rankCounts(cards5).values());
    if (counts.includes(3)) return 2;
    return 0;
  }
}

export function royalties3(cards3: Card[]): number {
  const counts = rankCounts(cards3);
  const entries = Array.from(counts.entries()).sort((a,b)=>idx(a[0])-idx(b[0]));
  // Trips
  for (const [r,c] of entries) if (c === 3) return 10 + idx(r); // 222->+10 .. AAA->+22
  // Pair
  for (const [r,c] of entries) {
    if (c === 2) {
      const i = idx(r);
      // Only 66 or higher earn royalties: 66->+1 .. AA->+9
      if (i >= idx("6")) return (i - idx("5")); // 6->1 ... A->9
      return 0;
    }
  }
  return 0;
}

// Foul check: back >= middle >= top (poker strength)
export function isFoul(front3: Card[], middle5: Card[], back5: Card[]): boolean {
  return isFoulSafe(front3, middle5, back5);
}

// Safer explicit foul using correct comparators:
export function isFoulSafe(front3: Card[], middle5: Card[], back5: Card[]): boolean {
  if (compare5(back5, middle5) < 0) return true;
  const front = handRank3(front3).category;
  const middle = handRank5(middle5).category;
  const back = handRank5(back5).category;
  // Higher category is stronger; for ties, evaluator handRank breaks ties, but category check is typically enough for foul detection.
  if (back < middle) return true;
  if (middle < front) return true;
  return false;
}

// Legacy compatibility functions
import type { Hand3, Hand5 } from "../domain/types";

export function score5(h: Hand5): number {
  return handRank5(h.cards).category * 1000 + handRank5(h.cards).handRank;
}

export function score3(h: Hand3): number {
  return handRank3(h.cards).category * 1000 + handRank3(h.cards).handRank;
}
