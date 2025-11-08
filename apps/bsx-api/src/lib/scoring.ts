// Scoring and royalty calculation
// Authority: Standard Operating Procedure v24.1

import { Card } from './validate';

export interface ScoreResult {
  splits: {
    front: number;
    middle: number;
    back: number;
    total: number;
  };
  royalties: {
    front: number;
    middle: number;
    back: number;
    total: number;
  };
}

// Score arrangement (simplified - full implementation would use proper Chinese Poker rules)
export function scoreArrangement(
  front: Card[],
  middle: Card[],
  back: Card[]
): ScoreResult {
  const frontScore = scoreHand3(front);
  const middleScore = scoreHand5(middle);
  const backScore = scoreHand5(back);
  
  return {
    splits: {
      front: frontScore,
      middle: middleScore,
      back: backScore,
      total: frontScore + middleScore + backScore
    },
    royalties: calculateRoyalties(front, middle, back)
  };
}

function scoreHand3(cards: Card[]): number {
  // Simplified: sum of card values
  const rankValues: Record<string, number> = {
    '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
    'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
  };
  return cards.reduce((sum, card) => sum + (rankValues[card.rank] || 0), 0);
}

function scoreHand5(cards: Card[]): number {
  // Simplified: sum of card values
  const rankValues: Record<string, number> = {
    '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
    'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
  };
  return cards.reduce((sum, card) => sum + (rankValues[card.rank] || 0), 0);
}

export function calculateRoyalties(
  front: Card[],
  middle: Card[],
  back: Card[]
): { front: number; middle: number; back: number; total: number } {
  // Simplified royalty calculation
  // Full implementation would check for:
  // Front: pair of aces, three of a kind
  // Middle: flush, straight, full house, four of a kind, straight flush, royal flush
  // Back: flush, straight, full house, four of a kind, straight flush, royal flush
  
  let frontRoyalty = 0;
  let middleRoyalty = 0;
  let backRoyalty = 0;
  
  // Check for pair of aces in front
  const frontRanks = front.map(c => c.rank);
  if (frontRanks.filter(r => r === 'A').length >= 2) {
    frontRoyalty = 1;
  }
  
  // Check for three of a kind in front
  const frontRankCounts: Record<string, number> = {};
  frontRanks.forEach(r => { frontRankCounts[r] = (frontRankCounts[r] || 0) + 1; });
  if (Object.values(frontRankCounts).some(count => count >= 3)) {
    frontRoyalty = Math.max(frontRoyalty, 3);
  }
  
  // Simplified: check for flush in middle/back
  const middleSuits = middle.map(c => c.suit);
  const backSuits = back.map(c => c.suit);
  if (new Set(middleSuits).size === 1) {
    middleRoyalty = 2; // Flush
  }
  if (new Set(backSuits).size === 1) {
    backRoyalty = 2; // Flush
  }
  
  return {
    front: frontRoyalty,
    middle: middleRoyalty,
    back: backRoyalty,
    total: frontRoyalty + middleRoyalty + backRoyalty
  };
}

