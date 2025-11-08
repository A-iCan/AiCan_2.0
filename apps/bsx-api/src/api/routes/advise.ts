// Advise route handler
// Authority: Standard Operating Procedure v24.1

import { Router, Request, Response } from "express";
import { AdviseRequestSchema } from "../../validation/schemas";
import { enumerateLegalSplits } from "../../core/enumerate";
import { rank5, rank3, royaltyFor, compareLane } from "../../core/score";
import { evAgainstPool } from "../../core/ev";
import { performance } from "node:perf_hooks";

export const advise = Router();

advise.post("/", (req: Request, res: Response) => {
  const t0 = performance.now();
  const parsed = AdviseRequestSchema.safeParse(req.body);
  
  if (!parsed.success) {
    return res.status(400).json({ error: parsed.error.flatten() });
  }

  const { cards, options } = parsed.data;

  // Basic dedupe
  const set = new Set(cards.map(c => `${c.rank}${c.suit}`));
  if (set.size !== 13) {
    return res.status(400).json({ error: "Duplicate cards" });
  }

  const candidates = enumerateLegalSplits(cards);

  const scored = candidates.map(s => {
    const rF = rank3(s.front);
    const rM = rank5(s.middle);
    const rB = rank5(s.back);
    
    // Check for foul: back < middle or middle < front
    const backVsMid = compareLane(rB, rM);
    const midVsFront = compareLane(rM, rF);
    const foul = backVsMid < 0 || midVsFront < 0;
    
    const royalty = royaltyFor(s.front, "front", rF) + 
                    royaltyFor(s.middle, "middle", rM) + 
                    royaltyFor(s.back, "back", rB);
    
    return { ...s, score: { royalty, foul } };
  }).filter(x => !x.score.foul);

  // Sort by royalty then tie-break by internal strength metrics
  scored.sort((a, b) => b.score.royalty - a.score.royalty);

  const top = scored.slice(0, options.top_k).map(s => {
    let ev;
    let note: string | undefined;
    
    if (options.ev_mode === "pool") {
      const evStartTime = performance.now();
      const evValue = evAgainstPool(s, { rollouts: options.ev_rollouts });
      const evElapsed = performance.now() - evStartTime;
      
      // Latency guard: if EV took too long, warn user
      if (evElapsed > 1500) {
        note = "EV calculation exceeded latency budget; result may be less accurate";
      }
      
      ev = { mode: "pool" as const, hands: options.ev_rollouts, units: evValue };
    } else {
      ev = undefined;
    }
    
    return {
      front: s.front.map(c => `${c.rank}${c.suit}`),
      middle: s.middle.map(c => `${c.rank}${c.suit}`),
      back: s.back.map(c => `${c.rank}${c.suit}`),
      score: s.score,
      ev,
      rationale: [] // Later: attach feature explanations
    };
  });

  const elapsed = Math.round(performance.now() - t0);
  
  // Latency guard: if total elapsed > 300ms, add note
  const note = elapsed > 300 ? "Response exceeded target latency; consider reducing top_k or disabling EV" : undefined;
  
  return res.json({ 
    recommendations: top, 
    meta: { 
      elapsed_ms: elapsed, 
      enum_count: candidates.length,
      scoring_version: "1.0.0",
      rules_variant: "standard",
      ...(note && { note })
    } 
  });
});

