import { Router } from 'express';
import { z } from 'zod';
import { validate } from '../middlewares/validate.js';
import { analyzeLimiter } from '../rateLimit.js';
import { DefaultRules } from '../poker/rules.js';
import { optimize13 } from '../poker/optimize.js';
import { generateExplanation } from '../poker/explanation.js';
import { logger } from '../logger.js';
import { Card } from '../poker/types.js';

const CardRegex = /^(?:[2-9TJQKA][CDHS])$/;

const AnalyzeSchema = z.object({
  body: z.object({
    cards: z.array(z.string().regex(CardRegex, "Invalid card format")).length(13, "Must provide exactly 13 cards"),
    explain: z.boolean().optional(),
    rules: z.object({
      scoopBonus: z.number().min(0).max(10).optional(),
      perHandPoint: z.number().min(1).max(10).optional()
    }).optional()
  })
});

export const analyzeRouter = Router();

analyzeRouter.post('/analyze-hand', analyzeLimiter, validate(AnalyzeSchema), async (req, res) => {
  const { cards, explain, rules: r } = (req as any).validated.body;
  
  // 1. Apply rules from request, or defaults
  const rules = { ...DefaultRules, ...(r ?? {}) };

  try {
    // 2. Run the deterministic, symbolic optimizer (Math/Stats Pillar)
    const top3 = optimize13(cards as Card[], {
      rules, 
      policy: 'max-ev',
      pruneBackTopK: 80, // Tunable performance parameter
      pruneMidTopK: 80,  // Tunable performance parameter
      topN: 3,
      numSimulations: 200 // Tunable performance parameter
    });
    const best = top3[0];

    let explanation: string | undefined;

    // 3. (Optional) Use the new explanation engine
    if (explain) {
      explanation = generateExplanation(top3);
    }

    // 4. Return the verifiable, optimal result
    return res.json({ ok: true, best, rules, explanation });

  } catch (err) {
    logger.error({ err, cards }, "Optimization pipeline failed");
    if (err instanceof Error && err.message.includes("no legal allocation found")) {
      return res.status(500).json({ error: "INTERNAL_ERROR", details: "A legal, non-fouling hand could not be constructed. This should not happen with 13 cards." });
    }
    return res.status(500).json({ error: "INTERNAL_ERROR", details: "An unknown error occurred during optimization." });
  }
});
