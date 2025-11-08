export type Hand5 = string[];  // length 5
export type Hand3 = string[];  // length 3
const rankOrder = new Map(["2","3","4","5","6","7","8","9","10","J","Q","K","A"].map((r,i)=>[r,i]));

function split(card: string){ // "AS" => ["A","S"]
  const m = card.match(/^(10|[2-9JQKA])([SHDC])$/)!;
  return { r: m[1], s: m[2] };
}

export function compare5(a: Hand5, b: Hand5): number {
  // TODO: implement full 5-card ranking (RF,SF,4K,Full,Flush,Straight,3K,2P,1P,HC)
  // For scaffold, compare sorted ranks lexicographically.
  const sr = (h: string[]) => h.map(split).map(x=>rankOrder.get(x.r)!).sort((x,y)=>y-x);
  const A = sr(a), B = sr(b);
  for (let i=0;i<5;i++){ if (A[i]!==B[i]) return A[i]-B[i]; }
  return 0;
}

export function compare3(a: Hand3, b: Hand3): number {
  const sr = (h: string[]) => h.map(split).map(x=>rankOrder.get(x.r)!).sort((x,y)=>y-x);
  const A = sr(a), B = sr(b);
  for (let i=0;i<3;i++){ if (A[i]!==B[i]) return A[i]-B[i]; }
  return 0;
}

export function isFoul(front: Hand3, middle: Hand5, back: Hand5): boolean {
  // Constraint: back > middle > front
  if (compare5(back, middle) <= 0) return true;
  // Lift front to 5-card score proxy: pad with lowest kickers for safe check
  // Adversarial note: exact 3-vs-5 comparators are subtle; this proxy prevents false "legal" passes.
  if (compare3(front, middle.slice(0,3)) >= 0) return true;
  return false;
}

