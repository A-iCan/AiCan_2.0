import { Arrangement, Card, Rules } from './types';
import { scoreHeadsUp } from './score';
import { enumerateArrangements } from './enumerate';

// Student's t-distribution critical values for 95% confidence (two-tailed)
// Key = Degrees of Freedom (N-1).
const T_VALUES_95: Record<number, number> = {
  1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
  8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145,
  15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
  21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056,
  27: 2.052, 28: 2.048, 29: 2.045,
};

export function getTValue(n: number): number {
  if (n <= 1) return Infinity; // CI is undefined for N=1
  const df = n - 1;
  if (df < 30) return T_VALUES_95[df];
  // For N > 30, the Normal distribution (Z-score) is a safe approximation.
  return 1.960;
}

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

export type EVResult = {
  mean: number;
  sd: number;
  n: number;
  pScoop: number;
  ci95: [number, number]; // 95% confidence interval for mean
  convergence: boolean;    // Has the estimate converged? (CI width < 0.5)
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
  if (n === 0) return { mean: 0, sd: 0, n: 0, pScoop: 0, ci95: [0, 0], convergence: false };
  const mean = vals.reduce((a,b)=>a+b,0)/n;
  // Handle n=1 case: sample standard deviation is undefined, use 0
  const sd = n === 1 ? 0 : Math.sqrt(vals.reduce((a,b)=>a+(b-mean)**2,0)/(n-1));

  // Calculate 95% confidence interval using rigorous Student-t distribution
  const tValue = getTValue(n);
  let ci95: [number, number] = [0, 0];
  let convergence = false;

  if (tValue === Infinity) {
    ci95 = [-Infinity, Infinity]; // CI is undefined
  } else {
    const marginOfError = tValue * (sd / Math.sqrt(n));
    ci95 = [mean - marginOfError, mean + marginOfError];
    // Check convergence: CI width < 0.5 points
    convergence = (ci95[1] - ci95[0]) < 0.5;
  }

  return { mean, sd, n, pScoop: scoops/n, ci95, convergence };
}

