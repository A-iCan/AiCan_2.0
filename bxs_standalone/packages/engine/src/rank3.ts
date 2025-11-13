import { Card, ThreeEval, ThreeKind } from './types';

export function rank3(cs: Card[]): ThreeEval {
  if (cs.length !== 3) throw new Error('rank3 needs 3 cards');
  const counts = new Map<number, number>();
  cs.forEach(c=>counts.set(c.r, (counts.get(c.r)??0)+1));
  const entries = [...counts.entries()].sort((a,b)=> b[1]-a[1] || b[0]-a[0]);
  if (entries[0][1] === 3) return { kind:'trips', key:[entries[0][0]], groupRank: entries[0][0] };
  if (entries[0][1] === 2) return { kind:'pair', key:[entries[0][0], entries[1][0]], groupRank: entries[0][0] };
  return { kind:'high', key: entries.map(e=>e[0]).sort((a,b)=>b-a) };
}

export function cmp3(a: ThreeEval, b: ThreeEval): number {
  const order: ThreeKind[] = ['high','pair','trips'];
  const ca = order.indexOf(a.kind), cb = order.indexOf(b.kind);
  if (ca !== cb) return Math.sign(ca - cb);
  const la = a.key, lb = b.key;
  for (let i=0;i<Math.max(la.length, lb.length);i++) {
    const d = (la[i] ?? 0) - (lb[i] ?? 0);
    if (d!==0) return Math.sign(d);
  }
  return 0;
}

// For the Front-vs-Middle bridge, derive Middle's best 3-card **class** and its primary **group rank** only.
export function middleAsFrontClass(middle5: Card[]): { kind: 'trips'|'pair'|'high'; groupRank?: number } {
  // compute as if choosing the best 3-card hand class from 5 (but ignore kickers entirely)
  const counts = new Map<number, number>();
  middle5.forEach(c=>counts.set(c.r, (counts.get(c.r)??0)+1));
  const triples = [...counts.entries()].filter(([_,c])=>c>=3).map(([r])=>r).sort((a,b)=>b-a);
  if (triples.length) return { kind:'trips', groupRank: triples[0] };
  const pairs = [...counts.entries()].filter(([_,c])=>c>=2).map(([r])=>r).sort((a,b)=>b-a);
  if (pairs.length) return { kind:'pair', groupRank: pairs[0] };
  return { kind:'high' };
}

