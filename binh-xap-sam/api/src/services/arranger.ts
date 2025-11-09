// api/src/services/arranger.ts

// EV-driven arranger for Binh Xap Xam / Capsa Susun

// - Generates candidate 3/5/5 arrangements
// - Ranks by Monte-Carlo EV vs. sampled opponents
// - Uses Two-Plus-Two evaluator via `poker-evaluator`
// - Royalties are data-driven and foul-safe

/* eslint-disable @typescript-eslint/no-use-before-define */
import PokerEvaluator = require('poker-evaluator');

export type Card = string;      // "AH", "Kd", etc. Case-insensitive
export type Hand3 = { cards: Card[] }; // 3 cards
export type Hand5 = { cards: Card[] }; // 5 cards

export type Candidate = {
  front: Hand3; middle: Hand5; back: Hand5;
  foul: boolean;
  royalties: number;
  score_estimate?: number; // composite (for tie-break)
  ev?: number;             // Monte-Carlo EV vs. N opponents
  rationale?: string;
};

export type Rules = {
  // Standard Chinese/OFC royalties (can swap per room)
  topPairs: Record<string, number>;     // "66"->1 ... "AA"->9
  topTrips: Record<string, number>;     // "222"->10 ... "AAA"->22
  mid: { straight: number; flush: number; fullhouse: number; quads: number; straightflush: number; royal: number; trips?: number };
  back: { straight: number; flush: number; fullhouse: number; quads: number; straightflush: number; royal: number };
  scoopBonus?: number;                  // usually 3
};

// DEFAULT ROYALTIES — widely used table (WSOP/GN / common OFC)
export const DEFAULT_RULES: Rules = {
  topPairs: { "66":1, "77":2, "88":3, "99":4, "TT":5, "JJ":6, "QQ":7, "KK":8, "AA":9 },
  topTrips: { "222":10,"333":11,"444":12,"555":13,"666":14,"777":15,"888":16,"999":17,"TTT":18,"JJJ":19,"QQQ":20,"KKK":21,"AAA":22 },
  mid: { straight:4, flush:8, fullhouse:12, quads:20, straightflush:30, royal:50, trips:2 },
  back:{ straight:2, flush:4, fullhouse:6,  quads:10, straightflush:15, royal:25 },
  scoopBonus: 3
};

// ===== Public API ============================================================
export function generateCandidatesEV(
  thirteen: Card[],
  k = 5,
  sims = 1500,
  opponents = 1,
  rules: Rules = DEFAULT_RULES,
  randomSeed?: number
): Candidate[] {
  const deckOK = validate13(thirteen);
  if (!deckOK.valid) throw new Error(`Invalid 13-card input: ${deckOK.reason}`);

  // Step 1: build candidate splits (guided search)
  const raw = generateCandidates(thirteen, 12 /*beamBack*/, 12 /*beamMid*/);

  // Step 2: score royalties & foul quickly (static)
  for (const c of raw) {
    c.foul = isFoul(c.front, c.middle, c.back);
    c.royalties = royaltiesTotal(c, rules);
    c.score_estimate = c.royalties + (c.foul ? -1000 : 0); // coarse prior
  }

  // Step 3: take the top-N by static prior, then EV-rank via Monte-Carlo
  const shortlist = raw
    .sort((a,b)=>(b.score_estimate??-1)-(a.score_estimate??-1))
    .slice(0, Math.max(k*3, 12));

  const rng = seed(randomSeed ?? Date.now());
  for (const cand of shortlist) {
    cand.ev = estimateEV(thirteen, cand, opponents, sims, rules, rng);
  }

  // Step 4: pick top-k by EV, with deterministic tie-breakers
  return shortlist
    .sort((a,b)=>{
      const dv = (b.ev??-1)-(a.ev??-1);
      if (Math.abs(dv) > 1e-9) return dv;
      // tie-breaker: higher royalties, then fewer fouls, then lexicographic
      const dr = (b.royalties)-(a.royalties);
      if (dr) return dr;
      if (a.foul !== b.foul) return a.foul ? 1 : -1;
      return handKey(b).localeCompare(handKey(a));
    })
    .slice(0, k);
}

// ===== Candidate generation (beam search over 5-card choices) ===============
export function generateCandidates(thirteen: Card[], beamBack=20, beamMid=20): Candidate[] {
  const cards = normAll(thirteen);
  // Enumerate all 5-card combos (C(13,5)=1287); keep top-N for back by rank.
  const all5 = kCombinations(cards, 5);
  const scored5 = all5.map(c=>({cards:c, value: rank5(c)}))
                      .sort((a,b)=>b.value - a.value)
                      .slice(0, beamBack);

  const out: Candidate[] = [];
  for (const back of scored5) {
    const rem8 = diff(cards, back.cards);
    const mid5s = kCombinations(rem8, 5)
      .map(c=>({cards:c, value: rank5(c)}))
      .sort((a,b)=>b.value - a.value)
      .slice(0, beamMid);

    for (const mid of mid5s) {
      const front3 = diff(rem8, mid.cards);
      const cand: Candidate = {
        front: {cards: front3.slice(0,3)},
        middle:{cards: mid.cards},
        back:  {cards: back.cards},
        foul: false, royalties: 0
      };
      // de-dup by shape + exact sets
      out.push(cand);
    }
  }
  return dedupeByShape(out);
}

// ===== EV simulation =========================================================
export function estimateEV(
  hero13: Card[],
  hero: Candidate,
  opponents=1,
  sims=1000,
  rules: Rules = DEFAULT_RULES,
  rng = seed(Date.now())
): number {
  if (hero.foul) return -9999; // never choose a guaranteed foul
  // Precompute hero row ranks & royalties
  const heroRows = rowsEval(hero, rules);

  let total = 0;
  for (let i=0;i<sims;i++){
    // sample opp 13 from remaining deck
    const opp13 = sampleOpponent13(hero13, rng);
    // opponent arrangement: mirror our generator but lighter beams
    const oppCand = generateCandidates(opp13, 8, 8)
      .map(c => {
        c.foul = isFoul(c.front, c.middle, c.back);
        c.royalties = royaltiesTotal(c, rules);
        c.score_estimate = c.royalties + (c.foul? -1000:0);
        return c;
      })
      .sort((a,b)=>(b.score_estimate??-1)-(a.score_estimate??-1))[0];

    const oppRows = rowsEval(oppCand, rules);
    total += headToHead(heroRows, oppRows, rules);
  }
  // for multi-opponent tables, EV scales linearly by expectation vs 1 opp
  return total * (opponents ? (1/opponents) : 1);
}

type RowsEval = {
  foul: boolean;
  front: { value: number; cat: 'HIGH'|'PAIR'|'TRIPS'; royalties: number; };
  middle:{ value: number; cat5: number; royalties: number; };
  back:  { value: number; cat5: number; royalties: number; };
  scoopBonus?: number;
};

function rowsEval(c: Candidate, rules: Rules): RowsEval {
  const foul = isFoul(c.front, c.middle, c.back);
  return {
    foul,
    front: { value: rank3(c.front.cards), cat: cat3(c.front.cards), royalties: foul?0:royalties3(c.front.cards, rules) },
    middle:{ value: rank5(c.middle.cards), cat5: cat5(c.middle.cards), royalties: foul?0:royalties5(c.middle.cards, rules, 'mid') },
    back:  { value: rank5(c.back.cards),   cat5: cat5(c.back.cards),   royalties: foul?0:royalties5(c.back.cards,   rules, 'back') },
    scoopBonus: rules.scoopBonus ?? 3
  };
}

// Return hero net points for 1 opponent (rows + scoop + royalties)
function headToHead(h: RowsEval, v: RowsEval, rules: Rules): number {
  if (h.foul && v.foul) return 0;        // both foul -> wash
  if (h.foul) return -(3 + v.front.royalties + v.middle.royalties + v.back.royalties);
  if (v.foul) return +(3 + h.front.royalties + h.middle.royalties + h.back.royalties);

  let pts = 0;
  pts += compare(h.back.value,   v.back.value)   > 0 ? 1 : (compare(h.back.value,v.back.value)<0 ? -1 : 0);
  pts += compare(h.middle.value, v.middle.value) > 0 ? 1 : (compare(h.middle.value,v.middle.value)<0 ? -1 : 0);
  pts += compare3(h.front.value, v.front.value)  > 0 ? 1 : (compare3(h.front.value,v.front.value)<0 ? -1 : 0);

  if (pts === 3) pts += rules.scoopBonus ?? 3;
  if (pts === -3) pts -= rules.scoopBonus ?? 3;

  // add royalties (don't cancel if both have them)
  pts += (h.front.royalties + h.middle.royalties + h.back.royalties);
  pts -= (v.front.royalties + v.middle.royalties + v.back.royalties);
  return pts;
}

// ===== Scoring, royalties, foul =============================================
export function isFoul(front: Hand3, middle: Hand5, back: Hand5): boolean {
  const f = cat3(front.cards);           // HIGH < PAIR < TRIPS
  const m = cat5(middle.cards);          // 0..8
  const b = cat5(back.cards);
  // Require: back >= middle >= front (category-wise)
  const fIdx = f === 'HIGH' ? 0 : (f === 'PAIR' ? 1 : 3); // TRIPS outranks PAIR
  if (m < fIdx) return true;
  if (b < m)    return true;
  return false;
}

export function royalties3(cards: Card[], rules: Rules): number {
  const [cat, key] = topKey(cards);
  if (cat === 'PAIR') {
    const pts = rules.topPairs[key as keyof typeof rules.topPairs];
    return pts ?? 0;
  }
  if (cat === 'TRIPS') {
    const pts = rules.topTrips[key as keyof typeof rules.topTrips];
    return pts ?? 0;
  }
  return 0;
}

export function royalties5(cards: Card[], rules: Rules, row: 'mid'|'back'): number {
  const hand = PokerEvaluator.evalHand(toPE(cards));
  // map evaluator handName -> royalties
  const name = hand.handName.toLowerCase();
  const table = row === 'mid' ? rules.mid : rules.back;
  if (name.includes('royal'))   return table.royal ?? 0;
  if (name.includes('straight flush')) return table.straightflush ?? 0;
  if (name.includes('four of a kind')) return table.quads ?? 0;
  if (name.includes('full house'))     return table.fullhouse ?? 0;
  if (name.includes('flush'))          return table.flush ?? 0;
  if (name.includes('straight'))      return table.straight ?? 0;
  if (row==='mid' && name.includes('three of a kind')) return table.trips ?? 0;
  return 0;
}

export function royaltiesTotal(c: Candidate, rules: Rules): number {
  if (c.foul) return 0;
  return royalties3(c.front.cards, rules)
    + royalties5(c.middle.cards, rules, 'mid')
    + royalties5(c.back.cards,   rules, 'back');
}

// 5-card rank (higher is better)
export function rank5(cards: Card[]): number {
  return PokerEvaluator.evalHand(toPE(cards)).value;
}

// 3-card rank: evaluator respects 3-card rules (high/pair/trips only)
export function rank3(cards: Card[]): number {
  return PokerEvaluator.evalHand(toPE(cards)).value;
}

// categories
function cat5(cards: Card[]): number {
  // map to ordinal 0..8 using evaluator's handType
  // 1: high card, 2: pair, 3: two pair, 4: trips, 5: straight, 6: flush, 7: full house, 8: quads, 9: straight flush
  const t = PokerEvaluator.evalHand(toPE(cards)).handType;
  return t-1;
}
function cat3(cards: Card[]): 'HIGH'|'PAIR'|'TRIPS' {
  const res = PokerEvaluator.evalHand(toPE(cards)).handName.toLowerCase();
  if (res.includes('three')) return 'TRIPS';
  if (res.includes('pair'))  return 'PAIR';
  return 'HIGH';
}

// comparisons
const compare = (a:number,b:number)=> (a===b?0:(a>b?1:-1));
const compare3 = compare;

// ===== Utilities =============================================================
function toPE(cards: Card[]): string[] {
  // "AH" => "As" ; "Kd" => "Kd" (already ok); evaluator expects 'As','Kd','Tc', etc.
  return cards.map(c=>{
    const s = c.trim();
    const r = s[0].toUpperCase();
    const suit = s[1].toLowerCase();
    const suitMap: Record<string,string> = { 'S':'s','H':'h','D':'d','C':'c' };
    return `${r}${suitMap[suit.toUpperCase()] ?? suit}`;
  });
}

function normAll(cards: Card[]): Card[] {
  return cards.map(c => c.trim().toUpperCase());
}

function kCombinations<T>(arr:T[], k:number): T[][] {
  const res:T[][] = [];
  const n = arr.length;
  const comb = new Array(k).fill(0).map((_,i)=>i);
  const pick = () => res.push(comb.map(i=>arr[i]));
  pick();
  while (true) {
    let i = k-1;
    while (i>=0 && comb[i] === i+n-k) i--;
    if (i<0) break;
    comb[i]++;
    for (let j=i+1;j<k;j++) comb[j]=comb[j-1]+1;
    pick();
  }
  return res;
}

function diff<T>(a:T[], b:T[]): T[] {
  const set = new Map<T, number>();
  for (const x of a) set.set(x, (set.get(x)??0)+1);
  for (const x of b) set.set(x, (set.get(x)??0)-1);
  const out:T[] = [];
  for (const [x,c] of set) for (let i=0;i<(c??0);i++) out.push(x);
  return out;
}

function handKey(c: Candidate): string {
  const f = [...c.front.cards].sort().join('');
  const m = [...c.middle.cards].sort().join('');
  const b = [...c.back.cards].sort().join('');
  return `${f}|${m}|${b}`;
}

function dedupeByShape(list: Candidate[]): Candidate[] {
  const seen = new Set<string>();
  const out: Candidate[] = [];
  for (const c of list) {
    const k = handKey(c);
    if (!seen.has(k)) { seen.add(k); out.push(c); }
  }
  return out;
}

function validate13(cards: Card[]): {valid:boolean; reason?:string} {
  if (cards.length !== 13) return {valid:false, reason:'must have exactly 13 cards'};
  const seen = new Set(cards.map(c=>c.trim().toUpperCase()));
  if (seen.size !== 13) return {valid:false, reason:'duplicate cards'};
  const okRank = new Set(['2','3','4','5','6','7','8','9','T','J','Q','K','A']);
  const okSuit = new Set(['S','H','D','C']);
  for (const c of seen) {
    if (c.length!==2 || !okRank.has(c[0]) || !okSuit.has(c[1])) {
      return {valid:false, reason:`invalid card: ${c}`};
    }
  }
  return {valid:true};
}

function topKey(cards: Card[]): ['PAIR'|'TRIPS'|'HIGH', string?] {
  const r = cards.map(c=>c[0].toUpperCase()).sort();
  if (r[0]===r[1] && r[1]===r[2]) return ['TRIPS', `${r[0]}${r[1]}${r[2]}`.replace('10','T')];
  if (r[0]===r[1]) return ['PAIR', `${r[0]}${r[1]}`.replace('10','T')];
  if (r[1]===r[2]) return ['PAIR', `${r[1]}${r[2]}`.replace('10','T')];
  return ['HIGH', undefined];
}

// Opponent sampling (uniform from remaining deck)
const FULL_DECK: Card[] = (() => {
  const ranks = ['2','3','4','5','6','7','8','9','T','J','Q','K','A'];
  const suits = ['S','H','D','C'];
  const d: Card[] = [];
  for (const r of ranks) for (const s of suits) d.push(`${r}${s}`);
  return d;
})();

function sampleOpponent13(hero13: Card[], rng: () => number): Card[] {
  const heroSet = new Set(hero13.map(c=>c.toUpperCase()));
  const bag = FULL_DECK.filter(c=>!heroSet.has(c.toUpperCase()));
  shuffleInPlace(bag, rng);
  return bag.slice(0,13);
}

function shuffleInPlace<T>(a:T[], rng:()=>number) {
  for (let i=a.length-1;i>0;i--) { const j = Math.floor(rng()*(i+1)); [a[i],a[j]]=[a[j],a[i]]; }
}

function seed(s:number): ()=>number {
  // xorshift32
  let x = (s|0) || 123456789;
  return function() {
    x ^= x<<13; x ^= x>>>17; x ^= x<<5;
    return ((x>>>0) % 1_000_000) / 1_000_000;
  };
}
