#!/usr/bin/env typescript
/**
 * Chinese Poker Phase 2 REST API - Express Application
 * 
 * Minimal REST layer exposing Phase 1 validated services
 * No changes to Phase 1 data contracts
 */

import express, { Request, Response, NextFunction } from 'express';
import { z } from 'zod';
import cors from 'cors';
import { findOptimalArrangement } from '../services/arrangementOptimizer';
import { playGame } from '../services/gameSimulator';
import { evaluateHand, validateArrangement } from '../services/chinesePokerRules';
import { updateProfile, getProfile } from '../services/opponentAnalyzer';
import { Card, Rank, Suit } from '../types';

const app = express();
app.use(cors());
app.use(express.json());

// Request validation schemas
const CardSchema = z.object({
  rank: z.enum(['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K']),
  suit: z.enum(['H', 'D', 'C', 'S'])
});

const ArrangeRequestSchema = z.object({
  cards: z.array(CardSchema).length(13)
});

const SimulateRequestSchema = z.object({
  cards: z.array(CardSchema).length(13),
  numGames: z.number().int().min(1).max(10000).default(1000),
  numOpponents: z.number().int().min(1).max(3).default(3)
});

const EvaluateRequestSchema = z.object({
  frontHand: z.array(CardSchema).length(3),
  middleHand: z.array(CardSchema).length(5),
  bottomHand: z.array(CardSchema).length(5)
});

const ProfileUpdateSchema = z.object({
  opponentId: z.string(),
  frontHand: z.array(CardSchema).optional(),
  middleHand: z.array(CardSchema).optional(),
  bottomHand: z.array(CardSchema).optional(),
  outcome: z.enum(['win', 'loss', 'tie']).optional()
});

// Error handling middleware
const errorHandler = (err: Error, req: Request, res: Response, next: NextFunction) => {
  console.error('API Error:', err);
  res.status(500).json({
    error: 'Internal server error',
    message: err.message
  });
};

// Health check
app.get('/health', (req: Request, res: Response) => {
  res.json({
    status: 'healthy',
    service: 'chinese-poker-api',
    version: '2.0.0',
    timestamp: new Date().toISOString()
  });
});

// POST /api/v1/arrange - Optimal arrangement
app.post('/api/v1/arrange', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { cards } = ArrangeRequestSchema.parse(req.body);
    
    const cardArray: Card[] = cards.map(c => ({ rank: c.rank as Rank, suit: c.suit as Suit }));
    const result = findOptimalArrangement(cardArray);
    
    res.json({
      success: true,
      arrangement: {
        frontHand: result.frontHand.map(c => `${c.rank}${c.suit}`),
        middleHand: result.middleHand.map(c => `${c.rank}${c.suit}`),
        bottomHand: result.bottomHand.map(c => `${c.rank}${c.suit}`)
      },
      reasoning: result.reasoning,
      score: result.score
    });
  } catch (error) {
    if (error instanceof z.ZodError) {
      res.status(400).json({ error: 'Validation error', details: error.errors });
    } else {
      next(error);
    }
  }
});

// POST /api/v1/simulate - Monte Carlo simulation
app.post('/api/v1/simulate', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { cards, numGames, numOpponents } = SimulateRequestSchema.parse(req.body);
    
    const cardArray: Card[] = cards.map(c => ({ rank: c.rank as Rank, suit: c.suit as Suit }));
    
    // Use existing gameSimulator service
    const results = [];
    for (let i = 0; i < numGames; i++) {
      const result = playGame(cardArray, numOpponents);
      results.push(result);
    }
    
    const wins = results.filter(r => r.outcome === 'win').length;
    const losses = results.filter(r => r.outcome === 'loss').length;
    const ties = results.filter(r => r.outcome === 'tie').length;
    const avgScore = results.reduce((sum, r) => sum + r.playerScore, 0) / results.length;
    
    res.json({
      success: true,
      simulation: {
        numGames,
        numOpponents,
        wins,
        losses,
        ties,
        winRate: wins / numGames,
        averageScore: avgScore,
        results: results.slice(0, 10) // Return first 10 for inspection
      }
    });
  } catch (error) {
    if (error instanceof z.ZodError) {
      res.status(400).json({ error: 'Validation error', details: error.errors });
    } else {
      next(error);
    }
  }
});

// POST /api/v1/evaluate - Evaluate arrangement
app.post('/api/v1/evaluate', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { frontHand, middleHand, bottomHand } = EvaluateRequestSchema.parse(req.body);
    
    const frontCards: Card[] = frontHand.map(c => ({ rank: c.rank as Rank, suit: c.suit as Suit }));
    const middleCards: Card[] = middleHand.map(c => ({ rank: c.rank as Rank, suit: c.suit as Suit }));
    const bottomCards: Card[] = bottomHand.map(c => ({ rank: c.rank as Rank, suit: c.suit as Suit }));
    
    const isValid = validateArrangement({
      frontHand: frontCards,
      middleHand: middleCards,
      bottomHand: bottomCards
    });
    
    const frontEval = evaluateHand(frontCards);
    const middleEval = evaluateHand(middleCards);
    const bottomEval = evaluateHand(bottomCards);
    
    res.json({
      success: true,
      evaluation: {
        isValid,
        frontHand: {
          cards: frontHand.map(c => `${c.rank}${c.suit}`),
          handType: frontEval.handType,
          score: frontEval.score
        },
        middleHand: {
          cards: middleHand.map(c => `${c.rank}${c.suit}`),
          handType: middleEval.handType,
          score: middleEval.score
        },
        bottomHand: {
          cards: bottomHand.map(c => `${c.rank}${c.suit}`),
          handType: bottomEval.handType,
          score: bottomEval.score
        }
      }
    });
  } catch (error) {
    if (error instanceof z.ZodError) {
      res.status(400).json({ error: 'Validation error', details: error.errors });
    } else {
      next(error);
    }
  }
});

// GET /api/v1/profiles/:id - Get opponent profile
app.get('/api/v1/profiles/:id', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const { id } = req.params;
    const profile = getProfile(id);
    
    if (!profile) {
      res.status(404).json({ error: 'Profile not found' });
      return;
    }
    
    res.json({
      success: true,
      profile: {
        opponentId: id,
        totalGames: profile.totalGames,
        wins: profile.wins,
        losses: profile.losses,
        ties: profile.ties,
        archetype: profile.archetype,
        confidence: profile.archetypeConfidence
      }
    });
  } catch (error) {
    next(error);
  }
});

// POST /api/v1/profiles/update - Update opponent profile
app.post('/api/v1/profiles/update', async (req: Request, res: Response, next: NextFunction) => {
  try {
    const data = ProfileUpdateSchema.parse(req.body);
    
    if (data.frontHand && data.middleHand && data.bottomHand && data.outcome) {
      const frontCards: Card[] = data.frontHand.map(c => ({ rank: c.rank as Rank, suit: c.suit as Suit }));
      const middleCards: Card[] = data.middleHand.map(c => ({ rank: c.rank as Rank, suit: c.suit as Suit }));
      const bottomCards: Card[] = data.bottomHand.map(c => ({ rank: c.rank as Rank, suit: c.suit as Suit }));
      
      updateProfile(data.opponentId, {
        frontHand: frontCards,
        middleHand: middleCards,
        bottomHand: bottomCards
      }, data.outcome);
    }
    
    res.json({
      success: true,
      message: 'Profile updated'
    });
  } catch (error) {
    if (error instanceof z.ZodError) {
      res.status(400).json({ error: 'Validation error', details: error.errors });
    } else {
      next(error);
    }
  }
});

app.use(errorHandler);

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`Chinese Poker API listening on port ${PORT}`);
});

export default app;

