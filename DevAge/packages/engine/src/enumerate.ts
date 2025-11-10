import { Arrangement, Card, FiveKind } from './types';
import { rank5 } from './rank5';
import { isLegalArrangement } from './legality';

function getKindOrder(k: FiveKind): number {
  const order: FiveKind[] = ['high','pair','two_pair','trips','straight','flush','full_house','four','straight_flush'];
  return order.indexOf(k);
}

// Generate all 5-card combos indices from n cards
export function combos5(n: number): number[][] {
  const out: number[][] = [];
  for (let a=0;a<n-4;a++) for (let b=a+1;b<n-3;b++) for (let c=b+1;c<n-2;c++) for (let d=c+1; d<n-1; d++) for (let e=d+1; e<n; e++) out.push([a,b,c,d,e]);
  return out;
}

export type BeamParams = { backTopK?: number; middleTopK?: number };

function compareKey(a:number[], b:number[]): number {
  for (let i=0;i<Math.max(a.length,b.length);i++){
    const d=(a[i]??0)-(b[i]??0); if (d!==0) return d>0?1:-1;
  }
  return 0;
}

export function enumerateArrangements(cards13: Card[], beam?: BeamParams): Arrangement[] {
  const idx = combos5(13);
  // Rank and keep top-K back candidates by 5-card strength
  const backs = idx.map(ix=> ix.map(i=>cards13[i])).map(cs=>({ cs, r: rank5(cs) }))
                   .sort((a,b)=> {
                     const kindOrderA = getKindOrder(a.r.kind);
                     const kindOrderB = getKindOrder(b.r.kind);
                     if (kindOrderA !== kindOrderB) return kindOrderB - kindOrderA;
                     return compareKey(b.r.key, a.r.key);
                   });
  const backSlice = beam?.backTopK ? backs.slice(0, beam.backTopK) : backs;

  const out: Arrangement[] = [];
  for (const b of backSlice) {
    // remaining 8 for middle
    const used = new Set(b.cs.map(c=>`${c.r}${c.s}`));
    const rem = cards13.filter(c=>!used.has(`${c.r}${c.s}`));
    const midIdx = combos5(rem.length);
    const middles = midIdx.map(ix=> ix.map(i=>rem[i])).map(cs=>({ cs, r: rank5(cs) }))
                          .sort((a,b)=> {
                            const kindOrderA = getKindOrder(a.r.kind);
                            const kindOrderB = getKindOrder(b.r.kind);
                            if (kindOrderA !== kindOrderB) return kindOrderB - kindOrderA;
                            return compareKey(b.r.key, a.r.key);
                          });
    const midSlice = beam?.middleTopK ? middles.slice(0, beam.middleTopK) : middles;

    for (const m of midSlice) {
      const used2 = new Set([...b.cs, ...m.cs].map(c=>`${c.r}${c.s}`));
      const front = cards13.filter(c=>!used2.has(`${c.r}${c.s}`)); // 3 cards
      const arr = { back: b.cs, middle: m.cs, front };
      if (isLegalArrangement(arr)) out.push(arr);
    }
  }
  return out;
}

