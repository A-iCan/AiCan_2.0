/**
 * TASK 2: Patterns API (Skeleton)
 * Correlation: s23-patterns-api-20251029
 * Owner: CU
 * Status: In Progress
 *
 * Endpoint: POST /api/storybook-patterns
 * Purpose: Store DOM patterns for a Gemini storybook URL
 */

import { NextApiRequest, NextApiResponse } from 'next';
import { kv } from '@vercel/kv';
import crypto from 'crypto';

export interface StorybookPatterns {
  url: string;
  patterns: {
    text_selectors: string[];
    image_selectors: string[];
    audio_selectors: string[];
    page_separator: string;
  };
  timestamp: string;
  version: string;
}

export default async function handler(
  req: NextApiRequest,
  res: NextApiResponse
) {
  if (req.method === 'POST') {
    const { url, patterns } = req.body;

    // Validation
    if (!url || typeof url !== 'string') {
      return res.status(400).json({ error: 'Invalid URL' });
    }
    if (!patterns || typeof patterns !== 'object') {
      return res.status(400).json({ error: 'Invalid patterns object' });
    }

    try {
      // Hash URL for consistent key
      const urlHash = crypto.createHash('sha256').update(url).digest('hex').substring(0, 16);
      
      // Store patterns in Vercel KV
      const storedPatterns: StorybookPatterns = {
        url,
        patterns,
        timestamp: new Date().toISOString(),
        version: '2'
      };
      
      // Store with 30-day expiration
      await kv.set(`patterns:${urlHash}`, JSON.stringify(storedPatterns), { ex: 86400 * 30 });
      
      // Also add to index for retrieval
      await kv.sadd('patterns:index', urlHash);

      res.status(200).json({
        ok: true,
        id: `pattern_${urlHash}`,
        stored_at: storedPatterns.timestamp,
        expires_at: new Date(Date.now() + 30 * 86400000).toISOString()
      });
    } catch (error) {
      console.error('Pattern store error:', error);
      res.status(500).json({ error: 'Failed to store patterns' });
    }
  } else {
    res.status(405).json({ error: 'Method not allowed' });
  }
}
