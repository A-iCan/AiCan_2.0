import { CacheService } from './CacheService.js';

// This type must match the backend response
export type AnalyzeResponse = {
  ok: boolean;
  best: { back: string[]; mid: string[]; front: string[] };
  rules: { perHandPoint: number; scoopBonus: number };
  explanation?: string;
};

export async function analyzeHand(cards: string[], explain = true): Promise<AnalyzeResponse> {
  const key = `analyze:${cards.slice().sort().join('-')}:${explain}`;
  
  // 1. Check cache first
  const cached = CacheService.get<AnalyzeResponse>(key);
  if (cached) return cached;

  // 2. Call our own secure backend
  const resp = await fetch('/api/analyze-hand', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ cards, explain })
  });

  if (!resp.ok) {
    const errData = await resp.json().catch(() => ({}));
    throw new Error(errData.details || 'Analysis failed');
  }

  const data = await resp.json();
  
  // 3. Store in cache
  CacheService.set(key, data, 24 * 60 * 60 * 1000); // 1 day cache
  
  return data;
}

