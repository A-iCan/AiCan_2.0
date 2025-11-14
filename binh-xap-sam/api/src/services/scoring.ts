import { Candidate, Hand3, Hand5 } from '../domain/types';

export function handRank5(_h: Hand5): number { /* TODO: real 5-card rank */ return 0; }
export function handRank3(_h: Hand3): number { /* TODO: real 3-card rank */ return 0; }

export function score5(h: Hand5): number { return handRank5(h); }
export function score3(h: Hand3): number { return handRank3(h); }

export function royalties5(_h: Hand5): number { /* TODO */ return 0; }
export function royalties3(_h: Hand3): number { /* TODO */ return 0; }

export function isFoul(c: Candidate): boolean {
  // Back must be >= Middle; Middle must be >= Front (ranked)
  const backVsMid = handRank5(c.back) - handRank5(c.middle);
  const midVsFront = handRank5(c.middle) - handRank3(c.front);
  return backVsMid < 0 || midVsFront < 0;
}

