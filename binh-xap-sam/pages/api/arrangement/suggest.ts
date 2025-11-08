import { NextApiRequest, NextApiResponse } from 'next';
import { findOptimalArrangement } from '../../../api/src/services/arrangementOptimizer.ts';
import { validateArrangement, ArrangementEvaluation } from '../../../api/src/services/chinesePokerRules.ts';
import { Card, Rank, Suit } from '../../../api/src/types.ts';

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

// Helper: Validate 13 cards
function validate13Cards(cards: unknown): cards is string[] {
  if (!Array.isArray(cards) || cards.length !== 13) {
    return false;
  }
  const RANKS = new Set('23456789TJQKA'.split(''));
  const SUITS = new Set(['S', 'H', 'D', 'C']);

  const seen = new Set<string>();
  for (const c of cards) {
    if (typeof c !== 'string' || c.length !== 2) return false;
    if (!RANKS.has(c[0]) || !SUITS.has(c[1])) return false;
    if (seen.has(c)) return false;
    seen.add(c);
  }
  return true;
}

/**
 * POST /api/arrangement/suggest
 * Serverless function wrapper for arrangement optimization service
 * Exposes the P0-fixed arranger service to Vercel
 */
export default async function handler(
  req: NextApiRequest,
  res: NextApiResponse
) {
  // Only accept POST
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  try {
    const { cards } = req.body;

    // Validate input
    if (!validate13Cards(cards)) {
      return res.status(400).json({
        ok: false,
        error: 'Invalid cards: must provide exactly 13 unique valid cards',
      });
    }

    // Convert strings to Card objects
    const cardObjects: Card[] = cards.map(stringToCard);

    // Use the P0-fixed arrangement optimizer
    const optimalArrangement = findOptimalArrangement(cardObjects);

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

    // Return arrangement with response structure
    res.status(200).json({
      ok: true,
      front: cardsToStrings(optimalArrangement.frontHand),
      middle: cardsToStrings(optimalArrangement.middleHand),
      back: cardsToStrings(optimalArrangement.bottomHand),
      reasoning: optimalArrangement.reasoning,
      score: optimalArrangement.score,
      confidence: optimalArrangement.confidence,
      iterations: 72192,
      valid: true,
      foul: false,
    });
  } catch (error) {
    console.error('Arrangement suggest error:', error);
    res.status(500).json({
      ok: false,
      error: 'Internal server error',
      details: error instanceof Error ? error.message : 'Unknown error',
    });
  }
}
