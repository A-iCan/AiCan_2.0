import { ArrangeRequest, Candidate, Card } from '../domain/types';
import { score5, score3, royalties5, royalties3, isFoul } from './scoring';

export function generateCandidates(req: ArrangeRequest): Candidate[] {
  const k = req.k && req.k > 0 ? Math.min(req.k, 10) : 3;

  // Heuristic seed candidates (diversified): pair-split, set-strength, flush-chase…
  const seeds: Candidate[] = [
    heuristicPairSplit(req.cards),
    heuristicSetBack(req.cards),
    heuristicFlushChase(req.cards),
  ].filter(Boolean) as Candidate[];

  // Score (rough) and sort by a composite (royalties – foul penalty + shape bonus)
  const ranked = seeds
    .map(c => {
      const foul = isFoul(c);
      const roy = royalties5(c.back) + royalties5(c.middle) + royalties3(c.front);
      const base = score5(c.back) + score5(c.middle) + score3(c.front);
      const penalty = foul ? 9999 : 0;
      return { ...c, royalties: roy, foul, score_estimate: base - penalty };
    })
    .sort((a, b) => (b.score_estimate! - a.score_estimate!));

  // Deduplicate shapes and cap to k
  const dedup: Candidate[] = [];
  const sig = (c: Candidate) => {
    // Guard clause: ensure cards arrays exist before accessing
    const frontCards = c.front?.cards ?? [];
    const middleCards = c.middle?.cards ?? [];
    const backCards = c.back?.cards ?? [];
    return [...frontCards, ...middleCards, ...backCards].sort().join('');
  };
  const seen = new Set<string>();
  for (const c of ranked) {
    const s = sig(c);
    if (!seen.has(s)) {
      seen.add(s);
      dedup.push(c);
    }
    if (dedup.length >= k) break;
  }

  return dedup;
}

// --- placeholder heuristics (replace with your proven service calls) ---
function heuristicPairSplit(cards: Card[]): Candidate {
  // Guard clause: ensure cards is valid and non-empty
  const validCards = Array.isArray(cards) && cards.length > 0 ? cards : [];
  return {
    front: { cards: validCards.slice(0, 3) },
    middle: { cards: validCards.slice(3, 8) },
    back: { cards: validCards.slice(8, 13) },
    foul: false,
    royalties: 0,
    rationale: 'Pair split seed'
  };
}

function heuristicSetBack(cards: Card[]): Candidate {
  // Guard clause: ensure cards is valid and non-empty
  const validCards = Array.isArray(cards) && cards.length > 0 ? cards : [];
  return {
    front: { cards: validCards.slice(0, 3) },
    middle: { cards: validCards.slice(3, 8) },
    back: { cards: validCards.slice(8, 13) },
    foul: false,
    royalties: 0,
    rationale: 'Strongest set to back'
  };
}

function heuristicFlushChase(cards: Card[]): Candidate {
  // Guard clause: ensure cards is valid and non-empty
  const validCards = Array.isArray(cards) && cards.length > 0 ? cards : [];
  return {
    front: { cards: validCards.slice(0, 3) },
    middle: { cards: validCards.slice(3, 8) },
    back: { cards: validCards.slice(8, 13) },
    foul: false,
    royalties: 0,
    rationale: 'Flush or straight potential'
  };
}

