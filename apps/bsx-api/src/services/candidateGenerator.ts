// Foul-proof candidate generator
// Authority: Standard Operating Procedure v24.1

import { Hand13 } from "../domain/cards";
import { LayOut, ScoredLayout, isFoul, scoreRoyalties } from "./handValidation";
import { enumerateLegalSplits } from "../core/enumerate";
import { rank3, rank5, royaltyFor, compareLane } from "../core/score";

export interface CandidateOpts { maxCandidates: number }

export function generateCandidates(cards: Hand13, opts: CandidateOpts): ScoredLayout[] {
  // Use existing enumeration engine which already filters fouls
  const cardObjects = cards.map(c => ({
    rank: c[0] as any,
    suit: c[1] as any
  }));
  
  const legalSplits = enumerateLegalSplits(cardObjects);
  
  // Convert to ScoredLayout format
  const layouts: ScoredLayout[] = legalSplits.map(split => {
    const layout: LayOut = {
      front: split.front.map(c => `${c.rank}${c.suit}`) as any,
      middle: split.middle.map(c => `${c.rank}${c.suit}`) as any,
      back: split.back.map(c => `${c.rank}${c.suit}`) as any
    };
    
    const rF = rank3(split.front);
    const rM = rank5(split.middle);
    const rB = rank5(split.back);
    
    const royalty = royaltyFor(split.front, "front", rF) + 
                    royaltyFor(split.middle, "middle", rM) + 
                    royaltyFor(split.back, "back", rB);
    
    return {
      ...layout,
      isFoul: false, // enumerateLegalSplits already filters fouls
      royalties: royalty,
      rationale: [`Royalty: ${royalty}`, "Legal split verified"]
    };
  });
  
  // Sort by royalty descending
  layouts.sort((a, b) => b.royalties - a.royalties);
  
  // Return top-k, ensuring no fouls (double-check)
  return layouts
    .filter(l => !isFoul(l))
    .slice(0, Math.max(1, opts.maxCandidates));
}
