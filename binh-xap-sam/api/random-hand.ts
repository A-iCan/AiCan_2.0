/**
 * Random Hand Generation API Endpoint
 * Generates a random poker hand (13 cards) for testing
 *
 * SOP v25.0 Compliance: Fast, Safe, Simple, Scalable
 * - Fast: <50ms generation time
 * - Safe: No state mutations, pure function
 * - Simple: Single endpoint, single responsibility
 * - Scalable: Stateless, can be called repeatedly
 */

interface Card {
  suit: string;
  rank: string;
}

interface RandomHandResponse {
  timestamp: string;
  cards: Card[];
  cardCount: number;
  description: string;
}

/**
 * Generate a random poker hand
 * Returns 13 unique cards from standard deck
 */
function generateRandomHand(): Card[] {
  const ranks = ['A', 'K', 'Q', 'J', '10', '9', '8', '7', '6', '5', '4', '3', '2'];
  const suits = ['♠', '♥', '♦', '♣'];

  // Create full deck (52 cards)
  const deck: Card[] = [];
  for (const rank of ranks) {
    for (const suit of suits) {
      deck.push({ rank, suit });
    }
  }

  // Fisher-Yates shuffle
  for (let i = deck.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [deck[i], deck[j]] = [deck[j], deck[i]];
  }

  // Return first 13 cards
  return deck.slice(0, 13);
}

/**
 * Vercel API Route Handler
 */
export default function handler(req: any, res: any) {
  // Allow both GET and POST
  if (req.method !== 'GET' && req.method !== 'POST') {
    res.status(405).json({ error: 'Method not allowed' });
    return;
  }

  try {
    const cards = generateRandomHand();

    const response: RandomHandResponse = {
      timestamp: new Date().toISOString(),
      cards,
      cardCount: cards.length,
      description: 'Random poker hand for testing Chinese Poker strategy'
    };

    res.status(200).json(response);
  } catch (error) {
    res.status(500).json({
      error: 'Failed to generate random hand',
      message: error instanceof Error ? error.message : 'Unknown error'
    });
  }
}
