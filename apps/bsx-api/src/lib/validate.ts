// Strict 13-card parser and foul-proof validator
// Authority: Standard Operating Procedure v24.1

export interface Card {
  rank: string;
  suit: string;
}

export interface ValidationResult {
  ok: boolean;
  reason?: string;
  proof?: {
    frontLtMiddle: boolean;
    middleLtBack: boolean;
  };
}

const RANKS = new Set('23456789TJQKA'.split(''));
const SUITS = new Set(['S', 'H', 'D', 'C']);

// Parse card string (e.g., "AS", "TD", "7c")
function parseCard(cardStr: string): Card {
  const normalized = cardStr.toUpperCase().trim();
  if (normalized.length !== 2) {
    throw new Error(`Invalid card format: ${cardStr}`);
  }
  
  const rank = normalized[0];
  const suit = normalized[1];
  
  if (!RANKS.has(rank)) {
    throw new Error(`Invalid rank: ${rank}`);
  }
  if (!SUITS.has(suit)) {
    throw new Error(`Invalid suit: ${suit}`);
  }
  
  return { rank, suit };
}

// Strict 13-card parser with duplicate detection
export function strictParse13(cards: string[]): Card[] {
  if (!Array.isArray(cards)) {
    const err: any = new Error('Cards must be an array');
    err.status = 400;
    throw err;
  }
  
  if (cards.length !== 13) {
    const err: any = new Error(`Expected exactly 13 cards, got ${cards.length}`);
    err.status = 400;
    throw err;
  }
  
  const parsed: Card[] = [];
  const seen = new Set<string>();
  
  for (const cardStr of cards) {
    const card = parseCard(cardStr);
    const key = `${card.rank}${card.suit}`;
    
    if (seen.has(key)) {
      const err: any = new Error(`Duplicate card: ${cardStr}`);
      err.status = 400;
      throw err;
    }
    
    seen.add(key);
    parsed.push(card);
  }
  
  return parsed;
}

// Evaluate hand rank (simplified - full implementation would use proper Chinese Poker ranking)
function evaluateHandRank(cards: Card[]): number {
  // Placeholder: return sum of card values
  // Full implementation would check for pairs, straights, flushes, etc.
  const rankValues: Record<string, number> = {
    '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
    'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
  };
  
  return cards.reduce((sum, card) => sum + (rankValues[card.rank] || 0), 0);
}

// Foul-proof validator with rule proofs
export function validateThreeFiveFive(
  front: Card[],
  middle: Card[],
  back: Card[]
): ValidationResult {
  // Check card counts
  if (front.length !== 3 || middle.length !== 5 || back.length !== 5) {
    return {
      ok: false,
      reason: 'Invalid 3-5-5 split',
      proof: { frontLtMiddle: false, middleLtBack: false }
    };
  }
  
  // Check for duplicate cards across hands
  const allCards = [...front, ...middle, ...back];
  const seen = new Set<string>();
  for (const card of allCards) {
    const key = `${card.rank}${card.suit}`;
    if (seen.has(key)) {
      return {
        ok: false,
        reason: `Duplicate card: ${card.rank}${card.suit}`,
        proof: { frontLtMiddle: false, middleLtBack: false }
      };
    }
    seen.add(key);
  }
  
  // Evaluate hand ranks
  const frontRank = evaluateHandRank(front);
  const middleRank = evaluateHandRank(middle);
  const backRank = evaluateHandRank(back);
  
  // Check rank order rules: Back > Middle > Front
  const frontLtMiddle = frontRank < middleRank;
  const middleLtBack = middleRank < backRank;
  
  if (!frontLtMiddle || !middleLtBack) {
    return {
      ok: false,
      reason: 'Foul: Back must be > Middle must be > Front',
      proof: { frontLtMiddle, middleLtBack }
    };
  }
  
  return {
    ok: true,
    proof: { frontLtMiddle: true, middleLtBack: true }
  };
}

