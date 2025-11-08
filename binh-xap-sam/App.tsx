import React, { useState } from 'react';
import { Card } from './src/types/chinesePoker';
import { BodySchema, parseCards, cardCodesToCards } from './src/lib/cards';

interface ArrangementResult {
  arrangement: {
    front: { cards: Card[] };
    middle: { cards: Card[] };
    back: { cards: Card[] };
  };
  ev: number;
  scoopProbability: number;
  foulProbability: number;
  shouldSurrender: boolean;
  surrenderReason?: string;
  confidence: number;
  method: string;
  stats: {
    suitDistribution: any[];
    pairFrequencies: any[];
    handStrengthPercentile: number;
  };
}

function App() {
  // Safe defaults: never undefined for arrays we access .length on
  const [cards, setCards] = useState<Card[]>([]); // Always array, never undefined
  const [rawInput, setRawInput] = useState<string>(''); // Always string, never undefined
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ArrangementResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Guard 1: Array.isArray check before any .length access
  const handleAnalyze = async () => {
    setError(null);
    
    // Guard: Array.isArray + exact length check BEFORE any processing
    if (!Array.isArray(cards) || cards.length !== 13) {
      setError(`Please provide exactly 13 cards. Found: ${Array.isArray(cards) ? cards.length : 0}`);
      return;
    }

    // Additional validation with zod schema
    const cardCodes = cards.map(c => `${c.rank}${c.suit}`);
    const check = BodySchema.safeParse({ 
      mode: 'manual', 
      cards: cardCodes 
    });
    
    if (!check.success) {
      setError('Please enter exactly 13 valid cards (e.g., As Kd Qh ...).');
      return;
    }

    setLoading(true);
    setResult(null);

    try {
      const response = await fetch('/api/arrange', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          cards: check.data.cards,
          config: {
            numSimulations: 10000,
            opponentCount: 3,
            timeBudgetMs: 2000,
          },
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || `HTTP ${response.status}`);
      }

      const data = await response.json();
      if (data.success && data.result) {
        setResult(data.result);
      } else {
        throw new Error('Invalid response format');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to analyze arrangement');
    } finally {
      setLoading(false);
    }
  };

  const handleManualInput = () => {
    setError(null);
    
    // Guard: parseCards always returns array, but check anyway
    const parsed = parseCards(rawInput);
    
    // Guard: Array.isArray + length check
    if (!Array.isArray(parsed) || parsed.length !== 13) {
      setError(`Please enter exactly 13 cards. Found ${Array.isArray(parsed) ? parsed.length : 0}.`);
      return;
    }

    const check = BodySchema.safeParse({ mode: 'manual', cards: parsed });
    if (!check.success) {
      setError('Invalid card format. Please use format like: As Kd Qh Js 10c ...');
      return;
    }

    const cardObjects = cardCodesToCards(parsed);
    // Guard: ensure cardObjects is array before setting
    if (Array.isArray(cardObjects)) {
      setCards(cardObjects);
      setError(null);
    } else {
      setError('Failed to parse cards. Please check your input format.');
    }
  };

  const handleRandomHand = async () => {
    try {
      const response = await fetch('/api/src/random-hand');
      if (!response.ok) throw new Error('Failed to generate random hand');
      const data = await response.json();
      setCards(data.cards || []);
      setError(null);
      setResult(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate random hand');
    }
  };

  const addCard = (suit: string, rank: string) => {
    if (cards.length >= 13) {
      setError('Maximum 13 cards allowed');
      return;
    }
    setCards([...cards, { suit, rank }]);
    setError(null);
  };

  const removeCard = (index: number) => {
    setCards(cards.filter((_, i) => i !== index));
    setError(null);
  };

  // Listen for random hand events
  React.useEffect(() => {
    const handleRandomHandGenerated = (event: CustomEvent) => {
      if (event.detail?.cards) {
        setCards(event.detail.cards);
        setError(null);
        setResult(null);
      }
    };

    window.addEventListener('randomHandGenerated', handleRandomHandGenerated as EventListener);
    return () => {
      window.removeEventListener('randomHandGenerated', handleRandomHandGenerated as EventListener);
    };
  }, []);

  return (
    <div className="min-h-screen bg-royal-blue text-light-slate p-8">
      <div className="max-w-6xl mx-auto">
        <h1 className="text-4xl font-bold text-gold-accent mb-8 text-center">
          Binh Xap Sam Analyzer
        </h1>

        {/* Manual Input Section */}
        <div className="bg-navy-blue rounded-lg p-6 mb-6">
          <h2 className="text-2xl font-semibold mb-4">Manual Card Input</h2>
          <div className="mb-4">
            <textarea
              value={rawInput}
              onChange={(e) => setRawInput(e.target.value)}
              placeholder="Enter 13 cards e.g. As Kd Qh Js 10c 9s 8h 7d 6c 5s 4h 3d 2c"
              className="w-full border p-2 rounded text-royal-blue"
              rows={3}
            />
            <button
              onClick={handleManualInput}
              className="mt-2 bg-gold-accent text-royal-blue px-4 py-2 rounded font-semibold hover:bg-yellow-500 transition"
            >
              Parse Cards
            </button>
          </div>
        </div>

        {/* Card Input Section */}
        <div className="bg-navy-blue rounded-lg p-6 mb-6">
          <h2 className="text-2xl font-semibold mb-4">Your Cards ({cards.length}/13)</h2>
          
          <div className="flex gap-2 mb-4 flex-wrap">
            {cards.map((card, index) => (
              <div
                key={index}
                className="bg-white-smoke text-royal-blue px-3 py-2 rounded flex items-center gap-2"
              >
                <span className="font-semibold">{card.rank}{card.suit}</span>
                <button
                  onClick={() => removeCard(index)}
                  className="text-red-500 hover:text-red-700"
                  aria-label="Remove card"
                >
                  ×
                </button>
              </div>
            ))}
          </div>

          <div className="flex gap-4 mb-4">
            <button
              onClick={handleRandomHand}
              className="bg-gold-accent text-royal-blue px-4 py-2 rounded font-semibold hover:bg-yellow-500 transition"
            >
              🎲 Random Hand
            </button>
            <button
              onClick={handleAnalyze}
              disabled={cards.length !== 13 || loading}
              className="bg-green-600 text-white px-6 py-2 rounded font-semibold hover:bg-green-700 disabled:bg-gray-500 disabled:cursor-not-allowed transition"
            >
              {loading ? 'Analyzing...' : 'Analyze Arrangement'}
            </button>
          </div>

          {error && (
            <div className="bg-red-900 text-red-100 p-3 rounded mb-4">
              Error: {error}
            </div>
          )}
        </div>

        {/* Results Section */}
        {result && (
          <div className="bg-navy-blue rounded-lg p-6">
            <h2 className="text-2xl font-semibold mb-4 text-gold-accent">Analysis Results</h2>
            
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
              <div className="bg-royal-blue p-4 rounded">
                <div className="text-sm text-light-slate mb-1">Expected Value</div>
                <div className="text-2xl font-bold text-gold-accent">{result.ev.toFixed(2)}</div>
              </div>
              <div className="bg-royal-blue p-4 rounded">
                <div className="text-sm text-light-slate mb-1">Scoop Probability</div>
                <div className="text-2xl font-bold text-gold-accent">
                  {(result.scoopProbability * 100).toFixed(1)}%
                </div>
              </div>
              <div className="bg-royal-blue p-4 rounded">
                <div className="text-sm text-light-slate mb-1">Confidence</div>
                <div className="text-2xl font-bold text-gold-accent">
                  {(result.confidence * 100).toFixed(1)}%
                </div>
              </div>
            </div>

            {result.shouldSurrender && (
              <div className="bg-red-900 text-red-100 p-4 rounded mb-4">
                ⚠️ Surrender Recommended: {result.surrenderReason || 'Hand strength below threshold'}
              </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-royal-blue p-4 rounded">
                <h3 className="font-semibold mb-2">Front Hand (3 cards)</h3>
                <div className="flex gap-2 flex-wrap">
                  {result.arrangement.front.cards.map((card, i) => (
                    <span key={i} className="bg-white-smoke text-royal-blue px-2 py-1 rounded">
                      {card.rank}{card.suit}
                    </span>
                  ))}
                </div>
              </div>
              <div className="bg-royal-blue p-4 rounded">
                <h3 className="font-semibold mb-2">Middle Hand (5 cards)</h3>
                <div className="flex gap-2 flex-wrap">
                  {result.arrangement.middle.cards.map((card, i) => (
                    <span key={i} className="bg-white-smoke text-royal-blue px-2 py-1 rounded">
                      {card.rank}{card.suit}
                    </span>
                  ))}
                </div>
              </div>
              <div className="bg-royal-blue p-4 rounded">
                <h3 className="font-semibold mb-2">Back Hand (5 cards)</h3>
                <div className="flex gap-2 flex-wrap">
                  {result.arrangement.back.cards.map((card, i) => (
                    <span key={i} className="bg-white-smoke text-royal-blue px-2 py-1 rounded">
                      {card.rank}{card.suit}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <div className="mt-4 text-sm text-light-slate">
              Method: {result.method} | Hand Strength: {result.stats.handStrengthPercentile.toFixed(1)}%
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
