import { Card, CardStr, Rank, Suit } from './types';

const RANK_MAP: Record<string, Rank> = { '2':2,'3':3,'4':4,'5':5,'6':6,'7':7,'8':8,'9':9,'T':10,'J':11,'Q':12,'K':13,'A':14 };
const SUITS = new Set(['C','D','H','S']);

export function parseCard(cs: CardStr): Card {
  if (!cs || cs.length !== 2) throw new Error(`Bad card: ${cs}`);
  const [r,s] = [cs[0]!.toUpperCase(), cs[1]!.toUpperCase()];
  const rank = RANK_MAP[r];
  if (!rank) throw new Error(`Bad rank: ${cs}`);
  if (!SUITS.has(s)) throw new Error(`Bad suit: ${cs}`);
  return { r: rank as Rank, s: s as Suit };
}

export function parse13(cards: CardStr[]): Card[] {
  if (cards.length !== 13) throw new Error('Need 13 cards');
  const out = cards.map(parseCard);
  const key = out.map(c=>`${c.r}${c.s}`);
  const set = new Set(key);
  if (set.size !== 13) throw new Error('Duplicate cards');
  return out;
}

export function clone<T>(x:T):T { return JSON.parse(JSON.stringify(x)); }

export function sortRanksDesc(rs: number[]): number[] {
  return [...rs].sort((a,b)=>b-a);
}

/**
 * Generate a random 13-card hand from a standard 52-card deck
 * @returns Array of 13 random cards in string format (e.g., ["AH", "KS", ...])
 */
export function generateRandomHand(): CardStr[] {
  const suits: Suit[] = ['C', 'D', 'H', 'S'];
  const ranks = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A'];

  // Create full 52-card deck
  const deck: CardStr[] = [];
  for (const rank of ranks) {
    for (const suit of suits) {
      deck.push(`${rank}${suit}` as CardStr);
    }
  }

  // Fisher-Yates shuffle algorithm
  for (let i = deck.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [deck[i], deck[j]] = [deck[j]!, deck[i]!];
  }

  // Return first 13 cards
  return deck.slice(0, 13);
}

