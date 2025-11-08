import type { VercelRequest, VercelResponse } from '@vercel/node';
import { z } from 'zod';

import { optimizeArrangement } from '../src/services/arrangementOptimizer';
import { validateChinesePoker } from '../src/services/chinesePokerRules';
import type { Card } from '../src/types/chinesePoker';

const RequestSchema = z.union([
  z.object({ manual: z.string().min(1, 'Manual input required') }),
  z.object({
    cards: z
      .array(
        z.object({
          rank: z.number().int().min(2).max(14),
          suit: z.enum(['S', 'H', 'D', 'C']),
        })
      )
      .length(13, 'Provide exactly 13 cards'),
  }),
]);

export default async function handler(
  req: VercelRequest,
  res: VercelResponse
): Promise<void> {
  if (req.method === 'OPTIONS') {
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
    res.status(204).end();
    return;
  }

  if (req.method !== 'POST') {
    res
      .status(405)
      .json({ ok: false, error: 'Method Not Allowed', allowed: ['POST'] });
    return;
  }

  try {
    res.setHeader('Access-Control-Allow-Origin', '*');

    const rawBody =
      typeof req.body === 'string' ? JSON.parse(req.body || '{}') : req.body;

    const parsed = RequestSchema.safeParse(rawBody ?? {});
    if (!parsed.success) {
      const issues = parsed.error.issues.map((i) => i.message);
      res.status(400).json({ ok: false, error: issues });
      return;
    }

    const normalizedCards: Card[] =
      'manual' in parsed.data
        ? parseManual(parsed.data.manual)
        : parsed.data.cards.map((card) => ({
            rank: numberToRank(card.rank),
            suit: suitToSymbol(card.suit),
          }));

    const validation = validateChinesePoker(normalizedCards);
    if (!validation.valid) {
      res.status(400).json({
        ok: false,
        error: validation.reasons ?? ['Invalid card input'],
      });
      return;
    }

    const optimization = await optimizeArrangement(normalizedCards);

    res.status(200).json({
      ok: true,
      result: {
        recommendations: optimization.arrangement,
        meta: {
          ev: optimization.meta.ev,
          confidence: optimization.meta.confidence,
          scoopProbability: optimization.scoopProbability,
          foulProbability: optimization.foulProbability,
          shouldSurrender: optimization.meta.shouldSurrender,
          surrenderReason: optimization.meta.surrenderReason,
          kellyBetSize: optimization.meta.kellyBetSize,
          method: optimization.method,
        },
        stats: optimization.stats,
        opponentCounterStrategy: optimization.opponentCounterStrategy,
      },
    });
  } catch (error) {
    const message =
      error instanceof Error ? error.message : 'Unexpected server error';
    res.status(500).json({ ok: false, error: message });
  }
}

function parseManual(input: string): Card[] {
  return (input || '')
    .trim()
    .replace(/\s+/g, ' ')
    .split(/[,\s]+/)
    .filter(Boolean)
    .map((token) => token.toUpperCase())
    .map(tokenToCard)
    .filter((card): card is Card => !!card);
}

function tokenToCard(token: string): Card | null {
  const match = token.match(/^(10|[2-9]|[JQKA])([SHDC]|[♠♥♦♣])$/);
  if (!match) {
    return null;
  }

  const [, rankToken, suitToken] = match;
  const rank = rankToken.toUpperCase();
  const suit = suitToSymbol(suitToken as Uppercase<typeof suitToken>);

  if (!suit) {
    return null;
  }

  return { rank, suit };
}

function numberToRank(value: number): Card['rank'] {
  const map: Record<number, Card['rank']> = {
    2: '2',
    3: '3',
    4: '4',
    5: '5',
    6: '6',
    7: '7',
    8: '8',
    9: '9',
    10: '10',
    11: 'J',
    12: 'Q',
    13: 'K',
    14: 'A',
  };
  return map[value] ?? '2';
}

function suitToSymbol(suit: string): Card['suit'] {
  const normalized = suit.toUpperCase();
  const map: Record<string, Card['suit']> = {
    S: '♠',
    H: '♥',
    D: '♦',
    C: '♣',
    '♠': '♠',
    '♥': '♥',
    '♦': '♦',
    '♣': '♣',
  };
  return map[normalized] ?? '♠';
}

