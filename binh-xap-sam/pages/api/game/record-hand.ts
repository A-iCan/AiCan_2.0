/**
 * Next.js API Route: POST /api/game/record-hand
 * Record a single hand result and update opponent profile
 */

import type { NextApiRequest, NextApiResponse } from 'next';
import { recordHand, RecordHandRequest, RecordHandResponse } from '../../../api/bsx_rest_api';

export default async function handler(
  req: NextApiRequest,
  res: NextApiResponse<RecordHandResponse | { error: string }>
) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  try {
    const request: RecordHandRequest = req.body;

    // Validate required fields
    if (!request.opponentId) {
      return res.status(400).json({ error: 'Missing opponentId' });
    }

    if (!request.playerFront || !request.playerMiddle || !request.playerBottom) {
      return res.status(400).json({ error: 'Missing player hand data' });
    }

    if (!request.opponentFront || !request.opponentMiddle || !request.opponentBottom) {
      return res.status(400).json({ error: 'Missing opponent hand data' });
    }

    const response = await recordHand(request);
    res.status(200).json(response);
  } catch (error) {
    console.error('Error recording hand:', error);
    res.status(500).json({ error: `Failed to record hand: ${error}` });
  }
}
