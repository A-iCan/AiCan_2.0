import { Arrangement, EvaluateOpts } from "../domain/types";
import { sampleOpponentsFromRemainder, scoreMatchup } from "../domain/scoring";

export async function evaluateCandidates(cands: Arrangement[], opts: EvaluateOpts) {
  const out = [];
  for (const c of cands) {
    let sum = 0, sum2 = 0, fouls = 0;
    for (let i = 0; i < opts.rollouts; i++) {
      const opp = sampleOpponentsFromRemainder(c, opts);
      const r = scoreMatchup(c, opp, opts.players);
      if (r.foul) fouls++;
      sum += r.evUnits;
      sum2 += r.evUnits * r.evUnits;
    }
    const n = opts.rollouts;
    const mean = sum / n;
    const variance = Math.max(0, sum2 / n - mean * mean);
    const sd = Math.sqrt(variance);
    const ci = [mean - 1.96 * sd / Math.sqrt(n), mean + 1.96 * sd / Math.sqrt(n)];
    out.push({
      ...c.asIO ? c.asIO() : { top: c.front.cards, middle: c.middle.cards, back: c.back.cards },
      ev_units: +mean.toFixed(3),
      ev_ci_95: [+ci[0].toFixed(3), +ci[1].toFixed(3)],
      foul_risk_pct: +(100 * fouls / n).toFixed(2),
      royalties: c.royalties || { front: 0, middle: 0, back: 0 },
      rationale: c.rationale || "Placeholder rationale"
    });
  }
  return out.sort((a, b) => b.ev_units - a.ev_units);
}

