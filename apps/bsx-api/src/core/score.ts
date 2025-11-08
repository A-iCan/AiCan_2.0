// Hand ranking and scoring
// Authority: Standard Operating Procedure v24.1

import { Card, rankValue } from "./cards";

export type HandRank =
  | { kind: "high"; ranks: number[] }
  | { kind: "pair"; pair: number; kickers: number[] }
  | { kind: "two-pair"; hi: number; lo: number; kicker: number }
  | { kind: "three"; trips: number; kickers: number[] }
  | { kind: "straight"; hi: number }
  | { kind: "flush"; ranks: number[] }
  | { kind: "fullhouse"; trips: number; pair: number }
  | { kind: "four"; quads: number; kicker: number }
  | { kind: "straightflush"; hi: number };

export function rank5(cards: Card[]): HandRank {
  if (cards.length !== 5) {
    return { kind: "high", ranks: [0, 0, 0, 0, 0] };
  }
  
  // Simplified evaluator (production would use bitboard or prime-hash)
  const ranks = cards.map(c => rankValue(c.rank)).sort((a, b) => b - a);
  const suits = cards.map(c => c.suit);
  
  // Check for flush
  const isFlush = suits.every(s => s === suits[0]);
  
  // Check for straight (handle A-2-3-4-5 as low straight)
  const sortedRanks = [...ranks].sort((a, b) => a - b);
  const isStraight = sortedRanks.every((r, i) => i === 0 || sortedRanks[i] - sortedRanks[i - 1] === 1) ||
    (sortedRanks[0] === 0 && sortedRanks[1] === 1 && sortedRanks[2] === 2 && sortedRanks[3] === 3 && sortedRanks[4] === 12); // A-2-3-4-5
  
  if (isFlush && isStraight) {
    // Handle A-2-3-4-5 straight flush (wheel)
    const hi = (sortedRanks[0] === 0 && sortedRanks[4] === 12) ? 3 : sortedRanks[4];
    return { kind: "straightflush", hi };
  }
  
  // Count rank frequencies
  const freq: Record<number, number> = {};
  ranks.forEach(r => { freq[r] = (freq[r] || 0) + 1; });
  
  const counts = Object.values(freq).sort((a, b) => b - a);
  
  if (counts[0] === 4) {
    const quads = Number(Object.keys(freq).find(r => freq[Number(r)] === 4));
    const kicker = Number(Object.keys(freq).find(r => freq[Number(r)] === 1));
    return { kind: "four", quads, kicker };
  }
  
  if (counts[0] === 3 && counts[1] === 2) {
    const trips = Number(Object.keys(freq).find(r => freq[Number(r)] === 3));
    const pair = Number(Object.keys(freq).find(r => freq[Number(r)] === 2));
    return { kind: "fullhouse", trips, pair };
  }
  
  if (isFlush) {
    return { kind: "flush", ranks };
  }
  
  if (isStraight) {
    // Handle A-2-3-4-5 (wheel) - hi is 5, not A
    const hi = (sortedRanks[0] === 0 && sortedRanks[4] === 12) ? 3 : sortedRanks[4]; // 5 is rank 3
    return { kind: "straight", hi };
  }
  
  if (counts[0] === 3) {
    const trips = Number(Object.keys(freq).find(r => freq[Number(r)] === 3));
    const kickers = ranks.filter(r => r !== trips).slice(0, 2);
    return { kind: "three", trips, kickers };
  }
  
  if (counts[0] === 2 && counts[1] === 2) {
    const pairs = Object.keys(freq).filter(r => freq[Number(r)] === 2).map(Number).sort((a, b) => b - a);
    const kicker = ranks.find(r => !pairs.includes(r)) || 0;
    return { kind: "two-pair", hi: pairs[0], lo: pairs[1], kicker };
  }
  
  if (counts[0] === 2) {
    const pair = Number(Object.keys(freq).find(r => freq[Number(r)] === 2));
    const kickers = ranks.filter(r => r !== pair).slice(0, 3);
    return { kind: "pair", pair, kickers };
  }
  
  return { kind: "high", ranks };
}

export function rank3(cards: Card[]): HandRank {
  if (cards.length !== 3) {
    return { kind: "high", ranks: [0, 0, 0] };
  }
  
  // 3-card evaluator (pair/high only)
  const ranks = cards.map(c => rankValue(c.rank)).sort((a, b) => b - a);
  const freq: Record<number, number> = {};
  ranks.forEach(r => { freq[r] = (freq[r] || 0) + 1; });
  
  const counts = Object.values(freq).sort((a, b) => b - a);
  
  if (counts[0] === 3) {
    return { kind: "three", trips: ranks[0], kickers: [] };
  }
  
  if (counts[0] === 2) {
    const pair = Number(Object.keys(freq).find(r => freq[Number(r)] === 2));
    const kicker = ranks.find(r => r !== pair) || 0;
    return { kind: "pair", pair, kickers: [kicker] };
  }
  
  return { kind: "high", ranks };
}

export function royaltyFor(hand: Card[], lane: "front"|"middle"|"back", r: HandRank): number {
  // Map royalties per BSX ruleset
  if (lane === "front") {
    if (r.kind === "pair" && r.pair === rankValue("A")) return 1;
    if (r.kind === "three") return 3;
  }
  
  if (lane === "middle" || lane === "back") {
    if (r.kind === "flush") return 2;
    if (r.kind === "straight") return 4;
    if (r.kind === "fullhouse") return 6;
    if (r.kind === "four") return 10;
    if (r.kind === "straightflush") {
      if (r.hi === rankValue("A")) return 25; // Royal flush
      return 15; // Straight flush
    }
  }
  
  return 0;
}

export function compareLane(a: HandRank, b: HandRank): number {
  // +1 if a>b, -1 if a<b, 0 if tie
  const rankOrder = ["high", "pair", "two-pair", "three", "straight", "flush", "fullhouse", "four", "straightflush"];
  const aIdx = rankOrder.indexOf(a.kind);
  const bIdx = rankOrder.indexOf(b.kind);
  
  if (aIdx !== bIdx) {
    return aIdx > bIdx ? 1 : -1;
  }
  
  // Same rank kind, compare values with type guards
  switch (a.kind) {
    case "straightflush":
    case "straight":
      if (a.kind === b.kind && "hi" in a && "hi" in b) {
        return (a.hi || 0) > (b.hi || 0) ? 1 : (a.hi || 0) < (b.hi || 0) ? -1 : 0;
      }
      return 0;
    case "four":
      if (a.kind === b.kind && "quads" in a && "quads" in b && "kicker" in a && "kicker" in b) {
        if (a.quads !== b.quads) return a.quads > b.quads ? 1 : -1;
        return (a.kicker || 0) > (b.kicker || 0) ? 1 : (a.kicker || 0) < (b.kicker || 0) ? -1 : 0;
      }
      return 0;
    case "fullhouse":
      if (a.kind === b.kind && "trips" in a && "trips" in b && "pair" in a && "pair" in b) {
        if (a.trips !== b.trips) return a.trips > b.trips ? 1 : -1;
        return (a.pair || 0) > (b.pair || 0) ? 1 : (a.pair || 0) < (b.pair || 0) ? -1 : 0;
      }
      return 0;
    case "three":
      if (a.kind === b.kind && "trips" in a && "trips" in b && "kickers" in a && "kickers" in b) {
        if (a.trips !== b.trips) return a.trips > b.trips ? 1 : -1;
        // Compare kickers
        for (let i = 0; i < Math.max(a.kickers.length, b.kickers.length); i++) {
          const ak = a.kickers[i] || 0;
          const bk = b.kickers[i] || 0;
          if (ak !== bk) return ak > bk ? 1 : -1;
        }
      }
      return 0;
    case "two-pair":
      if (a.kind === b.kind && "hi" in a && "hi" in b && "lo" in a && "lo" in b && "kicker" in a && "kicker" in b) {
        if (a.hi !== b.hi) return a.hi > b.hi ? 1 : -1;
        if (a.lo !== b.lo) return a.lo > b.lo ? 1 : -1;
        return (a.kicker || 0) > (b.kicker || 0) ? 1 : (a.kicker || 0) < (b.kicker || 0) ? -1 : 0;
      }
      return 0;
    case "pair":
      if (a.kind === b.kind && "pair" in a && "pair" in b && "kickers" in a && "kickers" in b) {
        if (a.pair !== b.pair) return a.pair > b.pair ? 1 : -1;
        // Compare kickers
        for (let i = 0; i < Math.max(a.kickers.length, b.kickers.length); i++) {
          const ak = a.kickers[i] || 0;
          const bk = b.kickers[i] || 0;
          if (ak !== bk) return ak > bk ? 1 : -1;
        }
      }
      return 0;
    case "flush":
    case "high":
      if (a.kind === b.kind && "ranks" in a && "ranks" in b) {
        // Compare ranks from highest to lowest
        const aRanks = a.ranks || [];
        const bRanks = b.ranks || [];
        for (let i = 0; i < Math.max(aRanks.length, bRanks.length); i++) {
          const ar = aRanks[i] || 0;
          const br = bRanks[i] || 0;
          if (ar !== br) return ar > br ? 1 : -1;
        }
      }
      return 0;
    default:
      return 0;
  }
}

