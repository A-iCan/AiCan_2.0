import { Router } from "express";
import { z } from "zod";
import { SimulateRequest, SimulateResponse } from "../../domain/types";
import { sampleOpponentsFromRemainder, scoreMatchup } from "../../domain/scoring";

const router = Router();
const bodySchema = z.object({
  arrangement: z.object({
    front: z.object({ cards: z.array(z.string()) }),
    middle: z.object({ cards: z.array(z.string()) }),
    back: z.object({ cards: z.array(z.string()) })
  }),
  opponent_prior: z.enum(["random", "tight", "loose"]).default("random"),
  rollouts: z.number().int().min(500).max(20000).default(3000),
  players: z.number().int().min(2).max(4).default(4)
});

router.post("/", async (req, res, next) => {
  try {
    const input = bodySchema.parse(req.body);
    const arrangement = input.arrangement as any;
    const opts = {
      rollouts: input.rollouts,
      players: input.players,
      opponent_prior: input.opponent_prior
    };
    
    // Information-set Monte Carlo evaluation
    let sum = 0, sum2 = 0, fouls = 0;
    for (let i = 0; i < opts.rollouts; i++) {
      const opp = sampleOpponentsFromRemainder(arrangement, opts);
      const r = scoreMatchup(arrangement, opp, opts.players);
      if (r.foul) fouls++;
      sum += r.evUnits;
      sum2 += r.evUnits * r.evUnits;
    }
    
    const n = opts.rollouts;
    const mean = sum / n;
    const variance = Math.max(0, sum2 / n - mean * mean);
    const sd = Math.sqrt(variance);
    const z = 1.96; // 95% CI
    const ci = [mean - z * sd / Math.sqrt(n), mean + z * sd / Math.sqrt(n)];
    
    const response: SimulateResponse = {
      ev_units: +mean.toFixed(3),
      ev_ci_95: [+ci[0].toFixed(3), +ci[1].toFixed(3)],
      variance: +variance.toFixed(3),
      foul_risk_pct: +(100 * fouls / n).toFixed(2),
      samples: n,
      prior: opts.opponent_prior
    };
    
    res.json(response);
  } catch (e: any) {
    next(e);
  }
});

export default router;

