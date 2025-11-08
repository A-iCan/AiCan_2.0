import { Card } from '../domain/types';

const RANKS = new Set('23456789TJQKA'.split(''));
const SUITS = new Set(['S','H','D','C']);

export function isCard(c: string): c is Card {
  return c.length === 2 && RANKS.has(c[0]) && SUITS.has(c[1]);
}

export function validate13(cards: string[]): asserts cards is Card[] {
  if (!Array.isArray(cards) || cards.length !== 13) {
    const msg = `Expected exactly 13 cards, got ${Array.isArray(cards) ? cards.length : 'invalid'}`;
    const err: any = new Error(msg); err.status = 400; throw err;
  }
  const seen = new Set<string>();
  for (const c of cards) {
    if (!isCard(c)) { const e: any = new Error(`Invalid card: ${c}`); e.status = 400; throw e; }
    if (seen.has(c)) { const e: any = new Error(`Duplicate card: ${c}`); e.status = 400; throw e; }
    seen.add(c);
  }
}

