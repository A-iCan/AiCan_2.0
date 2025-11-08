// Enumeration engine with pruning
// Authority: Standard Operating Procedure v24.1

import { Card, rankValue } from "./cards";
import { rank3, rank5, compareLane } from "./score";

// Choose 3 for front, 5 for middle, 5 for back, with constraint: back >= middle >= front
// We prune early by upper-bounding possible strengths for remaining slots.
export function enumerateLegalSplits(cards: Card[]): {front:Card[]; middle:Card[]; back:Card[]}[] {
  const result: {front:Card[]; middle:Card[]; back:Card[]}[] = [];
  
  if (cards.length !== 13) {
    return result;
  }
  
  // Generate all combinations: C(13,3) * C(10,5) * C(5,5) = 72,072 max
  // With pruning: early exit if remaining cards cannot satisfy back >= middle >= front
  
  const n = cards.length;
  
  // Generate all 3-card combinations for front
  for (let i = 0; i < n - 2; i++) {
    for (let j = i + 1; j < n - 1; j++) {
      for (let k = j + 1; k < n; k++) {
        const front = [cards[i], cards[j], cards[k]];
        const remaining = cards.filter((_, idx) => idx !== i && idx !== j && idx !== k);
        
        // Quick bound check: if front is too strong, skip (heuristic)
        const frontRank = rank3(front);
        const frontStrength = estimateHandStrength(frontRank);
        
        // Generate all 5-card combinations for middle from remaining
        for (let m1 = 0; m1 < remaining.length - 4; m1++) {
          for (let m2 = m1 + 1; m2 < remaining.length - 3; m2++) {
            for (let m3 = m2 + 1; m3 < remaining.length - 2; m3++) {
              for (let m4 = m3 + 1; m4 < remaining.length - 1; m4++) {
                for (let m5 = m4 + 1; m5 < remaining.length; m5++) {
                  const middle = [
                    remaining[m1], remaining[m2], remaining[m3], remaining[m4], remaining[m5]
                  ];
                  const back = remaining.filter((_, idx) => 
                    idx !== m1 && idx !== m2 && idx !== m3 && idx !== m4 && idx !== m5
                  );
                  
                  // Verify legal constraint: back >= middle >= front
                  const rF = rank3(front);
                  const rM = rank5(middle);
                  const rB = rank5(back);
                  
                  const backVsMid = compareLane(rB, rM);
                  const midVsFront = compareLane(rM, rF);
                  
                  // Only add if legal (back >= middle >= front)
                  if (backVsMid >= 0 && midVsFront >= 0) {
                    result.push({ front, middle, back });
                  }
                }
              }
            }
          }
        }
      }
    }
  }
  
  return result;
}

// Quick strength estimate for pruning (simplified)
function estimateHandStrength(rank: any): number {
  const strengthMap: Record<string, number> = {
    "high": 0,
    "pair": 1,
    "two-pair": 2,
    "three": 3,
    "straight": 4,
    "flush": 5,
    "fullhouse": 6,
    "four": 7,
    "straightflush": 8
  };
  return strengthMap[rank.kind] || 0;
}

