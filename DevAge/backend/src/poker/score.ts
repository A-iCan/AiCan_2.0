import { Card, Rules, Rank } from './types.js';
import { rank5, rank3, cmp5, cmp3 } from './rank.js';

export function respectsOrdering(back: Card[], middle: Card[], front: Card[]): boolean {
  const rb = rank5(back);
  const rm = rank5(middle);
  const rf = rank3(front);

  // 1. Back >= Middle (5-card vs 5-card)
  if (cmp5(rb, rm) < 0) return false;
  
  // 2. Middle >= Front (5-card vs 3-card)
  // In Binh Xap Xam, a 5-card hand is always > 3-card hand *unless*
  // the 3-card hand is Trips, which must be compared.
  if (rf.cat === 2) { // Front is Trips
    // Middle must be Trips or better (cat >= 3)
    // Or if Middle is also Trips (cat 3), it must be higher rank
    if (rm.cat < 3) return false;
    if (rm.cat === 3 && cmp5(rm, {cat: 3, key: rf.key, kind: 'trips'}) < 0) return false;
  }
  // If Front is Pair (cat 1), Middle must be Pair or better (cat >= 1)
  if (rf.cat === 1) {
    if (rm.cat < 1) return false;
    if (rm.cat === 1 && cmp5(rm, {cat: 1, key: rf.key, kind: 'pair'}) < 0) return false;
  }
  // If Front is High Card (cat 0), Middle is always >= (cat >= 0)
  
  return true;
}

export function handWinPoints5(a: Card[], b: Card[], perHandPoint: number): number {
  const d = cmp5(rank5(a), rank5(b));
  return d > 0 ? perHandPoint : d < 0 ? -perHandPoint : 0;
}

export function handWinPoints3(a: Card[], b: Card[], perHandPoint: number): number {
  const d = cmp3(rank3(a), rank3(b));
  return d > 0 ? perHandPoint : d < 0 ? -perHandPoint : 0;
}

export function royalties(back: Card[], middle: Card[], front: Card[], rules: Rules): number {
  let r = 0;
  const f = rank3(front);
  if (f.kind === 'trips') {
    const tripRank = f.key[0] as Rank;
    r += rules.frontTripsRoyalty[tripRank] ?? 0;
  }
  r += (rules.backRoyalties?.(rank5(back).kind) ?? 0);
  r += (rules.middleRoyalties?.(rank5(middle).kind) ?? 0);
  return r;
}

export function scoreVsOpponent(
  myBack: Card[], myMid: Card[], myFront: Card[],
  oppBack: Card[], oppMid: Card[], oppFront: Card[],
  rules: Rules
): number {
  const pBack = handWinPoints5(myBack, oppBack, rules.perHandPoint);
  const pMid  = handWinPoints5(myMid,  oppMid,  rules.perHandPoint);
  const pFront= handWinPoints3(myFront,oppFront,rules.perHandPoint);
  
  let sum = pBack + pMid + pFront + royalties(myBack, myMid, myFront, rules);
  
  const myAll = (pBack > 0 && pMid > 0 && pFront > 0);
  const oppAll= (pBack < 0 && pMid < 0 && pFront < 0);
  
  if (rules.scoopBonus > 0) {
    if (myAll) sum += rules.scoopBonus;
    if (oppAll) sum -= rules.scoopBonus;
  }
  return sum;
}
