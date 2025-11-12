import { Router } from 'express';
import { z } from 'zod';
import { validate } from '../middleware/validate.js';
import { analyzeLimiter } from '../rateLimit.js';
import { getGemini } from '../services/gemini.js';
import { logger } from '../logger.js';
import { parse13 } from '@bxz/engine/src/cards.js';
import { enumerateArrangements } from '@bxz/engine/src/enumerate.js';
import { isLegalArrangement } from '@bxz/engine/src/legality.js';
import { scoreHeadsUp } from '@bxz/engine/src/score.js';
import { estimateEV } from '@bxz/engine/src/ev.js';
import { ClosedFaceBaseline } from '@bxz/engine/src/royalties.js';
import { Card } from '@bxz/engine/src/types.js';

const AnalyzeSchema = z.object({
  body: z.object({
    cards: z.array(z.string().regex(/^[2-9TJQKA][CDHS]$/i)).length(13),
    beam: z.object({
      backTopK: z.number().int().positive().optional(),
      middleTopK: z.number().int().positive().optional()
    }).optional(),
    explain: z.boolean().optional(),
    includeEV: z.boolean().optional(),
    evSamples: z.number().int().positive().max(1000).optional()
  })
});

const ScoreSchema = z.object({
  body: z.object({
    mine: z.object({
      back: z.array(z.any()).length(5),
      middle: z.array(z.any()).length(5),
      front: z.array(z.any()).length(3)
    }),
    opp: z.object({
      back: z.array(z.any()).length(5),
      middle: z.array(z.any()).length(5),
      front: z.array(z.any()).length(3)
    })
  })
});

export const analyzeRouter: Router = Router();

analyzeRouter.post('/analyze', analyzeLimiter, validate(AnalyzeSchema), async (req, res) => {
  try {
    const { cards, beam, explain, includeEV, evSamples = 100 } = (req as any).validated.body;

    const parsed = parse13(cards);
    const beamParams = beam ?? { backTopK: 80, middleTopK: 80 };
    const arrangements = enumerateArrangements(parsed, beamParams);

    if (arrangements.length === 0) {
      return res.status(400).json({
        error: 'NO_LEGAL_ARRANGEMENTS',
        message: 'No legal arrangements found for this hand'
      });
    }

    const best = arrangements[0];
    const legal = isLegalArrangement(best);

    let explanation: string | undefined;
    if (explain) {
      try {
        const gemini = getGemini();
        if (gemini) {
          const model = gemini.getGenerativeModel({ model: 'gemini-1.5-flash' });
          const prompt = `You are a Chinese Poker (Binh Xap Xam) expert. Explain this hand arrangement in 2-3 sentences focusing on the key strengths and strategy.

Cards dealt: ${cards.join(' ')}
Best arrangement:
- Back (5 cards): ${best.back.map((c: Card) => `${c.r===14?'A':c.r===13?'K':c.r===12?'Q':c.r===11?'J':c.r===10?'T':c.r}${c.s}`).join(' ')}
- Middle (5 cards): ${best.middle.map((c: Card) => `${c.r===14?'A':c.r===13?'K':c.r===12?'Q':c.r===11?'J':c.r===10?'T':c.r}${c.s}`).join(' ')}
- Front (3 cards): ${best.front.map((c: Card) => `${c.r===14?'A':c.r===13?'K':c.r===12?'Q':c.r===11?'J':c.r===10?'T':c.r}${c.s}`).join(' ')}

Keep it concise and educational for a player learning the game.`;

          const result = await model.generateContent(prompt);
          explanation = result.response.text();
        }
      } catch (err) {
        logger.error({ err }, "Gemini explanation failed");
        explanation = "AI explanation temporarily unavailable.";
      }
    }

    let ev: any = undefined;
    if (includeEV) {
      try {
        const suits: Array<'C'|'D'|'H'|'S'> = ['C', 'D', 'H', 'S'];
        const ranks = [2,3,4,5,6,7,8,9,10,11,12,13,14];
        const deck: Card[] = [];
        for (const r of ranks) {
          for (const s of suits) {
            deck.push({ r: r as any, s });
          }
        }

        const myCards = [...best.back, ...best.middle, ...best.front];
        const oppSamples: Card[][] = [];
        for (let i = 0; i < evSamples; i++) {
          const available = deck.filter(c =>
            !myCards.some(mc => mc.r === c.r && mc.s === c.s)
          );
          const opp: Card[] = [];
          const deckCopy = [...available];
          for (let j = 0; j < 13; j++) {
            const idx = Math.floor(Math.random() * deckCopy.length);
            opp.push(deckCopy.splice(idx, 1)[0]);
          }
          oppSamples.push(opp);
        }

        ev = estimateEV(best, ClosedFaceBaseline, oppSamples, deck);
      } catch (err) {
        logger.error({ err }, "EV estimation failed");
      }
    }

    res.json({
      count: arrangements.length,
      best,
      legal,
      explanation,
      ev
    });
  } catch (err) {
    logger.error({ err }, "Analysis failed");
    return res.status(500).json({ error: 'INTERNAL_ERROR', message: 'Analysis pipeline failed' });
  }
});

analyzeRouter.post('/score', validate(ScoreSchema), (req, res) => {
  try {
    const { mine, opp } = (req as any).validated.body;
    const result = scoreHeadsUp(mine, opp, ClosedFaceBaseline);
    res.json(result);
  } catch (err) {
    logger.error({ err }, "Scoring failed");
    return res.status(500).json({ error: 'INTERNAL_ERROR', message: 'Scoring failed' });
  }
});
