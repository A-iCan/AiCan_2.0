// Manual card validation utilities
// Minimal implementation to unblock deployment

export const ManualCardsSchema = {
  validate: (cards: any) => {
    // Simple validation - just check if cards exist
    return Array.isArray(cards) && cards.length <= 13;
  }
};

export function tokenizeCards(cardsString: string): string[] {
  // Split card string into individual cards
  // Expected format: "AH 2D 3C" etc.
  return cardsString.trim().split(/\s+/).filter(Boolean);
}

export function validateCardTokens(tokens: string[]): { valid: boolean; errors?: string[] } {
  // P0 GUARD CLAUSE: Validate tokens exists before accessing properties
  if (!tokens || !Array.isArray(tokens)) {
    return {
      valid: false,
      errors: ['Card tokens are missing or invalid. Please re-select your cards.']
    };
  }

  const errors: string[] = [];
  const validRanks = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'];
  const validSuits = ['H', 'D', 'C', 'S'];

  if (tokens.length > 13) {
    errors.push('Too many cards (maximum 13)');
  }

  if (tokens.length !== 13) {
    errors.push(`Invalid card count: expected 13 cards, got ${tokens.length}`);
  }

  const seen = new Set<string>();
  for (const token of tokens) {
    if (token.length !== 2) {
      errors.push(`Invalid card format: ${token}`);
      continue;
    }

    const rank = token[0];
    const suit = token[1];

    if (!validRanks.includes(rank)) {
      errors.push(`Invalid rank: ${rank}`);
    }

    if (!validSuits.includes(suit)) {
      errors.push(`Invalid suit: ${suit}`);
    }

    if (seen.has(token)) {
      errors.push(`Duplicate card: ${token}`);
    }
    seen.add(token);
  }

  return {
    valid: errors.length === 0,
    errors: errors.length > 0 ? errors : undefined
  };
}
