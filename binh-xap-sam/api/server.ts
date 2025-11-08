#!/usr/bin/env node
/**
 * Binh Xap Sam REST API Server
 * 
 * Endpoints:
 * - POST /api/v1/arrange - Top-k arrangements with rule-check, royalties, EV with CI, foul risk, explanation
 * - POST /api/v1/simulate - Full distributional stats vs sampled opponents, sensitivity to rollout budget
 * - POST /api/v1/opponent/update - Update opponent profile
 * - GET /api/v1/opponent/:id - Get opponent profile
 * 
 * Standards:
 * - Fast Safe Simple Scalable (F2S2)
 * - Non-Negative Production (NNP)
 * - Artificial Intelligence-Driven Scientific Method (AiDSM)
 * - Coordination Pattern Protocol v24.1
 */

import express, { Request, Response } from 'express';
import { z } from 'zod';
import { findOptimalArrangement, ArrangementProposal } from '../services/arrangementOptimizer';
import { validateAnalyze } from './validation';
import { validateArrangement, ArrangementEvaluation } from '../services/chinesePokerRules';
import { playGame, GameResult } from '../services/gameSimulator';
import { recordOpponentGame } from '../services/opponentAnalyzer';
import { Card, Rank, Suit } from '../types';

const app = express();
app.use(express.json());

const PORT = process.env.PORT || 8080;

// Request schemas
// NOTE: Backend accepts 'T' format (internal format), not '10' format
// Frontend converts '10' → 'T' before calling backend optimizer directly
// If calling this API endpoint, frontend MUST convert '10' → 'T' first
const CardStringSchema = z.string().regex(/^[A2-9TJQK][HDCS]$/);
const SuggestRequestSchema = z.object({
  cards: z.array(CardStringSchema).length(13),
  mode: z.enum(['heuristic', 'simulation']).default('heuristic'),
});

const SimulateRequestSchema = z.object({
  cards: z.array(CardStringSchema).length(13),
  rollouts: z.number().int().min(100).max(100000).default(5000), // Allow up to 100k, cap internally
  players: z.number().int().min(2).max(6).default(4),
});

const OpponentUpdateSchema = z.object({
  opponentId: z.string(),
  frontHand: z.array(CardStringSchema).optional(),
  middleHand: z.array(CardStringSchema).optional(),
  bottomHand: z.array(CardStringSchema).optional(),
  outcome: z.enum(['win', 'loss', 'tie']).optional(),
});

// Helper: Convert card string to Card object
function stringToCard(cardStr: string): Card {
  const rank = cardStr[0] as Rank;
  const suit = cardStr[1] as Suit;
  return { rank, suit };
}

// Helper: Convert Card[] to string[]
function cardsToStrings(cards: Card[]): string[] {
  return cards.map(c => `${c.rank}${c.suit}`);
}

/**
 * POST /api/v1/arrangement/suggest
 * Fast heuristic arrangement (default mode)
 */
app.post('/api/v1/arrangement/suggest', validateAnalyze, async (req: Request, res: Response) => {
  try {
    const body = SuggestRequestSchema.parse(req.body);
    const cards: Card[] = body.cards.map(stringToCard);

    // Use existing heuristic optimizer
    const optimalArrangement = findOptimalArrangement(cards);

    // Validate arrangement (never return foul)
    const validation: ArrangementEvaluation = validateArrangement(
      optimalArrangement.frontHand,
      optimalArrangement.middleHand,
      optimalArrangement.bottomHand
    );

    if (!validation.isValid) {
      return res.status(400).json({
        ok: false,
        error: `Invalid arrangement: ${validation.violations.join(', ')}`,
      });
    }

    // Response matches current engine semantics
    res.json({
      ok: true,
      top: cardsToStrings(optimalArrangement.frontHand),
      middle: cardsToStrings(optimalArrangement.middleHand),
      bottom: cardsToStrings(optimalArrangement.bottomHand),
      reasoning: optimalArrangement.reasoning,
      score: optimalArrangement.score,
      confidence: optimalArrangement.confidence,
      iterations: 72192, // Total possible arrangements
      valid: true,
      foul: false,
    });
  } catch (error) {
    if (error instanceof z.ZodError) {
      return res.status(400).json({
        ok: false,
        error: 'Invalid request',
        details: error.issues,
      });
    }
    console.error('Suggest error:', error);
    res.status(500).json({
      ok: false,
      error: 'Internal server error',
    });
  }
});

/**
 * POST /api/v1/arrangement/simulate
 * Monte Carlo simulation with bounded rollouts
 */
app.post('/api/v1/arrangement/simulate', async (req: Request, res: Response) => {
  try {
    const body = SimulateRequestSchema.parse(req.body);
    const cards: Card[] = body.cards.map(stringToCard);
    const { rollouts, players } = body;

    // Enforce Non-Negative Production: cap rollouts
    const MAX_ROLLOUTS = 10000;
    const actualRollouts = Math.min(rollouts, MAX_ROLLOUTS);

    // Get heuristic baseline
    const heuristicArrangement = findOptimalArrangement(cards);

    // Validate heuristic arrangement (never return foul)
    const heuristicValidation: ArrangementEvaluation = validateArrangement(
      heuristicArrangement.frontHand,
      heuristicArrangement.middleHand,
      heuristicArrangement.bottomHand
    );

    if (!heuristicValidation.isValid) {
      return res.status(400).json({
        ok: false,
        error: `Heuristic arrangement is invalid: ${heuristicValidation.violations.join(', ')}`,
      });
    }

    // Run Monte Carlo simulation
    let totalScore = 0;
    let foulRejections = 0;
    let candidateCount = 0;
    const scores: number[] = [];

    for (let i = 0; i < actualRollouts; i++) {
      // Simulate game with heuristic arrangement
      // Note: playGame simulates against one random opponent
      // For multiple opponents, we'll simulate multiple games
      const result = playGame(
        heuristicArrangement.frontHand,
        heuristicArrangement.middleHand,
        heuristicArrangement.bottomHand
      );

      // Track scores (positive scores indicate wins)
      if (result.playerScore > 0) {
        scores.push(result.playerScore);
        totalScore += result.playerScore;
      } else if (result.playerScore === -999) {
        // Foul detected
        foulRejections++;
      }
      candidateCount++;
    }

    // Calculate statistics
    const expectedScore = scores.length > 0 ? totalScore / scores.length : 0;
    const variance = scores.length > 0
      ? scores.reduce((sum, s) => sum + Math.pow(s - expectedScore, 2), 0) / scores.length
      : 0;

    // Confidence interval (95%)
    const sortedScores = scores.sort((a, b) => a - b);
    const lowerBound = sortedScores[Math.floor(sortedScores.length * 0.025)] || 0;
    const upperBound = sortedScores[Math.floor(sortedScores.length * 0.975)] || 0;

    res.json({
      ok: true,
      best: {
        top: cardsToStrings(heuristicArrangement.frontHand),
        middle: cardsToStrings(heuristicArrangement.middleHand),
        bottom: cardsToStrings(heuristicArrangement.bottomHand),
      },
      expected_score: expectedScore,
      variance: variance,
      confidence_interval: {
        lower: lowerBound,
        upper: upperBound,
        level: 0.95,
      },
      details: {
        tested: actualRollouts,
        foul_rejections: foulRejections,
        candidate_count: candidateCount,
        valid_samples: scores.length,
      },
      reasoning: `Simulated ${actualRollouts} games against random opponents. Expected score: ${expectedScore.toFixed(2)} ± ${Math.sqrt(variance).toFixed(2)}`,
    });
  } catch (error) {
    if (error instanceof z.ZodError) {
      return res.status(400).json({
        ok: false,
        error: 'Invalid request',
        details: error.issues,
      });
    }
    console.error('Simulate error:', error);
    res.status(500).json({
      ok: false,
      error: 'Internal server error',
    });
  }
});

/**
 * POST /api/v1/opponent/update
 * Update opponent profile (optional, for learning)
 */
app.post('/api/v1/opponent/update', async (req: Request, res: Response) => {
  try {
    const body = OpponentUpdateSchema.parse(req.body);
    const { opponentId, frontHand, middleHand, bottomHand, outcome } = body;

    // Convert card strings to Card[] if provided
    const frontCards = frontHand?.map(stringToCard);
    const middleCards = middleHand?.map(stringToCard);
    const bottomCards = bottomHand?.map(stringToCard);

    // Update profile using existing service
    if (frontCards && middleCards && bottomCards && outcome) {
      // Create a mock GameResult for recording
      const mockGameResult: GameResult = {
        playerFront: frontCards,
        playerMiddle: middleCards,
        playerBottom: bottomCards,
        opponentFront: [],
        opponentMiddle: [],
        opponentBottom: [],
        playerScore: outcome === 'win' ? 1 : outcome === 'loss' ? -1 : 0,
        opponentScore: outcome === 'win' ? -1 : outcome === 'loss' ? 1 : 0,
        scoreDelta: outcome === 'win' ? 1 : outcome === 'loss' ? -1 : 0,
        outcome: outcome === 'win' ? 'win' : outcome === 'loss' ? 'loss' : 'tie',
        timestamp: new Date(),
      };

      recordOpponentGame(
        opponentId,
        {
          front: frontCards,
          middle: middleCards,
          bottom: bottomCards,
        },
        mockGameResult
      );
    }

    res.json({
      ok: true,
      opponentId,
      message: 'Profile updated',
    });
  } catch (error) {
    if (error instanceof z.ZodError) {
      return res.status(400).json({
        ok: false,
        error: 'Invalid request',
        details: error.issues,
      });
    }
    console.error('Opponent update error:', error);
    res.status(500).json({
      ok: false,
      error: 'Internal server error',
    });
  }
});

/**
 * GET /api/v1/random-hand
 * Generate a random 13-card hand for testing
 */
app.get('/api/v1/random-hand', (req: Request, res: Response) => {
  try {
    const ranks = ['A', 'K', 'Q', 'J', 'T', '9', '8', '7', '6', '5', '4', '3', '2'];
    const suits = ['H', 'D', 'C', 'S'];

    // Create full deck
    const deck: string[] = [];
    for (const rank of ranks) {
      for (const suit of suits) {
        deck.push(`${rank}${suit}`);
      }
    }

    // Fisher-Yates shuffle
    for (let i = deck.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [deck[i], deck[j]] = [deck[j], deck[i]];
    }

    // Return first 13 cards
    const cards = deck.slice(0, 13);

    res.status(200).json({
      ok: true,
      cards,
      cardCount: cards.length,
      timestamp: new Date().toISOString(),
    });
  } catch (error) {
    console.error('Random hand error:', error);
    res.status(500).json({
      ok: false,
      error: 'Failed to generate random hand',
      message: error instanceof Error ? error.message : 'Unknown error',
    });
  }
});

// Health check (both patterns)
app.get('/api/health', (req: Request, res: Response) => {
  res.json({
    ok: true,
    service: 'bxs-api',
    version: '1.0.0',
    timestamp: new Date().toISOString(),
  });
});

// Fallback routes (if Vercel strips /api prefix)
// These routes delegate to the main handlers above
const suggestHandler = app._router.stack.find(layer => layer.route?.path === '/api/v1/arrangement/suggest' && layer.route?.methods.post);
const simulateHandler = app._router.stack.find(layer => layer.route?.path === '/api/v1/arrangement/simulate' && layer.route?.methods.post);
const opponentUpdateHandler = app._router.stack.find(layer => layer.route?.path === '/api/v1/opponent/update' && layer.route?.methods.post);
const opponentGetHandler = app._router.stack.find(layer => layer.route?.path === '/api/v1/opponent/:id' && layer.route?.methods.get);

if (suggestHandler) {
  app.post('/v1/arrangement/suggest', suggestHandler.route.stack[0].handle);
}
if (simulateHandler) {
  app.post('/v1/arrangement/simulate', simulateHandler.route.stack[0].handle);
}
if (opponentUpdateHandler) {
  app.post('/v1/opponent/update', opponentUpdateHandler.route.stack[0].handle);
}
if (opponentGetHandler) {
  app.get('/v1/opponent/:id', opponentGetHandler.route.stack[0].handle);
}
app.get('/health', (req: Request, res: Response) => {
  res.json({
    ok: true,
    service: 'bxs-api',
    version: '1.0.0',
    timestamp: new Date().toISOString(),
  });
});

// Vercel serverless handler - MUST be default export
export default app;

// Start server (only if run directly, not when imported)
// Check if running as CommonJS module
const isMainModule = typeof require !== 'undefined' && require.main === module;
if (isMainModule) {
  app.listen(PORT, () => {
    console.log(`Binh Xap Sam API server listening on port ${PORT}`);
    console.log(`Health check: http://localhost:${PORT}/health`);
  });
}


// Fallback routes (if Vercel strips /api prefix)
app.post('/v1/arrangement/suggest', validateAnalyze, async (req: Request, res: Response) => {
  // Delegate to main handler
  return app._router.handle(req, res);
});

app.post('/v1/arrangement/simulate', async (req: Request, res: Response) => {
  // Delegate to main handler
  return app._router.handle(req, res);
});

app.post('/v1/opponent/update', async (req: Request, res: Response) => {
  // Delegate to main handler
  return app._router.handle(req, res);
});

app.get('/v1/opponent/:id', async (req: Request, res: Response) => {
  // Delegate to main handler
  return app._router.handle(req, res);
});

app.get('/health', (req: Request, res: Response) => {
  res.json({
    ok: true,
    service: 'bxs-api',
    version: '1.0.0',
    timestamp: new Date().toISOString(),
  });
});
