import express from 'express';
import { z } from 'zod';
import { findOptimalArrangement } from '../../../src/services/arrangementOptimizer';
import { validateArrangement } from '../../../src/services/chinesePokerRules';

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
    
    // Find optimal arrangement
    const optimalArrangement = findOptimalArrangement(cards);
    
    // Validate arrangement (foul check)
    const isValid = validateArrangement(
      optimalArrangement.frontHand,
      optimalArrangement.middleHand,
      optimalArrangement.bottomHand
    );
    
    if (!isValid) {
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
    
    // Calculate expected value (placeholder - implement based on rules)
    const evUnits = optimalArrangement.score || 0;
    
    // Generate explanations (placeholder - implement explainer layer)
    const explanations = [
      `Optimal arrangement found with score ${optimalArrangement.score}`,
      `Front hand: ${optimalArrangement.frontHand.length} cards`,
      `Middle hand: ${optimalArrangement.middleHand.length} cards`,
      `Back hand: ${optimalArrangement.bottomHand.length} cards`,
    ];
    
    res.json({
      best_set: {
        front: optimalArrangement.frontHand.map(c => `${c.rank}${c.suit}`),
        middle: optimalArrangement.middleHand.map(c => `${c.rank}${c.suit}`),
        back: optimalArrangement.bottomHand.map(c => `${c.rank}${c.suit}`),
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
        details: error.errors,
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
    
    // Find optimal arrangement (top-1 for now)
    const optimalArrangement = findOptimalArrangement(cards);
    
    // Validate arrangement
    const isValid = validateArrangement(
      optimalArrangement.frontHand,
      optimalArrangement.middleHand,
      optimalArrangement.bottomHand
    );
    
    if (!isValid) {
      return res.status(400).json({
        error: 'Foul arrangement detected',
        foul: true,
      });
    }
    
    // TODO: Implement top-N generation (task bsx-api-003)
    const topN = [{
      arrangement: {
        front: optimalArrangement.frontHand.map(c => `${c.rank}${c.suit}`),
        middle: optimalArrangement.middleHand.map(c => `${c.rank}${c.suit}`),
        back: optimalArrangement.bottomHand.map(c => `${c.rank}${c.suit}`),
      },
      ev_delta: 0,
      explanation: 'Optimal arrangement',
    }];
    
    res.json({
      top_n: topN.slice(0, body.top_n),
    });
  } catch (error) {
    if (error instanceof z.ZodError) {
      return res.status(400).json({
        error: 'Invalid request',
        details: error.errors,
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
        details: error.errors,
      });
    }
    
    console.error('Error in /simulate:', error);
    res.status(500).json({
      error: 'Internal server error',
    });
  }
});

export default router;

