const API_BASE = '/api';

interface AnalyzeOptions {
  explain?: boolean;
  includeEV?: boolean;
  evSamples?: number;
  beam?: {
    backTopK?: number;
    middleTopK?: number;
  };
}

export async function analyzeHand(cards: string[], options: AnalyzeOptions = {}) {
  const response = await fetch(`${API_BASE}/analyze`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      cards,
      ...options,
    }),
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ error: 'Network error' }));
    throw new Error(error.message || error.error || 'Analysis failed');
  }

  return response.json();
}

export async function scoreHands(mine: any, opp: any) {
  const response = await fetch(`${API_BASE}/score`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ mine, opp }),
  });

  if (!response.ok) {
    throw new Error('Scoring failed');
  }

  return response.json();
}
