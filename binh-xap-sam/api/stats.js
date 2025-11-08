/**
 * BSX API Statistics Endpoint
 *
 * Purpose: Provide real-time statistics on API usage, performance, and rate limiting
 * Access: Public (for monitoring and transparency)
 *
 * Authority: Standard Operating Procedure v24.1
 */

import { getTelemetrySummary } from './middleware/telemetry.js';
import { getRateLimitStats } from './middleware/rateLimit.js';

export default async function handler(req, res) {
  // Enable CORS
  res.setHeader('Access-Control-Allow-Credentials', true);
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET,OPTIONS');
  res.setHeader(
    'Access-Control-Allow-Headers',
    'X-CSRF-Token, X-Requested-With, Accept, Accept-Version, Content-Length, Content-MD5, Content-Type, Date, X-Api-Version'
  );

  // Handle OPTIONS preflight
  if (req.method === 'OPTIONS') {
    res.status(200).end();
    return;
  }

  // Only allow GET
  if (req.method !== 'GET') {
    return res.status(405).json({
      error: 'Method not allowed',
      message: 'Only GET requests are accepted'
    });
  }

  try {
    // Get telemetry and rate limit statistics (async with Vercel KV)
    const telemetry = getTelemetrySummary();
    const rateLimit = await getRateLimitStats();

    // Return combined statistics
    return res.status(200).json({
      success: true,
      service: 'bsx-api',
      version: '1.0.0',
      telemetry,
      rateLimit,
      rateLimitConfig: {
        windowSizeSeconds: 60,
        maxRequestsPerWindow: 10,
        note: 'Rate limits are per IP address. Upgrade plans coming soon.'
      },
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    console.error('Error retrieving stats:', error);
    return res.status(500).json({
      error: 'Internal server error',
      message: error.message,
      timestamp: new Date().toISOString()
    });
  }
}
