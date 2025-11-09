/**
 * Cloud Run handler for BSX Coach API
 * 
 * Handles /api/v1/simulate requests with EV-based arrangement ranking.
 * Uses Google AI Studio (Gemini) for advisor rationale.
 * 
 * SOP v25.1 compliant
 * Framework: NNP, F2S2, H0M
 */

import express, { Request, Response } from 'express';
import { rankByEV, RankByEVOptions } from 'bsx-engine';
import { getAdvisorRationale } from './advisor-router';

const app = express();

// Middleware
app.use(express.json());

// Health check endpoint
app.get('/health', (_req: Request, res: Response) => {
  res.json({
    status: 'ok',
    engine_version: 'bsx-0.2.0',
    timestamp: new Date().toISOString()
  });
});

// Main simulation endpoint
app.post('/api/v1/simulate', async (req: Request, res: Response) => {
  const t0 = Date.now();

  try {
    const {
      cards,
      sims = 8000,
      opponents = 1,
      rules_version = 'v1',
      opponentArchetype = 'GTO'
    } = req.body || {};

    // Validate input
    if (!Array.isArray(cards) || cards.length !== 13) {
      return res.status(400).json({
        error: 'Invalid hand',
        message: 'Must provide exactly 13 cards as an array'
      });
    }

    if (typeof sims !== 'number' || sims < 1000 || sims > 50000) {
      return res.status(400).json({
        error: 'Invalid sims parameter',
        message: 'sims must be between 1000 and 50000'
      });
    }

    if (!['GTO', 'Conservative', 'RoyaltyChaser'].includes(opponentArchetype)) {
      return res.status(400).json({
        error: 'Invalid opponentArchetype',
        message: 'Must be one of: GTO, Conservative, RoyaltyChaser'
      });
    }

    // Rank arrangements by EV
    const options: RankByEVOptions = {
      k: 5,
      sims,
      rulesVersion: rules_version,
      opponentArchetype: opponentArchetype as 'GTO' | 'Conservative' | 'RoyaltyChaser',
      opponents
    };

    const topK = rankByEV(cards, options);

    if (topK.length === 0) {
      return res.status(400).json({
        error: 'No valid arrangements found',
        message: 'All candidate arrangements resulted in fouls'
      });
    }

    const best = topK[0];
    
    // Get advisor rationale (if requested)
    let advisor = null;
    if (best && req.body.includeAdvisor !== false) {
      try {
        advisor = await getAdvisorRationale(
          {
            frontHand: best.frontHand,
            midHand: best.midHand,
            backHand: best.backHand
          },
          best.ev,
          { opponentArchetype, mode: req.body.mode || 'balanced' }
        );
      } catch (error: any) {
        console.error('Advisor error:', error);
        // Continue without advisor if it fails
      }
    }
    
    const t1 = Date.now();

    // Response
    res.json({
      topK,
      stats: best?.ev ?? null,
      advisor,
      meta: {
        engine_version: 'bsx-0.2.0',
        rules_version,
        latency_ms: t1 - t0,
        sims_actual: sims,
        opponents_actual: opponents,
        opponent_archetype: opponentArchetype
      }
    });

  } catch (error: any) {
    const t1 = Date.now();
    console.error('Simulation error:', error);
    
    res.status(500).json({
      error: 'Internal server error',
      message: error?.message ?? String(error),
      meta: {
        engine_version: 'bsx-0.2.0',
        latency_ms: t1 - t0
      }
    });
  }
});

// Error handling middleware
app.use((err: Error, _req: Request, res: Response, _next: express.NextFunction) => {
  console.error('Unhandled error:', err);
  res.status(500).json({
    error: 'Internal server error',
    message: err.message
  });
});

export default app;

