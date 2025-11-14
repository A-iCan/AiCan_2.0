import { Router } from 'express';
import { SimulateRequest, SimulateResponse, Card } from '../domain/types';
import { validate13 } from '../services/validate';

const r = Router();

function remainingDeck(used: Card[]): Card[] {
  const ranks = '23456789TJQKA'.split('');
  const suits = ['S','H','D','C'];
  const full: Card[] = [];
  for (const rk of ranks) for (const s of suits) full.push(`${rk}${s}` as Card);
  const dead = new Set(used);
  return full.filter(c => !dead.has(c));
}

r.post('/', (req, res, next) => {
  try {
    const body = req.body as SimulateRequest;
    const used = [...body.arrangement.front.cards, ...body.arrangement.middle.cards, ...body.arrangement.back.cards];
    validate13(used); // ensure arrangement is a partition of 13 cards
    const prior = body.opponent_prior ?? 'random';
    const rollouts = Math.max(200, Math.min(20000, body.rollouts ?? 2000));

    // --- Tiny placeholder sampler (replace with real evaluator) ---
    const rem = remainingDeck(used);
    let wins = 0, total = rollouts;
    for (let i = 0; i < rollouts; i++) {
      // Sample opponents from rem (stub); evaluate delta (stub)
      // Replace with your Phase-1, verified evaluator
      wins += Math.random() < 0.5 ? 1 : 0;
    }
    const p = wins / total;
    const ev = (p * 1) + ((1 - p) * -1);
    const variance = 1; // stub
    const z = 1.645; // 90% CI
    const se = Math.sqrt((p * (1 - p)) / total);
    const ci90: [number, number] = [ev - z * se, ev + z * se];
    const resp: SimulateResponse = { ev, variance, ci90, foul_risk: body.arrangement.foul ? 1 : 0, samples: total, prior };
    return res.status(200).send(resp);
  } catch (e) { return next(e); }
});

export default r;

