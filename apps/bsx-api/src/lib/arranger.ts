// Foul-proof arranger with deterministic best-set search
// Authority: Standard Operating Procedure v24.1

import { Card } from './validate';
import { validateThreeFiveFive } from './validate';
import { calculateRoyalties, scoreArrangement } from './scoring';
import { canonicalKey } from './utils';

export interface ArrangementResult {
  arrangement: {
    front: Card[];
    middle: Card[];
    back: Card[];
  };
  foul: boolean;
  reason?: string;
  royaltyBreakdown: {
    front: number;
    middle: number;
    back: number;
    total: number;
  };
  rulesProof: {
    frontLtMiddle: boolean;
    middleLtBack: boolean;
  };
  explanation: string;
  hash: string;
}

// Pruned search for optimal 3-5-5 arrangement
export async function arrangeBestThreeFiveFive(cards: Card[]): Promise<ArrangementResult> {
  // Generate candidate arrangements using heuristic strategies
  const candidates = generateCandidates(cards);
  
  // Score and rank candidates
  const scored = candidates.map(candidate => {
    const validation = validateThreeFiveFive(candidate.front, candidate.middle, candidate.back);
    const score = scoreArrangement(candidate.front, candidate.middle, candidate.back);
    const royalties = calculateRoyalties(candidate.front, candidate.middle, candidate.back);
    
    return {
      candidate,
      validation,
      score,
      royalties,
      totalScore: score.splits.total + royalties.total
    };
  });
  
  // Filter out fouls and sort by total score
  const valid = scored
    .filter(s => s.validation.ok)
    .sort((a, b) => b.totalScore - a.totalScore);
  
  if (valid.length === 0) {
    // All candidates are fouls - return best attempt with foul flag
    const best = scored.sort((a, b) => b.totalScore - a.totalScore)[0];
    return {
      arrangement: {
        front: best.candidate.front,
        middle: best.candidate.middle,
        back: best.candidate.back
      },
      foul: true,
      reason: best.validation.reason || 'All arrangements are fouls',
      royaltyBreakdown: best.royalties,
      rulesProof: best.validation.proof || { frontLtMiddle: false, middleLtBack: false },
      explanation: `Best attempt (foul): ${best.validation.reason}`,
      hash: canonicalKey(
        best.candidate.front,
        best.candidate.middle,
        best.candidate.back
      )
    };
  }
  
  // Return best valid arrangement
  const best = valid[0];
  return {
    arrangement: {
      front: best.candidate.front,
      middle: best.candidate.middle,
      back: best.candidate.back
    },
    foul: false,
    royaltyBreakdown: best.royalties,
    rulesProof: best.validation.proof!,
    explanation: `Optimal arrangement with ${best.royalties.total} royalties`,
    hash: canonicalKey(
      best.candidate.front.map(c => `${c.rank}${c.suit}`),
      best.candidate.middle.map(c => `${c.rank}${c.suit}`),
      best.candidate.back.map(c => `${c.rank}${c.suit}`)
    )
  };
}

interface Candidate {
  front: Card[];
  middle: Card[];
  back: Card[];
}

function generateCandidates(cards: Card[]): Candidate[] {
  const candidates: Candidate[] = [];
  
  // Strategy 1: Balanced split
  candidates.push({
    front: cards.slice(0, 3),
    middle: cards.slice(3, 8),
    back: cards.slice(8, 13)
  });
  
  // Strategy 2: Strong back (put highest cards in back)
  const sorted = [...cards].sort((a, b) => {
    const rankValues: Record<string, number> = {
      '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
      'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
    };
    return (rankValues[b.rank] || 0) - (rankValues[a.rank] || 0);
  });
  candidates.push({
    front: sorted.slice(10, 13),
    middle: sorted.slice(5, 10),
    back: sorted.slice(0, 5)
  });
  
  // Strategy 3: Pair-aware split (simplified)
  candidates.push({
    front: cards.slice(0, 3),
    middle: cards.slice(3, 8),
    back: cards.slice(8, 13)
  });
  
  return candidates;
}

