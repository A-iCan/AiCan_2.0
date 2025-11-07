#!/usr/bin/env node
/**
 * BSX (Binh Xập Xám) API Server
 *
 * Purpose: Expose TypeScript solver via REST API for production use
 * Port: 8004 (configurable via PORT env var)
 * Authority: Standard Operating Procedure v24.1
 */

import express from 'express';
import cors from 'cors';
import { findOptimalArrangement } from './services/arrangementOptimizer.ts';

const app = express();
const PORT = process.env.PORT || 8004;

// Middleware
app.use(cors());
app.use(express.json());

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'BSX API Server',
    version: '1.0.0',
    timestamp: new Date().toISOString()
  });
});

// BSX Optimal Arrangement endpoint
app.post('/api/bsx/find-optimal', async (req, res) => {
  try {
    const { cards } = req.body;

    // Validation
    if (!cards || !Array.isArray(cards)) {
      return res.status(400).json({
        error: 'Invalid request',
        message: 'Request body must contain a "cards" array'
      });
    }

    if (cards.length !== 13) {
      return res.status(400).json({
        error: 'Invalid card count',
        message: `Expected 13 cards, received ${cards.length}`
      });
    }

    // Validate card format
    for (const card of cards) {
      if (!card.rank || !card.suit) {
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
    res.json({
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
    res.status(500).json({
      error: 'Internal server error',
      message: error.message,
      timestamp: new Date().toISOString()
    });
  }
});

// 404 handler
app.use((req, res) => {
  res.status(404).json({
    error: 'Not found',
    message: `Endpoint ${req.method} ${req.path} not found`,
    availableEndpoints: [
      'GET /health',
      'POST /api/bsx/find-optimal'
    ]
  });
});

// Start server
app.listen(PORT, () => {
  console.log(`
╔════════════════════════════════════════════════════╗
║  BSX API Server - LIVE                            ║
║  Port: ${PORT.toString().padEnd(44)}║
║  Endpoints:                                        ║
║    GET  /health                                    ║
║    POST /api/bsx/find-optimal                     ║
║                                                    ║
║  Algorithm: Dynamic Programming Phase 6A          ║
║  Performance: ~633ms avg latency                  ║
║  Authority: SOP v24.1                             ║
╚════════════════════════════════════════════════════╝
  `);
});

// Graceful shutdown
process.on('SIGTERM', () => {
  console.log('SIGTERM received, shutting down gracefully...');
  process.exit(0);
});

process.on('SIGINT', () => {
  console.log('\nSIGINT received, shutting down gracefully...');
  process.exit(0);
});
