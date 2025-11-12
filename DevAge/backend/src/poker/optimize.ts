import { Card, Rules } from './types.js';
import { respectsOrdering } from './score.js';
import { rank5 } from './rank.js';
import { Policy } from './policy.js';
import { runMonteCarloSimulation } from './montecarlo.js';
import { calculateExpectedValue } from './statistics.js';

// Generator for k-combinations
function *combinations<T>(arr: T[], k: number): Generator<T[]> {
  const n = arr.length;
  const idx = [...Array(k).keys()];
  if (k === 0) { yield []; return; }
  if (k > n) return;
  while (true) {
    yield idx.map(i => arr[i]);
    let i = k - 1;
    while (i >= 0 && idx[i] === i + n - k) i--;
    if (i < 0) break;
    idx[i]++;
    for (let j = i + 1; j < k; j++) idx[j] = idx[j - 1] + 1;
  }
}

// Get a lexicographical key for a 5-card hand
function lexKey5(c: Card[]): number[] {
  const r = rank5(c);
  // [Category, ...Kickers]
  return [r.cat, ...r.key];
}

export interface OptimizeOptions {
  pruneBackTopK?: number;  // e.g., 80
  pruneMidTopK?: number;   // e.g., 80
  rules: Rules;
  policy: Policy;
  numSimulations?: number;
  topN?: number;
}

export function optimize13(cards: Card[], opt: OptimizeOptions) {
  if (cards.length !== 13) throw new Error('optimize13 requires 13 cards');

  // 1. Generate all 1,287 back hands
  const backs: Card[][] = [];
  for (const b of combinations(cards, 5)) backs.push(b);

  // 2. Sort backs by strength (descending)
  // This is the core heuristic: a strong back is the foundation
  backs.sort((a, b) => {
    const ka = lexKey5(a);
    const kb = lexKey5(b);
    for (let i = 0; i < ka.length; i++) {
      if (ka[i] !== kb[i]) return kb[i] - ka[i];
    }
    return 0;
  });

  // 3. Prune back hands (keep top K)
  const B = opt.pruneBackTopK ? backs.slice(0, opt.pruneBackTopK) : backs;
  
  const topN = opt.topN || 1;
  const bestN: { back: Card[], mid: Card[], front: Card[], score: number }[] = [];

  // 4. Iterate over (pruned) back hands
  for (const back of B) {
    const rem8 = cards.filter(c => !back.includes(c));
    
    // 5. Generate all 56 middle hands from remaining 8
    const mids: Card[][] = [];
    for (const m of combinations(rem8, 5)) mids.push(m);

    // 6. Sort middles by strength (descending)
    mids.sort((a, b) => {
      const ka = lexKey5(a);
      const kb = lexKey5(b);
      for (let i = 0; i < ka.length; i++) {
        if (ka[i] !== kb[i]) return kb[i] - ka[i];
      }
      return 0;
    });

    // 7. Prune middle hands (keep top K)
    const M = opt.pruneMidTopK ? mids.slice(0, opt.pruneMidTopK) : mids;

    // 8. Iterate over (pruned) middle hands
    for (const mid of M) {
      const front = rem8.filter(c => !mid.includes(c)); // The remaining 3
      
      // 9. Check for fouls (Symbolic Logic guardrail)
      if (!respectsOrdering(back, mid, front)) continue;

      // 10. This is a valid, non-fouling arrangement
      let score: number;
      if (opt.policy === 'max-ev') {
        score = calculateExpectedValue(back, mid, front, opt.rules, opt.numSimulations);
      } else if (opt.policy === 'max-win-prob') {
        const scores = runMonteCarloSimulation(back, mid, front, opt.rules, opt.numSimulations);
        score = scores.filter(s => s > 0).length;
      } else {
        const key = [...lexKey5(back), ...lexKey5(mid)];
        score = key.reduce((acc, val) => acc * 15 + val, 0);
      }

      bestN.push({ back, mid, front, score });
      bestN.sort((a, b) => b.score - a.score);
      if (bestN.length > topN) {
        bestN.pop();
      }
    }
  }

  if (bestN.length === 0) throw new Error('No legal allocation found. This should be impossible with 13 cards.');
  return bestN;
}
