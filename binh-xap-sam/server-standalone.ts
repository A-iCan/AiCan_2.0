import express from 'express';

const app = express();
app.use(express.json());

// Enable CORS for frontend requests
app.use((req: any, res: any, next: any) => {
  res.header('Access-Control-Allow-Origin', '*');
  res.header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS');
  res.header('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  if (req.method === 'OPTIONS') {
    res.sendStatus(200);
  } else {
    next();
  }
});

const PORT = process.env.PORT || 3001;

/**
 * GET /api/v1/random-hand
 * Generate a random 13-card poker hand
 */
app.get('/api/v1/random-hand', (req: any, res: any) => {
  try {
    const ranks = ['A', 'K', 'Q', 'J', 'T', '9', '8', '7', '6', '5', '4', '3', '2'];
    const suits = ['H', 'D', 'C', 'S'];

    // Create full deck
    const deck: string[] = [];
    for (const rank of ranks) {
      for (const suit of suits) {
        deck.push(`${rank}${suit}`);
      }
    }

    // Fisher-Yates shuffle
    for (let i = deck.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [deck[i], deck[j]] = [deck[j], deck[i]];
    }

    // Return first 13 cards
    const cards = deck.slice(0, 13);

    res.status(200).json({
      ok: true,
      cards,
      cardCount: cards.length,
      timestamp: new Date().toISOString(),
    });
  } catch (error) {
    console.error('Random hand error:', error);
    res.status(500).json({
      ok: false,
      error: 'Failed to generate random hand',
      message: error instanceof Error ? error.message : 'Unknown error',
    });
  }
});

/**
 * Health check endpoint
 */
app.get('/api/health', (req: any, res: any) => {
  res.json({
    ok: true,
    service: 'binh-xap-sam-api',
    version: '1.0.0',
    timestamp: new Date().toISOString(),
  });
});

// Start server
app.listen(PORT, () => {
  console.log(`Binh Xap Sam API listening on port ${PORT}`);
});

export default app;
