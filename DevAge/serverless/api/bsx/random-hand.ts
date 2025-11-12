import type { VercelRequest, VercelResponse } from '@vercel/node';
import { generateRandomHand } from '@bxz/engine/cards';

export default async function handler(req: VercelRequest, res: VercelResponse) {
  try {
    const hand = generateRandomHand();

    return res.status(200).json({
      cards: hand,
      count: hand.length
    });
  } catch (err) {
    console.error('Error in /api/bsx/random-hand:', err);
    const errorMessage = err instanceof Error ? err.message : String(err || 'Unknown error');
    return res.status(500).json({
      error: 'RANDOM_HAND_GENERATION_FAILED',
      message: errorMessage
    });
  }
}
