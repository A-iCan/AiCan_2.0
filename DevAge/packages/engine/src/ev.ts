import { Arrangement, Card, Rules, Rank, Suit } from './types';
import { scoreHeadsUp } from './score';
import { enumerateArrangements } from './enumerate';

function keyCard(c: Card): string {
  return `${c.r}|${c.s}`;
}

function deckMinus(all: Card[], mine: Card[]): Card[] {
  const m = new Map<string, number>();
  // Count all cards
  all.forEach(c => {
    const k = keyCard(c);
    m.set(k, (m.get(k) ?? 0) + 1);
  });
  // Remove mine cards
  mine.forEach(c => {
    const k = keyCard(c);
    m.set(k, (m.get(k) ?? 0) - 1);
  });
  // Reconstruct remaining deck
  const out: Card[] = [];
  for (const [k, count] of m.entries()) {
    if (count > 0) {
      const [rStr, sStr] = k.split('|');
      const r = Number(rStr) as Rank;
      const s = sStr as Suit;
      for (let i = 0; i < count; i++) {
        out.push({ r, s });
      }
    }
  }
  return out;
}

export type EVResult = {
  mean: number;
  sd: number;
  n: number;
  pScoop: number;
  ci95: number;
  opponent_policy: 'best_response_beam';
};

export function estimateEV(my: Arrangement, rules: Rules, samples: Card[][], all52: Card[]): EVResult {
  const vals: number[] = [];
  let scoops=0;
  for (const opp13 of samples) {
    // Opponent chooses best legal by deterministic enumerate (with beam pruning for speed)
    const oppCands = enumerateArrangements(opp13, { backTopK: 50, middleTopK: 50 });
    if (oppCands.length===0) continue; // extremely rare if input valid
    // Opponent maximizes their own score (not minimizes ours)
    // Score from opponent's perspective: swap my/opp in scoreHeadsUp
    let best = oppCands[0];
    let bestScore = -1e9;
    for (const c of oppCands) {
      const s = scoreHeadsUp(c, my, rules).total; // opponent's arrangement vs mine
      if (s>bestScore) { bestScore = s; best = c; }
    }
    const res = scoreHeadsUp(my, best, rules);
    vals.push(res.total);
    if (res.scoop===1) scoops++;
  }
  const n = vals.length;
  if (n === 0) return { mean: 0, sd: 0, n: 0, pScoop: 0, ci95: 0, opponent_policy: 'best_response_beam' };
  const mean = vals.reduce((a,b)=>a+b,0)/n;
  // Handle n=1 case: sample standard deviation is undefined, use 0
  const sd = n === 1 ? 0 : Math.sqrt(vals.reduce((a,b)=>a+(b-mean)**2,0)/(n-1));
  // 95% confidence interval: mean ± 1.96 * SE, where SE = sd / sqrt(n)
  const se = sd / Math.sqrt(Math.max(1, n));
  const ci95 = 1.96 * se;
  return { mean, sd, n, pScoop: scoops/n, ci95, opponent_policy: 'best_response_beam' };
}

