import { parse13 } from '@bxz/engine/cards';
import { enumerateArrangements } from '@bxz/engine/enumerate';
import { Arrangement, Card } from '@bxz/engine/types';

export interface AnalyzeTask {
  cards: Card[];
  beam?: { backTopK?: number; middleTopK?: number };
}

export interface AnalyzeResult {
  count: number;
  best: Arrangement;
  legal: boolean;
}

export function analyzeWorker(task: AnalyzeTask): AnalyzeResult {
  const { cards, beam } = task;
  const cands = enumerateArrangements(cards, beam ?? { backTopK: 80, middleTopK: 80 });
  
  if (cands.length === 0) {
    throw new Error('NO_LEGAL_ARRANGEMENTS');
  }
  
  // Select best by simple royalty+row strength proxy (lexicographically strongest)
  const best = cands[0];
  
  // Import dynamically to avoid circular dependencies
  const { isLegalArrangement } = require('@bxz/engine/legality');
  
  return {
    count: cands.length,
    best,
    legal: isLegalArrangement(best)
  };
}

