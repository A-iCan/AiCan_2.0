import { Card, Rank, Suit, Strength5, Strength3 } from './types.js';

const RANK_MAP: Record<string, Rank> = {
  '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
};

export function parse(card: Card): {r: Rank, s: Suit} {
  const r = RANK_MAP[card[0]];
  const s = card[1] as Suit;
  return { r, s };
}

function countsByRank(cards: Card[]): Map<Rank, number> {
  const map = new Map<Rank, number>();
  for (const c of cards) {
    const {r} = parse(c);
    map.set(r, (map.get(r) ?? 0) + 1);
  }
  return map;
}

function countsBySuit(cards: Card[]): Map<Suit, number> {
  const map = new Map<Suit, number>();
  for (const c of cards) {
    const {s} = parse(c);
    map.set(s, (map.get(s) ?? 0) + 1);
  }
  return map;
}

function isStraight(sortedRanksDesc: Rank[]): {ok: boolean, high?: Rank} {
  const uniq = Array.from(new Set(sortedRanksDesc)).sort((a,b)=>b-a);
  if (uniq.length < 5) return {ok: false};
  
  // Standard straights
  for (let i=0; i<=uniq.length-5; i++){
    const w = uniq.slice(i, i+5);
    if (w[0] - w[4] === 4) return {ok: true, high: w[0]};
  }
  
  // Wheel (A-2-3-4-5)
  if (uniq.includes(14) && uniq.includes(5) && uniq.includes(4) && uniq.includes(3) && uniq.includes(2)) {
    return {ok: true, high: 5 as Rank}; // Ace plays low, 5 is high card
  }
  return {ok: false};
}

export function rank5(cards: Card[]): Strength5 {
  if (cards.length !== 5) throw new Error('rank5 expects 5 cards');
  const rs = cards.map(parse).map(x=>x.r).sort((a,b)=>b-a);
  const ss = cards.map(parse).map(x=>x.s);
  const byR = countsByRank(cards);
  const byS = countsBySuit(cards);

  const isFlush = Array.from(byS.values()).some(v=>v===5);
  const st = isStraight(rs);

  if (isFlush && st.ok) return {cat: 8, key: [st.high!], kind: 'straight_flush'};

  const groups = Array.from(byR.entries()).sort((a,b)=>{
    if (b[1] !== a[1]) return b[1]-a[1]; // Sort by count desc
    return b[0]-a[0]; // Then by rank desc
  });
  const counts = groups.map(g=>g[1]);
  const ranks  = groups.map(g=>g[0]);

  if (counts[0]===4) return {cat: 7, key: [ranks[0], ranks[1]], kind: 'four'};
  if (counts[0]===3 && counts[1]===2) return {cat: 6, key: [ranks[0], ranks[1]], kind: 'full_house'};
  if (isFlush) {
    const k = cards.map(parse).map(x=>x.r).sort((a,b)=>b-a);
    return {cat: 5, key: k, kind: 'flush'};
  }
  if (st.ok) return {cat: 4, key: [st.high!], kind: 'straight'};
  if (counts[0]===3) {
    const kickers = ranks.slice(1).sort((a,b)=>b-a);
    return {cat: 3, key: [ranks[0], ...kickers], kind: 'trips'};
  }
  if (counts[0]===2 && counts[1]===2) {
    const hi = Math.max(ranks[0], ranks[1]);
    const lo = Math.min(ranks[0], ranks[1]);
    const kicker = ranks[2];
    return {cat: 2, key: [hi, lo, kicker], kind: 'two_pair'};
  }
  if (counts[0]===2) {
    const kickers = ranks.slice(1).sort((a,b)=>b-a);
    return {cat: 1, key: [ranks[0], ...kickers], kind: 'pair'};
  }
  
  const k = cards.map(parse).map(x=>x.r).sort((a,b)=>b-a);
  return {cat: 0, key: k, kind: 'high'};
}

export function rank3(cards: Card[]): Strength3 {
  if (cards.length !== 3) throw new Error('rank3 expects 3 cards');
  const byR = countsByRank(cards);
  const groups = Array.from(byR.entries()).sort((a,b)=>{
    if (b[1] !== a[1]) return b[1]-a[1];
    return b[0]-a[0];
  });
  const counts = groups.map(g=>g[1]);
  const ranks  = groups.map(g=>g[0]);

  if (counts[0]===3) return {cat: 2, key: [ranks[0]], kind: 'trips'};
  if (counts[0]===2) return {cat: 1, key: [ranks[0], ranks[1]], kind: 'pair'};
  return {cat: 0, key: ranks.sort((a,b)=>b-a), kind: 'high'};
}

// Lexicographical comparison functions
export function cmp5(a: Strength5, b: Strength5): number {
  if (a.cat !== b.cat) return a.cat - b.cat;
  const n = Math.max(a.key.length, b.key.length);
  for (let i=0; i<n; i++){
    const ai = a.key[i] ?? 0, bi = b.key[i] ?? 0;
    if (ai !== bi) return ai - bi;
  }
  return 0;
}

export function cmp3(a: Strength3, b: Strength3): number {
  if (a.cat !== b.cat) return a.cat - b.cat;
  const n = Math.max(a.key.length, b.key.length);
  for (let i=0; i<n; i++){
    const ai = a.key[i] ?? 0, bi = b.key[i] ?? 0;
    if (ai !== bi) return ai - bi;
  }
  return 0;
}
