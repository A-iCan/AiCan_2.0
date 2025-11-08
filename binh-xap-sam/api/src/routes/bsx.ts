import express from 'express';
import { z } from 'zod';
import { ArrangementOptimizer } from '../../../src/services/arrangementOptimizer';

const toCardArray = (hand: unknown) => {
  if (Array.isArray(hand)) {
    return hand;
  }
  if (hand && typeof hand === 'object' && 'cards' in (hand as Record<string, unknown>)) {
    const cards = (hand as { cards?: unknown }).cards;
    return Array.isArray(cards) ? cards : [];
  }
  return [];
};

const router = express.Router();

// Request schemas
const AnalyzeRequestSchema = z.object({
  cards: z.array(z.string()).length(13),
  ruleset: z.enum(['standard']).default('standard'),
});

const SuggestRequestSchema = AnalyzeRequestSchema.extend({
  top_n: z.number().int().min(1).max(10).default(5),
});

const SimulateRequestSchema = AnalyzeRequestSchema.extend({
  rollouts: z.number().int().min(100).max(10000).default(1000),
  players: z.number().int().min(2).max(4).default(4),
});

// POST /v1/bsx/analyze
router.post('/analyze', async (req, res) => {
  try {
    const body = AnalyzeRequestSchema.parse(req.body);

    // Convert card strings to Card objects
    const cards = body.cards.map(cardStr => {
      const rank = cardStr[0];
      const suit = cardStr[1];
      return { rank, suit } as any;
    });

    // Find optimal arrangement using ArrangementOptimizer
    const optimizer = new ArrangementOptimizer();
    const result = await optimizer.optimize(cards);

    // Check if arrangement is valid (foul check)
    // Foul probability is calculated by the optimizer
    if (result.foulProbability > 0.5) {
      return res.status(400).json({
        error: 'Foul arrangement detected',
        foul: true,
        reason: 'Back hand must be stronger than middle hand, which must be stronger than front hand',
      });
    }

    // Calculate royalties (placeholder - implement based on rules)
    const royalties = {
      front: 0,
      middle: 0,
      back: 0,
    };

    // Calculate expected value (use EV from optimizer)
    const evUnits = result.ev || 0;

    // Generate explanations
    const frontHand = toCardArray(result.arrangement.front);
    const middleHand = toCardArray(result.arrangement.middle);
    const backHand = toCardArray(result.arrangement.back);

    const explanations = [
      `Optimal arrangement found with EV ${evUnits.toFixed(2)} units`,
      `Front hand: ${frontHand.length} cards`,
      `Middle hand: ${middleHand.length} cards`,
      `Back hand: ${backHand.length} cards`,
      `Scoop probability: ${(result.scoopProbability * 100).toFixed(1)}%`,
      `Foul probability: ${(result.foulProbability * 100).toFixed(1)}%`,
    ];

    res.json({
      best_set: {
        front: frontHand.map((c: any) => `${c.rank}${c.suit}`),
        middle: middleHand.map((c: any) => `${c.rank}${c.suit}`),
        back: backHand.map((c: any) => `${c.rank}${c.suit}`),
      },
      ev_units: evUnits,
      royalties,
      foul: false,
      explanations,
    });
  } catch (error) {
    if (error instanceof z.ZodError) {
      return res.status(400).json({
        error: 'Invalid request',
        details: error.issues,
      });
    }

    console.error('Error in /analyze:', error);
    res.status(500).json({
      error: 'Internal server error',
    });
  }
});

// POST /v1/bsx/suggest
router.post('/suggest', async (req, res) => {
  try {
    const body = SuggestRequestSchema.parse(req.body);

    // Convert card strings to Card objects
    const cards = body.cards.map(cardStr => {
      const rank = cardStr[0];
      const suit = cardStr[1];
      return { rank, suit } as any;
    });

    // Find optimal arrangement using ArrangementOptimizer
    const optimizer = new ArrangementOptimizer();
    const result = await optimizer.optimize(cards);

    // Check if arrangement is valid (foul check)
    if (result.foulProbability > 0.5) {
      return res.status(400).json({
        error: 'Foul arrangement detected',
        foul: true,
      });
    }

    // TODO: Implement top-N generation (task bsx-api-003)
    // For now, return the optimal arrangement
    const frontHand = toCardArray(result.arrangement.front);
    const middleHand = toCardArray(result.arrangement.middle);
    const backHand = toCardArray(result.arrangement.back);

    const topN = [{
      arrangement: {
        front: frontHand.map((c: any) => `${c.rank}${c.suit}`),
        middle: middleHand.map((c: any) => `${c.rank}${c.suit}`),
        back: backHand.map((c: any) => `${c.rank}${c.suit}`),
      },
      ev_delta: result.ev,
      explanation: `Optimal arrangement with EV ${result.ev.toFixed(2)} units`,
    }];

    res.json({
      top_n: topN.slice(0, body.top_n),
    });
  } catch (error) {
    if (error instanceof z.ZodError) {
      return res.status(400).json({
        error: 'Invalid request',
        details: error.issues,
      });
    }

    console.error('Error in /suggest:', error);
    res.status(500).json({
      error: 'Internal server error',
    });
  }
});

// POST /v1/bsx/simulate
router.post('/simulate', async (req, res) => {
  try {
    const body = SimulateRequestSchema.parse(req.body);
    
    // Generate job ID
    const jobId = `bsx-sim-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
    
    // TODO: Create job record (task bsx-api-004)
    // TODO: Dispatch repository_dispatch: langgraph-execute (task bsx-api-004)
    
    res.json({
      job_id: jobId,
      status: 'queued',
      message: 'Simulation job queued. Check Team Bus for progress updates.',
    });
  } catch (error) {
    if (error instanceof z.ZodError) {
      return res.status(400).json({
        error: 'Invalid request',
        details: error.issues,
      });
    }
    
    console.error('Error in /simulate:', error);
    res.status(500).json({
      error: 'Internal server error',
    });
  }
});

export default router;

