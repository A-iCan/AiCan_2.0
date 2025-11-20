import type { VercelRequest, VercelResponse } from '@vercel/node';
import { z } from 'zod';
import { scoreHeadsUp } from '@bxz/engine/score';
import { loadProfile } from '@bxz/engine/config';
import { Arrangement } from '@bxz/engine/types';

const ScoreSchema = z.object({
  mine: z.object({
    back: z.array(z.any()).length(5),
    middle: z.array(z.any()).length(5),
    front: z.array(z.any()).length(3)
  }),
  opp: z.object({
    back: z.array(z.any()).length(5),
    middle: z.array(z.any()).length(5),
    front: z.array(z.any()).length(3)
  }),
  profile: z.string().optional()
});

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'METHOD_NOT_ALLOWED', message: 'Only POST requests allowed' });
  }

  try {
    const validated = ScoreSchema.parse(req.body);
    const { mine, opp, profile } = validated;

    const rules = loadProfile(profile);
    const result = scoreHeadsUp(mine as Arrangement, opp as Arrangement, rules);

    return res.status(200).json(result);
  } catch (err) {
    if (err instanceof z.ZodError) {
      return res.status(400).json({ error: 'VALIDATION_ERROR', details: err.errors });
    }

    console.error('Error in /api/bsx/score:', err);
    const errorMessage = err instanceof Error ? err.message : String(err || 'Unknown error');
    return res.status(500).json({ error: 'INTERNAL_ERROR', message: errorMessage });
  }
}
