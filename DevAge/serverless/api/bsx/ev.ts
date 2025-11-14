import type { VercelRequest, VercelResponse } from '@vercel/node';
import { z } from 'zod';
import { estimateEV } from '@bxz/engine/ev';
import { loadProfile } from '@bxz/engine/config';
import { Arrangement, Card } from '@bxz/engine/types';

const EVSchema = z.object({
  mine: z.object({
    back: z.array(z.any()).length(5),
    middle: z.array(z.any()).length(5),
    front: z.array(z.any()).length(3)
  }),
  samples: z.number().int().positive().max(10000).optional(),
  profile: z.string().optional()
});

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'METHOD_NOT_ALLOWED', message: 'Only POST requests allowed' });
  }

  try {
    const validated = EVSchema.parse(req.body);
    const { mine, samples = 1000, profile } = validated;

    const rules = loadProfile(profile);

    // Generate full deck
    const suits: Array<'C'|'D'|'H'|'S'> = ['C', 'D', 'H', 'S'];
    const ranks: number[] = [2,3,4,5,6,7,8,9,10,11,12,13,14];
    const all52: Card[] = [];
    for (const r of ranks) {
      for (const s of suits) {
        all52.push({ r: r as any, s });
      }
    }

    // Get my cards
    const myCards: Card[] = [...mine.back, ...mine.middle, ...mine.front];

    // Pre-calculate deck minus mine
    const deckMinusMine = all52.filter(c => {
      return !myCards.some(mc => mc.r === c.r && mc.s === c.s);
    });

    // Generate random opponent samples
    const oppSamples: Card[][] = [];
    for (let i = 0; i < samples; i++) {
      const deck = [...deckMinusMine];
      const opp13: Card[] = [];
      for (let j = 0; j < 13; j++) {
        const idx = Math.floor(Math.random() * deck.length);
        opp13.push(deck.splice(idx, 1)[0]);
      }
      oppSamples.push(opp13);
    }

    const evResult = estimateEV(mine as Arrangement, rules, oppSamples, all52);
    return res.status(200).json(evResult);
  } catch (err) {
    if (err instanceof z.ZodError) {
      return res.status(400).json({ error: 'VALIDATION_ERROR', details: err.errors });
    }

    console.error('Error in /api/bsx/ev:', err);
    const errorMessage = err instanceof Error ? err.message : String(err || 'Unknown error');
    return res.status(500).json({ error: 'INTERNAL_ERROR', message: errorMessage });
  }
}
