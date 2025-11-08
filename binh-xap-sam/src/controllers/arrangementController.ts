/**
 * Arrangement Optimizer Controller
 * API endpoints for Phase 6A optimal DP solver
 */

import { Request, Response } from 'express';
import { ArrangementOptimizer, OptimizationResult } from '../services/arrangementOptimizer';
import { Card } from '../types/chinesePoker';
import { EVConfig } from '../services/optimalDPSolver';

export class ArrangementController {
  private optimizer: ArrangementOptimizer;

  constructor() {
    this.optimizer = new ArrangementOptimizer();
  }

  /**
   * POST /api/arrange
   * Optimize card arrangement using Phase 6A optimal DP solver
   */
  async optimize(req: Request, res: Response): Promise<void> {
    try {
      const { cards, config } = req.body;

      // Validate input
      if (!cards) {
        res.status(400).json({
          error: 'Cards parameter is required',
          received: 'undefined',
        });
        return;
      }

      if (!Array.isArray(cards)) {
        res.status(400).json({
          error: 'Cards must be an array',
          received: typeof cards,
        });
        return;
      }

      if (cards.length !== 13) {
        res.status(400).json({
          error: 'Must provide exactly 13 cards',
          received: cards.length,
        });
        return;
      }

      // Validate cards format
      const validatedCards = this.validateCards(cards);
      if (!validatedCards) {
        res.status(400).json({
          error: 'Invalid card format. Cards must have suit and rank.',
        });
        return;
      }

      // Parse config
      const evConfig: EVConfig = {
        numSimulations: config?.numSimulations || 10000,
        opponentCount: config?.opponentCount || 3,
        timeBudgetMs: config?.timeBudgetMs || 2000,
      };

      // Optimize arrangement
      const startTime = Date.now();
      const result = await this.optimizer.optimize(validatedCards, evConfig);
      const duration = Date.now() - startTime;

      // Return result - always consistent shape (never undefined fields)
      res.json({
        ok: true,
        success: true,
        result: {
          ...result,
          recommendations: [], // Always array, never undefined
          meta: {
            durationMs: duration,
            withinBudget: duration < evConfig.timeBudgetMs!,
          },
        },
      });
    } catch (error) {
      console.error('Arrangement optimization error:', error);
      res.status(500).json({
        ok: false,
        success: false,
        error: 'Failed to optimize arrangement',
        message: error instanceof Error ? error.message : 'Unknown error',
        result: {
          recommendations: [], // Always array, never undefined
          meta: {}, // Always object, never undefined
        },
      });
    }
  }

  /**
   * Validate and normalize cards
   */
  private validateCards(cards: any[]): Card[] | null {
    try {
      return cards.map(card => {
        if (!card.suit || !card.rank) {
          throw new Error('Card missing suit or rank');
        }
        return {
          suit: String(card.suit),
          rank: String(card.rank),
        };
      });
    } catch (error) {
      return null;
    }
  }
}

