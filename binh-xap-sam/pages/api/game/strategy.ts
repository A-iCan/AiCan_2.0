/**
 * Next.js API Route: POST /api/game/strategy
 * Get strategy and recommendations for an opponent archetype
 */

import type { NextApiRequest, NextApiResponse } from 'next';
import { getStrategy, GetStrategyRequest, GetStrategyResponse } from '../../../api/bsx_rest_api';

export default function handler(
  req: NextApiRequest,
  res: NextApiResponse<GetStrategyResponse | { error: string }>
) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  try {
    const request: GetStrategyRequest = req.body;

    if (!request.archetype) {
      return res.status(400).json({ error: 'Missing archetype' });
    }

    const response = getStrategy(request);
    res.status(200).json(response);
  } catch (error) {
    console.error('Error getting strategy:', error);
    res.status(500).json({ error: `Failed to get strategy: ${error}` });
  }
}
