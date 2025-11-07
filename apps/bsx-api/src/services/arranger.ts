import { Hand3, Hand5, compare3, compare5, isFoul } from "../lib/poker.js";

export type Candidate = {
  front: Hand3; middle: Hand5; back: Hand5;
  foul: boolean; royalties: number;
  ev: number; variance: number; ci95: [number, number];
  rationale: string;
};

export function generateCandidates(cards: string[], k = 5): Candidate[] {
  // Heuristic seeds: (A) strongest 5 to back, next 5 to middle, hi-3 to front (B) try pair-front if available,
  // (C) spread pairs to reduce foul risk, (D) chase royalty if SF/Flush draws exist (bounded)
  // For scaffold: produce a small, diverse set and fill metrics with zeros (evaluator populates later).
  const sorted = [...cards].sort(); // stable baseline
  const back  = sorted.slice(8,13);
  const middle= sorted.slice(3,8);
  const front = sorted.slice(0,3);

  const base: Candidate = {
    front, middle, back,
    foul: isFoul(front, middle, back),
    royalties: 0, ev: 0, variance: 0, ci95: [0,0],
    rationale: "Baseline split by rank tiers"
  };

  const variants: Candidate[] = [base];
  // Variant: promote highest kicker to front to strengthen 3-hand
  if (middle.length===5){
    const v2b = [...back], v2m = [...middle], v2f = [...front];
    v2f[2] = v2m.pop()!;
    v2m.push(v2f[0]); v2f[0] = v2b.shift()!;
    const c2: Candidate = {
      front: v2f, middle: v2m, back: v2b as Hand5,
      foul: isFoul(v2f, v2m, v2b as Hand5),
      royalties: 0, ev: 0, variance: 0, ci95: [0,0],
      rationale: "Front-strengthening swap"
    };
    variants.push(c2);
  }

  // Deduplicate by tuple
  const uniq = new Map<string, Candidate>();
  for (const c of variants) {
    const key = `${c.front.join(",")}|${c.middle.join(",")}|${c.back.join(",")}`;
    if (!uniq.has(key)) uniq.set(key, c);
  }
  return Array.from(uniq.values()).slice(0, k);
}
