/**
 * Next.js API Route: POST /api/game/simulate
 * Simulate multiple games and return statistics
 */

import type { NextApiRequest, NextApiResponse } from 'next';
import { simulateGames, PlaySimulationRequest, PlaySimulationResponse } from '../../../api/bsx_rest_api';

export default async function handler(
  req: NextApiRequest,
  res: NextApiResponse<PlaySimulationResponse | { error: string }>
) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  try {
    const request: PlaySimulationRequest = req.body;

    if (!request.playerFront || !request.playerMiddle || !request.playerBottom) {
      return res.status(400).json({ error: 'Missing player hand data' });
    }

    const response = await simulateGames(request);
    res.status(200).json(response);
  } catch (error) {
    console.error('Error simulating games:', error);
    res.status(500).json({ error: `Failed to simulate games: ${error}` });
  }
}
