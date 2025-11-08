import { Router } from "express";
import { ulid } from "ulid";
import { z } from "zod";
import { dedupeAndValidate13 } from "../lib/validation.js";
import { generateCandidates } from "../services/arranger.js";
import { evaluate } from "../services/evaluator.js";

export const arrangeRouter = Router();

const Body = z.object({
  cards: z.array(z.string()).length(13),
  k: z.number().int().min(1).max(20).default(5).optional(),
  rolloutBudget: z.number().int().min(0).max(2000).default(0).optional(),
  opponentProfileId: z.string().optional()
});

arrangeRouter.post("/", (req, res, next) => {
  const t0 = Date.now();
  try {
    const body = Body.parse(req.body);
    const cards = dedupeAndValidate13(body.cards);
    const k = body.k ?? 5;
    const cands = generateCandidates(cards, k);
    const ranked = evaluate(cands, cards, { rolloutBudget: body.rolloutBudget ?? 0 });
    res.json({ traceId: ulid(), computationMs: Date.now()-t0, candidates: ranked });
  } catch (e: any) {
    e.status = 400;
    next(e);
  }
});

