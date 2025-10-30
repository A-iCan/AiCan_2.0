/**
 * TASK 2: Get Patterns API (Skeleton)
 * Correlation: s23-patterns-api-20251029
 * Owner: CU
 * Status: In Progress
 *
 * Endpoint: GET /api/get-patterns?url=...
 * Purpose: Retrieve stored DOM patterns for a Gemini storybook URL
 */

import { NextApiRequest, NextApiResponse } from 'next';
import { kv } from '@vercel/kv';
import crypto from 'crypto';

export default async function handler(
  req: NextApiRequest,
  res: NextApiResponse
) {
  if (req.method === 'GET') {
    const { url } = req.query;

    // Validation
    if (!url || typeof url !== 'string') {
      return res.status(400).json({ error: 'URL parameter required' });
    }

    try {
      // Hash URL for consistent key
      const urlHash = crypto.createHash('sha256').update(url).digest('hex').substring(0, 16);
      
      // Query from Vercel KV
      const patternData = await kv.get(`patterns:${urlHash}`);
      
      if (patternData) {
        const pattern = typeof patternData === 'string' ? JSON.parse(patternData) : patternData;
        res.status(200).json({
          found: true,
          patterns: pattern.patterns,
          url: pattern.url,
          timestamp: pattern.timestamp,
          version: pattern.version || '2'
        });
      } else {
        res.status(200).json({
          found: false,
          patterns: null,
          version: '2',
          message: 'No patterns stored yet for this URL'
        });
      }
    } catch (error) {
      console.error('Pattern retrieve error:', error);
      res.status(500).json({ error: 'Failed to retrieve patterns' });
    }
  } else {
    res.status(405).json({ error: 'Method not allowed' });
  }
}
