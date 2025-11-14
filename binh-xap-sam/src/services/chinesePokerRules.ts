import { z } from 'zod';

import type { Card } from '../types/chinesePoker';

const RankSchema = z.enum([
  '2',
  '3',
  '4',
  '5',
  '6',
  '7',
  '8',
  '9',
  '10',
  'J',
  'Q',
  'K',
  'A',
]);

const SuitSchema = z.enum(['♠', '♥', '♦', '♣']);

const CardSchema = z.object({
  rank: RankSchema,
  suit: SuitSchema,
});

const ChinesePokerHandSchema = z
  .array(CardSchema)
  .length(13, 'Provide exactly 13 cards')
  .refine(
    (cards) =>
      new Set(cards.map((card) => `${card.rank}-${card.suit}`)).size ===
      cards.length,
    'Cards must be unique'
  );

export interface ValidationResult {
  valid: boolean;
  reasons?: string[];
}

export function validateChinesePoker(cards: Card[]): ValidationResult {
  const parsed = ChinesePokerHandSchema.safeParse(cards);

  if (!parsed.success) {
    return {
      valid: false,
      reasons: parsed.error.issues.map((issue) => issue.message),
    };
  }

  return { valid: true };
}

