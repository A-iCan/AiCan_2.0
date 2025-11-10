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
    // Opponent maximizes their own score (not minimizes ours)
    // Score from opponent's perspective: scoreHeadsUp(oppArrangement, myArrangement, rules)
    // Positive total means opponent wins, negative means we win
    let best = oppCands[0];
    let bestScore = -1e9;
    for (const c of oppCands) {
      // Score from opponent's perspective: c vs my
      const s = scoreHeadsUp(c, my, rules).total;
      if (s > bestScore) { bestScore = s; best = c; }
    }
    const res = scoreHeadsUp(my, best, rules);
    vals.push(res.total);
    if (res.scoop===1) scoops++;
  }
  const n = vals.length;
  if (n === 0) return { mean: 0, sd: 0, n: 0, pScoop: 0 };
  const mean = vals.reduce((a,b)=>a+b,0)/n;
  // Handle n=1 case: sample standard deviation is undefined, use 0
  const sd = n === 1 ? 0 : Math.sqrt(vals.reduce((a,b)=>a+(b-mean)**2,0)/(n-1));
  return { mean, sd, n, pScoop: scoops/n };
}

