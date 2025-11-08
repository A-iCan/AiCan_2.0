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

export function validateCardTokens(tokens: string[]): { success: boolean; data?: string[]; error?: string } {
  const errors: string[] = [];
  const validRanks = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'];
  const validSuits = ['H', 'D', 'C', 'S'];
  const normalizedTokens: string[] = [];

  if (tokens.length === 0) {
    return {
      success: false,
      error: 'No cards provided'
    };
  }

  if (tokens.length > 13) {
    return {
      success: false,
      error: 'Too many cards (maximum 13)'
    };
  }

  const seen = new Set<string>();
  for (const token of tokens) {
    const upperToken = token.toUpperCase();

    if (upperToken.length !== 2) {
      errors.push(`Invalid card format: ${token}`);
      continue;
    }

    const rank = upperToken[0];
    const suit = upperToken[1];

    if (!validRanks.includes(rank)) {
      errors.push(`Invalid rank: ${rank}`);
      continue;
    }

    if (!validSuits.includes(suit)) {
      errors.push(`Invalid suit: ${suit}`);
      continue;
    }

    if (seen.has(upperToken)) {
      errors.push(`Duplicate card: ${upperToken}`);
      continue;
    }

    seen.add(upperToken);
    normalizedTokens.push(upperToken);
  }

  if (errors.length > 0) {
    return {
      success: false,
      error: errors.join('; ')
    };
  }

  return {
    success: true,
    data: normalizedTokens
  };
}
