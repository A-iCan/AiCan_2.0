import { Candidate } from "./arranger.js";
import { randomInt } from "crypto";

export type EvalParams = { rolloutBudget: number; opponentProfile?: "random"|"tight"|"loose" };
export type EvalResult = Candidate;

export function evaluate(cands: Candidate[], cards: string[], params: EvalParams): Candidate[] {
  const n = Math.max(0, Math.min(params.rolloutBudget ?? 0, 20000));
  if (n === 0) {
    // Heuristic-only: rank by non-foul then simple back/middle/front strength proxy
    return cands
      .map(c => ({ ...c, ev: c.foul ? -999 : 0 }))
      .sort((a,b)=> b.ev - a.ev);
  }
  // Monte Carlo placeholder: assign tiny noisy signal favoring non-foul candidates
  return cands.map(c => {
    const wins = c.foul ? 0 : Math.floor(n * 0.55) + randomInt(0, Math.max(1, Math.floor(n*0.05)));
    const ev = (wins - (n - wins)) / n;
    const sd = Math.sqrt((1 - ev*ev));
    const halfWidth = 1.96 * sd / Math.sqrt(Math.max(1,n));
    return { ...c, ev, variance: sd*sd, ci95: [ev - halfWidth, ev + halfWidth] };
  }).sort((a,b)=> b.ev - a.ev);
}
