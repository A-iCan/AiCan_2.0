import { Arrangement, Card } from './types';
import { rank5, cmp5 } from './rank5';
import { isLegalArrangement } from './legality';

// Generate all 5-card combos indices from n cards
export function combos5(n: number): number[][] {
  const out: number[][] = [];
  for (let a=0;a<n-4;a++) for (let b=a+1;b<n-3;b++) for (let c=b+1;c<n-2;c++) for (let d=c+1; d<n-1; d++) for (let e=d+1; e<n; e++) out.push([a,b,c,d,e]);
  return out;
}

export type BeamParams = { backTopK?: number; middleTopK?: number };

function keyCard(c: Card): string {
  return `${c.r}|${c.s}`;
}

export function enumerateArrangements(cards13: Card[], beam?: BeamParams): Arrangement[] {
  const idx = combos5(13);
  // Rank and keep top-K back candidates by 5-card strength (strongest first)
  const backs = idx.map(ix=> ix.map(i=>cards13[i])).map(cs=>({ cs, r: rank5(cs) }))
                   .sort((a, b) => cmp5(b.r, a.r));
  const backSlice = beam?.backTopK ? backs.slice(0, beam.backTopK) : backs;

  const out: Arrangement[] = [];
  for (const b of backSlice) {
    // remaining 8 for middle
    const used = new Set(b.cs.map(keyCard));
    const rem = cards13.filter(c=>!used.has(keyCard(c)));
    const midIdx = combos5(rem.length);
    const middles = midIdx.map(ix=> ix.map(i=>rem[i])).map(cs=>({ cs, r: rank5(cs) }))
                          .sort((a, b) => cmp5(b.r, a.r));
    const midSlice = beam?.middleTopK ? middles.slice(0, beam.middleTopK) : middles;

    for (const m of midSlice) {
      const used2 = new Set([...b.cs, ...m.cs].map(keyCard));
      const front = cards13.filter(c=>!used2.has(keyCard(c))); // 3 cards
      const arr = { back: b.cs, middle: m.cs, front };
      if (isLegalArrangement(arr)) out.push(arr);
    }
  }
  return out;
}

