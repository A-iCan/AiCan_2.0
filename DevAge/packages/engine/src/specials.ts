import { Card } from './types';

export function isSixPairs(cs: Card[]): boolean {
  const m = new Map<number, number>(); cs.forEach(c=>m.set(c.r,(m.get(c.r)??0)+1));
  let pairs=0; for (const c of m.values()) pairs += Math.floor(c/2);
  return pairs >= 6;
}

export function isThreeStraights(cs: Card[]): boolean {
  // Heuristic detector: NP-hard exact partition; for production, use DP/ILP. Here provide a conservative detector.
  // Placeholder: mark as false by default to avoid false positives in engine; can implement full search later.
  return false;
}

export function isThreeFlushes(cs: Card[]): boolean {
  const suits = cs.reduce((acc, c)=>{ acc[c.s] = (acc[c.s]??0)+1; return acc; }, {} as Record<string, number>);
  return Object.values(suits).filter(x=>x>=3).length >= 3; // conservative
}

export function isDragon(cs: Card[]): boolean {
  // 13-card straight A..K (any suits). Requires exact partition check; use robust implementation in future.
  const ranks = new Set(cs.map(c=>c.r));
  const need = new Set([2,3,4,5,6,7,8,9,10,11,12,13,14]);
  for (const r of need) if (!ranks.has(r)) return false; return true;
}

