import type { VercelRequest, VercelResponse } from '@vercel/node';
import { z } from 'zod';
import { parse13 } from '@bxz/engine/cards';
import { ArrangementOptimizer } from '@bxz/engine/enumerate';

const AnalyzeSchema = z.object({
  cards: z.array(z.string().regex(/^[2-9TJQKA][CDHS]$/i)).length(13),
  beam: z.object({
    backTopK: z.number().int().positive().optional(),
    middleTopK: z.number().int().positive().optional()
  }).optional()
});

export default async function handler(req: VercelRequest, res: VercelResponse) {
  // Only allow POST requests
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'METHOD_NOT_ALLOWED', message: 'Only POST requests allowed' });
  }

  try {
    const validated = AnalyzeSchema.parse(req.body);
    const { cards, beam } = validated;

    const parsed = parse13(cards);
    const optimizer = new ArrangementOptimizer();
    const result = optimizer.findBest(parsed, beam ?? { backTopK: 80, middleTopK: 80 });

    if (!result) {
      return res.status(400).json({ error: 'NO_LEGAL_ARRANGEMENTS', message: 'No legal arrangements found for this hand' });
    }

    return res.status(200).json(result);
  } catch (err) {
    if (err instanceof z.ZodError) {
      return res.status(400).json({ error: 'VALIDATION_ERROR', details: err.errors });
    }

    console.error('Error in /api/bsx/analyze:', err);
    const errorMessage = err instanceof Error ? err.message : String(err || 'Unknown error');
    return res.status(500).json({ error: 'INTERNAL_ERROR', message: errorMessage });
  }
}
