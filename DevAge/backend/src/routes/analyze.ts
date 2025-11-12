import { Router } from 'express';
import { z } from 'zod';
import { validate } from '../middlewares/validate.js';
import { analyzeLimiter } from '../rateLimit.js';
import { DefaultRules } from '../poker/rules.js';
import { optimize13 } from '../poker/optimize.js';
import { getGemini } from '../services/gemini.js';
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

export const analyzeRouter: Router = Router();

analyzeRouter.post('/analyze-hand', analyzeLimiter, validate(AnalyzeSchema), async (req, res) => {
  const { cards, explain, rules: r } = (req as any).validated.body;
  
  // 1. Apply rules from request, or defaults
  const rules = { ...DefaultRules, ...(r ?? {}) };

  try {
    // 2. Run the deterministic, symbolic optimizer (Math/Stats Pillar)
    const best = optimize13(cards as Card[], { 
      rules, 
      pruneBackTopK: 80, // Tunable performance parameter
      pruneMidTopK: 80  // Tunable performance parameter
    });

    let explanation: string | undefined;

    // 3. (Optional) Use the Neural Engine for explanation
    if (explain) {
      try {
        const g = getGemini();
        if (g) {
          const model = g.getGenerativeModel({ model: 'gemini-1.5-pro' });
          const prompt = `Explain succinctly (1-2 sentences) why this is a strong Binh Xap Xam (Chinese Poker) arrangement. Focus on the main powerhouse (e.g., "The Full House in back is secured...").

Cards: ${cards.join(' ')}
Back: ${best.back.join(' ')}
Middle: ${best.mid.join(' ')}
Front: ${best.front.join(' ')}
Constraints: back >= middle >= front; front is only trips/pair/high.`;
          
          const out = await model.generateContent(prompt);
          explanation = out.response.text();
        }
      } catch (err) {
        logger.error({ err }, "Gemini explanation service failed");
        explanation = "AI explanation is currently unavailable.";
      }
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
