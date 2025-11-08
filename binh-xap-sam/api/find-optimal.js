#!/usr/bin/env node
/**
 * BSX Find Optimal Arrangement - Vercel Serverless Function
 *
 * Purpose: Serverless API endpoint for BSX solver
 * Runtime: Vercel Edge/Node.js serverless
 * Authority: Standard Operating Procedure v24.1
 */

import { findOptimalArrangement } from './lib/services/arrangementOptimizer.js';
import { rateLimitMiddleware } from './middleware/rateLimit.js';
import { startRequestTracking, endRequestTracking } from './middleware/telemetry.js';

export default async function handler(req, res) {
  // Start telemetry tracking
  const tracking = startRequestTracking(req);

  // Enable CORS
  res.setHeader('Access-Control-Allow-Credentials', true);
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET,OPTIONS,PATCH,DELETE,POST,PUT');
  res.setHeader(
    'Access-Control-Allow-Headers',
    'X-CSRF-Token, X-Requested-With, Accept, Accept-Version, Content-Length, Content-MD5, Content-Type, Date, X-Api-Version'
  );

  // Handle OPTIONS preflight
  if (req.method === 'OPTIONS') {
    endRequestTracking(tracking, res, 200);
    res.status(200).end();
    return;
  }

  // Apply rate limiting (async with Vercel KV)
  const rateLimitResult = await rateLimitMiddleware(req, res);
  if (!rateLimitResult.allowed) {
    endRequestTracking(tracking, res, 429);
    return; // Response already sent by rate limiter
  }

  // Only allow POST
  if (req.method !== 'POST') {
    endRequestTracking(tracking, res, 405);
    return res.status(405).json({
      error: 'Method not allowed',
      message: 'Only POST requests are accepted'
    });
  }

  try {
    const { cards } = req.body;

    // Validation
    if (!cards || !Array.isArray(cards)) {
      endRequestTracking(tracking, res, 400);
      return res.status(400).json({
        error: 'Invalid request',
        message: 'Request body must contain a "cards" array'
      });
    }

    if (cards.length !== 13) {
      endRequestTracking(tracking, res, 400);
      return res.status(400).json({
        error: 'Invalid card count',
        message: `Expected 13 cards, received ${cards.length}`
      });
    }

    // Validate card format
    for (const card of cards) {
      if (!card.rank || !card.suit) {
        endRequestTracking(tracking, res, 400);
        return res.status(400).json({
          error: 'Invalid card format',
          message: 'Each card must have "rank" and "suit" properties'
        });
      }
    }

    // Call BSX solver
    const startTime = performance.now();
    const arrangement = findOptimalArrangement(cards);
    const endTime = performance.now();
    const executionTime = Math.round(endTime - startTime);

    // Return result
    endRequestTracking(tracking, res, 200);
    return res.status(200).json({
      success: true,
      arrangement: {
        frontHand: arrangement.frontHand,
        middleHand: arrangement.middleHand,
        bottomHand: arrangement.bottomHand,
        score: arrangement.score,
        confidence: arrangement.confidence,
        reasoning: arrangement.reasoning
      },
      performance: {
        executionTimeMs: executionTime,
        timestamp: new Date().toISOString()
      }
    });

  } catch (error) {
    console.error('Error processing BSX request:', error);
    endRequestTracking(tracking, res, 500);
    return res.status(500).json({
      error: 'Internal server error',
      message: error.message,
      timestamp: new Date().toISOString()
    });
  }
}
