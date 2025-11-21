import { parse13 } from '@bxz/engine/cards';
import { enumerateArrangements } from '@bxz/engine/enumerate';
import { isLegalArrangement } from '@bxz/engine/legality';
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

function analyzeWorker(task: AnalyzeTask): AnalyzeResult {
  const { cards, beam } = task;
  // Full enumeration (beam params ignored for backward compatibility)
  const cands = enumerateArrangements(cards);
  
  if (cands.length === 0) {
    throw new Error('NO_LEGAL_ARRANGEMENTS');
  }
  
  // Select best by simple royalty+row strength proxy (lexicographically strongest)
  // TODO: Implement proper scoring-based selection (royalties + row strength)
  const best = cands[0];
  
  return {
    count: cands.length,
    best,
    legal: isLegalArrangement(best)
  };
}

// Explicit default export for Piscina compatibility (BUG-API-01 fix)
export default analyzeWorker;
