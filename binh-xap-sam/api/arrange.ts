/**
 * Vercel Serverless Function: Arrangement Analyzer API
 * 
 * SOP v25.0 Compliance: Fast, Safe, Simple, Scalable
 * - Fast: <2000ms response time
 * - Safe: Input validation, error handling
 * - Simple: Single endpoint, clear responsibility
 * - Scalable: Stateless serverless function
 */

import { ArrangementController } from '../src/controllers/arrangementController';
import { BodySchema, parseCards, cardCodesToCards } from '../src/lib/cards';

const controller = new ArrangementController();

export default async function handler(req: any, res: any) {
  // CORS headers
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  // Handle preflight
  if (req.method === 'OPTIONS') {
    res.status(200).end();
    return;
  }

  // Only allow POST
  if (req.method !== 'POST') {
    res.status(405).json({ error: 'Method not allowed. Use POST.' });
    return;
  }

  try {
    // Parse JSON body
    let payload: unknown;
    try {
      payload = typeof req.body === 'string' ? JSON.parse(req.body) : req.body;
    } catch {
      return res.status(400).json({ error: 'Invalid JSON body' });
    }

    // Allow clients to send raw string and we normalize server-side
    if (payload && typeof (payload as any).cards === 'string') {
      (payload as any).cards = parseCards((payload as any).cards);
    } else if (Array.isArray((payload as any).cards)) {
      // Convert card codes to Card objects if needed
      const firstCard = (payload as any).cards[0];
      if (typeof firstCard === 'string') {
        (payload as any).cards = cardCodesToCards((payload as any).cards);
      }
    }

    // Validate with zod schema
    const parsed = BodySchema.safeParse(payload);
    if (!parsed.success) {
      return res.status(422).json({
        error: 'Invalid request',
        issues: parsed.error.flatten(),
      });
    }

    const { cards, mode, config } = parsed.data;

    // Guard: Array.isArray check BEFORE any .length access
    if (!Array.isArray(cards)) {
      return res.status(400).json({
        error: 'Invalid request: cards must be an array',
        received: typeof cards,
      });
    }
    
    // Guard: Length check after confirming it's an array
    if (cards.length !== 13) {
      return res.status(400).json({
        error: 'Expected exactly 13 valid cards after parsing',
        received: cards.length,
      });
    }

    // Convert to Card format if needed (handle both string codes and Card objects)
    const validatedCards = cards.map((card: any) => {
      if (typeof card === 'string') {
        const parsed = cardCodesToCards([card])[0];
        if (!parsed) throw new Error(`Invalid card code: ${card}`);
        return parsed;
      }
      return { suit: String(card.suit), rank: String(card.rank) };
    });

    // Convert Vercel request to Express-like format for controller
    const expressReq = {
      body: {
        cards: validatedCards,
        config: config || {
          numSimulations: 10000,
          opponentCount: 3,
          timeBudgetMs: 2000,
        },
      },
    } as any;

    const expressRes = {
      status: (code: number) => ({
        json: (data: any) => {
          res.status(code).json(data);
        },
      }),
      json: (data: any) => {
        res.status(200).json(data);
      },
    } as any;

    // Call controller with validated input
    await controller.optimize(expressReq, expressRes);
  } catch (error) {
    // Enhanced error logging with stack trace (P0 - identify crash location)
    const errorDetails = {
      message: error instanceof Error ? error.message : 'Unknown error',
      stack: error instanceof Error ? error.stack?.split('\n').slice(0, 5).join(' | ') : undefined,
      timestamp: new Date().toISOString(),
      layer: 'api-route',
    };
    
    console.error('[BSX_ANALYZE_ERROR]', JSON.stringify(errorDetails, null, 2));
    
    // Always return consistent error shape (never undefined fields)
    res.status(500).json({
      ok: false,
      success: false,
      error: 'Analysis failed; please check input cards and try again.',
      message: error instanceof Error ? error.message : 'Unknown error',
      result: {
        recommendations: [], // Always array, never undefined
        meta: {}, // Always object, never undefined
      },
    });
  }
}

