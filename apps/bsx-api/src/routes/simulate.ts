import { Router } from "express";
import { ulid } from "ulid";
import { z } from "zod";
import { dedupeAndValidate13, Three, Five } from "../lib/validation.js";
import { evaluate } from "../services/evaluator.js";

export const simulateRouter = Router();
const Body = z.object({
  cards: z.array(z.string()).length(13),
  front: Three, middle: Five, back: Five,
  rolloutBudget: z.number().int().min(100).max(20000).default(2000).optional(),
  opponentProfileId: z.string().optional()
});

simulateRouter.post("/", (req, res, next) => {
  const t0 = Date.now();
  try {
    const b = Body.parse(req.body);
    const cards = dedupeAndValidate13(b.cards);
    const ranked = evaluate([{
      front: b.front, middle: b.middle, back: b.back,
      foul: false, royalties: 0, ev: 0, variance: 0, ci95: [0,0], rationale: "Provided"
    }], cards, { rolloutBudget: b.rolloutBudget ?? 2000 });
    res.json({ traceId: ulid(), computationMs: Date.now()-t0, result: ranked[0] });
  } catch (e: any) {
    e.status = 400; next(e);
  }
});

