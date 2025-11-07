/**
 * Next.js API Route: GET /api/health
 * Health check endpoint for service monitoring
 */

import type { NextApiRequest, NextApiResponse } from 'next';
import { getHealth, HealthResponse } from '../api/bsx_rest_api';

export default function handler(
  req: NextApiRequest,
  res: NextApiResponse<HealthResponse>
) {
  if (req.method !== 'GET') {
    return res.status(405).json({
      status: 'unhealthy',
      services: {
        gameSimulator: false,
        opponentAnalyzer: false,
        learningSystem: false,
      },
      timestamp: new Date().toISOString(),
      version: '2.0.0',
    });
  }

  try {
    const response = getHealth();
    const statusCode = response.status === 'healthy' ? 200 : 503;
    res.status(statusCode).json(response);
  } catch (error) {
    console.error('Error checking health:', error);
    res.status(503).json({
      status: 'unhealthy',
      services: {
        gameSimulator: false,
        opponentAnalyzer: false,
        learningSystem: false,
      },
      timestamp: new Date().toISOString(),
      version: '2.0.0',
    });
  }
}
