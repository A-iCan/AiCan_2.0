/**
 * Next.js API Route: GET /api/game/opponent?id=opponentId
 * Get opponent profile and statistics
 */

import type { NextApiRequest, NextApiResponse } from 'next';
import { getOpponentProfile, GetOpponentResponse } from '../../../api/bsx_rest_api';

export default function handler(
  req: NextApiRequest,
  res: NextApiResponse<GetOpponentResponse | { error: string }>
) {
  if (req.method !== 'GET') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  try {
    const { id } = req.query;

    if (!id || typeof id !== 'string') {
      return res.status(400).json({ error: 'Missing or invalid opponentId' });
    }

    const response = getOpponentProfile(id);
    res.status(200).json(response);
  } catch (error) {
    console.error('Error getting opponent profile:', error);
    res.status(404).json({ error: `Opponent not found: ${error}` });
  }
}
