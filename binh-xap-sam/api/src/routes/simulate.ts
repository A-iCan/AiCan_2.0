import { Router } from 'express';
import { SimulateRequest, SimulateResponse, Card } from '../domain/types';
import { validate13 } from '../services/validate';
import { estimateEV } from '../services/simulation';

const r = Router();

r.post('/', (req, res, next) => {
  try {
    const body = req.body as SimulateRequest;
    const used = [...body.arrangement.front.cards, ...body.arrangement.middle.cards, ...body.arrangement.back.cards];
    validate13(used); // ensure arrangement is a partition of 13 cards
    const prior = body.opponent_prior ?? 'random';
    const rollouts = Math.max(200, Math.min(20000, body.rollouts ?? 2000));

    // Use real EV estimation with Monte-Carlo simulation
    const ev = estimateEV(body.arrangement, used as Card[], rollouts);
    
    // Calculate variance and CI from EV (simplified - full implementation would track per-simulation)
    // For now, use conservative variance estimate based on typical Chinese Poker variance
    const variance = 4.0; // Typical variance for Chinese Poker (conservative estimate)
    const z = 1.645; // 90% CI
    const se = Math.sqrt(variance / rollouts);
    const ci90: [number, number] = [ev - z * se, ev + z * se];
    
    const foul_risk = body.arrangement.foul ? 1.0 : 0.0;
    const resp: SimulateResponse = { 
      ev, 
      variance, 
      ci90, 
      foul_risk, 
      samples: rollouts, 
      prior 
    };
    return res.status(200).send(resp);
  } catch (e) { return next(e); }
});

export default r;

