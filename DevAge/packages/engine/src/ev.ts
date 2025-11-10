import { Arrangement, Card, Rules } from './types';
import { scoreHeadsUp } from './score';
import { enumerateArrangements } from './enumerate';

function deckMinus(all: Card[], mine: Card[]): Card[] {
  const m = new Map<string, Card[]>();
  // Group all cards by their string representation
  all.forEach(c=>{
    const key = `${c.r}${c.s}`;
    if (!m.has(key)) m.set(key, []);
    m.get(key)!.push(c);
  });
  // Remove mine cards
  mine.forEach(c=>{
    const key = `${c.r}${c.s}`;
    const arr = m.get(key);
    if (arr && arr.length > 0) arr.pop();
  });
  // Flatten remaining cards
  const out: Card[] = [];
  for (const cards of m.values()) {
    out.push(...cards);
  }
  return out;
}

export type EVResult = { mean: number; sd: number; n: number; pScoop: number };

export function estimateEV(my: Arrangement, rules: Rules, samples: Card[][], all52: Card[]): EVResult {
  const vals: number[] = [];
  let scoops=0;
  for (const opp13 of samples) {
    // Opponent chooses best legal by deterministic enumerate (with beam pruning for speed)
    const oppCands = enumerateArrangements(opp13, { backTopK: 50, middleTopK: 50 });
    if (oppCands.length===0) continue; // extremely rare if input valid
    // naive: choose the arrangement with max expected row score vs ours (or simply max royalties+rows against ours)
    let best = oppCands[0];
    let bestScore = -1e9;
    for (const c of oppCands) {
      const s = scoreHeadsUp(my, c, rules).total * -1; // opponent's perspective
      if (s>bestScore) { bestScore = s; best = c; }
    }
    const res = scoreHeadsUp(my, best, rules);
    vals.push(res.total);
    if (res.scoop===1) scoops++;
  }
  const n = vals.length; const mean = vals.reduce((a,b)=>a+b,0)/Math.max(1,n);
  const sd = Math.sqrt(vals.reduce((a,b)=>a+(b-mean)**2,0)/Math.max(1,n-1));
  return { mean, sd, n, pScoop: n? (scoops/n):0 };
}

