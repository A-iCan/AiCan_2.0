// Production-ready controllers for BSX Phase-2 API
// Authority: Standard Operating Procedure v24.1

import { Request, Response } from 'express';
import { strictParse13, validateThreeFiveFive, Card } from '../lib/validate';
import { arrangeBestThreeFiveFive } from '../lib/arranger';
import { scoreArrangement } from '../lib/scoring';
import { runMonteCarlo, enqueueLangGraph, OpponentMix } from '../lib/ev';
import { canonicalKey } from '../lib/utils';

// POST /api/v1/arrange
export async function arrange(req: Request, res: Response) {
  try {
    const cards = strictParse13(req.body.cards);
    const best = await arrangeBestThreeFiveFive(cards);
    
    if (best.foul) {
      return res.status(422).json({ 
        foul: true, 
        reason: best.reason,
        arrangement: best.arrangement 
      });
    }
    
    return res.json({
      arrangement: {
        front: best.arrangement.front,
        middle: best.arrangement.middle,
        back: best.arrangement.back
      },
      foul: false,
      royaltyBreakdown: best.royaltyBreakdown,
      rulesProof: best.rulesProof,
      explanation: best.explanation,
      hash: best.hash
    });
  } catch (error: any) {
    if (error.status) {
      return res.status(error.status).json({ error: error.message });
    }
    console.error('Error in /arrange:', error);
    return res.status(500).json({ error: 'Internal server error' });
  }
}

// POST /api/v1/evaluate
export async function evaluate(req: Request, res: Response) {
  try {
    const { front: frontStrings, middle: middleStrings, back: backStrings } = req.body;
    const front = frontStrings.map((s: string) => {
      const normalized = s.toUpperCase().trim();
      return { rank: normalized[0], suit: normalized[1] };
    });
    const middle = middleStrings.map((s: string) => {
      const normalized = s.toUpperCase().trim();
      return { rank: normalized[0], suit: normalized[1] };
    });
    const back = backStrings.map((s: string) => {
      const normalized = s.toUpperCase().trim();
      return { rank: normalized[0], suit: normalized[1] };
    });
    const v = validateThreeFiveFive(front, middle, back);
    
    if (!v.ok) {
      return res.status(422).json({ 
        foul: true, 
        reason: v.reason,
        proof: v.proof 
      });
    }
    
    const score = scoreArrangement(front, middle, back);
    
    return res.json({
      foul: false,
      scores: score.splits,
      royalties: score.royalties
    });
  } catch (error: any) {
    if (error.status) {
      return res.status(error.status).json({ error: error.message });
    }
    console.error('Error in /evaluate:', error);
    return res.status(500).json({ error: 'Internal server error' });
  }
}

// POST /api/v1/simulate
export async function simulate(req: Request, res: Response) {
  try {
    const { cards: cardStrings, opponentMix, budget } = req.body;
    const cards = strictParse13(cardStrings);
    const hands = budget?.hands ?? 25000;
    const deadline_ms = budget?.deadline_ms ?? 800;
    
    const key = canonicalKey(cardStrings, opponentMix || {}, hands);
    
    // Check Redis cache (if available)
    let cached: any = null;
    try {
      // Optional Redis - graceful degradation if not available
      // Use dynamic import with string to avoid TypeScript checking
      const redisModule = await import('redis' as any).catch(() => null);
      if (redisModule && process.env.REDIS_URL) {
        const client = (redisModule as any).createClient({ url: process.env.REDIS_URL });
        await client.connect();
        const cachedStr = await client.get(key);
        if (cachedStr) {
          cached = JSON.parse(cachedStr);
          await client.quit();
          return res.json({ ...cached, usedCache: true });
        }
        await client.quit();
      }
    } catch (redisError) {
      // Redis not available, continue without cache
    }
    
    // Run quick Monte Carlo
    const quick = await runMonteCarlo(cards, opponentMix, hands, deadline_ms);
    
    // Optionally enqueue deeper LangGraph ticket for refinement
    if (hands < 250000) {
      enqueueLangGraph('EV_SIM', {
        cards,
        opponentMix,
        target: 250000,
        parentKey: key
      });
    }
    
    // Cache result (if Redis available)
    try {
      const redisModule = await import('redis' as any).catch(() => null);
      if (redisModule && process.env.REDIS_URL) {
        const client = (redisModule as any).createClient({ url: process.env.REDIS_URL });
        await client.connect();
        await client.setEx(key, 86400, JSON.stringify({ ...quick, usedCache: false }));
        await client.quit();
      }
    } catch (redisError) {
      // Redis not available, skip caching
    }
    
    return res.json({ ...quick, usedCache: false });
  } catch (error: any) {
    if (error.status) {
      return res.status(error.status).json({ error: error.message });
    }
    console.error('Error in /simulate:', error);
    return res.status(500).json({ error: 'Internal server error' });
  }
}

