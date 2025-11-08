import { register } from 'ts-node';
import { performance } from 'node:perf_hooks';

register({ transpileOnly: true });

let solverModulePromise;

async function getSolver() {
  if (!solverModulePromise) {
    solverModulePromise = import('../../services/arrangementOptimizer.ts');
  }
  return solverModulePromise;
}

async function parseRequestBody(req) {
  if (req.body) {
    return req.body;
  }

  let data = '';
  for await (const chunk of req) {
    data += chunk;
  }

  if (!data) {
    return {};
  }

  try {
    return JSON.parse(data);
  } catch (error) {
    throw new Error('Invalid JSON payload');
  }
}

function validateCards(cards) {
  if (!Array.isArray(cards)) {
    return 'Request body must contain a "cards" array';
  }

  if (cards.length !== 13) {
    return `Expected 13 cards, received ${cards.length}`;
  }

  for (const card of cards) {
    if (!card || typeof card !== 'object' || !card.rank || !card.suit) {
      return 'Each card must be an object with "rank" and "suit" properties';
    }
  }

  return null;
}

export default async function handler(req, res) {
  if (req.method !== 'POST') {
    res.status(405).json({ error: 'Method not allowed' });
    return;
  }

  try {
    const body = await parseRequestBody(req);
    const validationError = validateCards(body.cards);

    if (validationError) {
      res.status(400).json({ error: 'Invalid request', message: validationError });
      return;
    }

    const { findOptimalArrangement } = await getSolver();
    const start = performance.now();
    const arrangement = findOptimalArrangement(body.cards);
    const executionTime = Math.round(performance.now() - start);

    res.status(200).json({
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
      message: error.message || 'Unknown error',
      timestamp: new Date().toISOString()
    });
  }
}

