import { Router } from "express";
import { z } from "zod";
import { generateCandidates } from "../../services/arranger";
import { evaluateCandidates } from "../../services/evaluator";

const router = Router();
const RANKS = "23456789TJQKA"; 
const SUITS = "CDHS";
const cardSchema = z.string().regex(/^[2-9TJQKA][CDHS]$/);
const bodySchema = z.object({
  cards: z.array(cardSchema).length(13),
  players: z.number().int().min(2).max(4).default(4),
  opponent_profile_id: z.string().default("default"),
  k: z.number().int().min(1).max(10).default(3),
  rollouts: z.number().int().min(500).max(20000).default(3000)
});

router.post("/", async (req, res, next) => {
  try {
    const input = bodySchema.parse(req.body);
    const cands = generateCandidates(input.cards);
    const ranked = await evaluateCandidates(cands, input);
    res.json(ranked.slice(0, input.k));
  } catch (e: any) { 
    next(e); 
  }
});

export default router;

