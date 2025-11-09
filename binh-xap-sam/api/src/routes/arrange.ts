import { Router } from 'express';
import { validate13 } from '../services/validate';
import { rankByEV } from '../services/arranger';
import { ArrangeRequest, ArrangeResponse } from '../domain/types';

const r = Router();

r.post('/', async (req, res, next) => {
  try {
    const body = req.body as ArrangeRequest;
    validate13(body.cards as any);
    
    // Use EV-based ranking (heuristic shortlist → Monte-Carlo EV)
    const k = body.k && body.k > 0 ? Math.min(body.k, 10) : 3;
    const shortlistSize = Math.max(k * 3, 12); // Generate more candidates for EV ranking
    const simsPerCand = 2000; // Monte-Carlo simulations per candidate
    
    const { best, ranked } = await rankByEV(body.cards, shortlistSize, simsPerCand);
    
    // Return top-k candidates with EV annotated
    const candidates = ranked.slice(0, k).map(c => ({
      ...c,
      ev: (c as any).ev,
      rationale: c.rationale || `EV: ${((c as any).ev ?? 0).toFixed(2)}, Royalties: ${c.royalties}, Foul: ${c.foul}`
    }));
    
    const response: ArrangeResponse = { candidates };
    return res.status(200).send(response);
  } catch (e) { return next(e); }
});

export default r;

