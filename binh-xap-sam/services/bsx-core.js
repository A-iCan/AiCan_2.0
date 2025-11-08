/* BSX – AI Studio Native: Validation, Ranking, Royalties, Foul, Arranger, Stats, Capped Optimal */
(function attachBSX(){
  'use strict';
  /** Types (JSDoc) */
  /** @typedef {('S'|'H'|'D'|'C')} Suit */
  /** @typedef {('2'|'3'|'4'|'5'|'6'|'7'|'8'|'9'|'T'|'J'|'Q'|'K'|'A')} RankChar */
  /** @typedef {`${RankChar}${Suit}`} Card */
  /** @typedef {{ cards: Card[] }} Hand3 */
  /** @typedef {{ cards: Card[] }} Hand5 */
  /** @typedef {{ category:number, primary:number[], kickers:number[], name:string }} RankTuple */
  /** @typedef {{ front:Hand3, middle:Hand5, back:Hand5, foul:boolean, royalties:number, score_estimate?:number, rationale?:string }} Candidate */

  /** Constants */
  const RANK_ORDER = ['2','3','4','5','6','7','8','9','T','J','Q','K','A'];
  const RANK_TO_VAL = new Map(RANK_ORDER.map((r,i)=>[r, i+2])); // 2..14
  const SUITS = new Set(['S','H','D','C']);
  const FRONT_PAIR_ROYALTY = { 6:1, 7:2, 8:3, 9:4, 10:5, 11:6, 12:7, 13:8, 14:9 }; // trips: 10
  const DEFAULT_TUNING = Object.freeze({
    backsCap: 40, middlesCap: 25, foulPenalty: 120,
    nonFoulBonus: 15, nonFoulBonusHeuristic: 10, shapeBonusWeight: 1.5,
    k: 3, strictDedupe: true
  });

  /** Utils */
  function combinations(arr, k){ const out=[], comb=[]; (function rec(i){ if(comb.length===k){out.push(comb.slice());return;} for(let j=i;j<=arr.length-(k-comb.length);j++){comb.push(arr[j]);rec(j+1);comb.pop();}})(0); return out; }
  function cmpLex(a,b){ for(let i=0;i<Math.max(a.length,b.length);i++){ const x=a[i]??0, y=b[i]??0; if(x!==y) return x-y; } return 0; }

  /** Validation */
  function isCard(s){ if(typeof s!=="string"||s.length!==2) return false; return RANK_TO_VAL.has(s[0]) && SUITS.has(s[1]); }
  function validate13(cards){ if(!Array.isArray(cards)) throw new Error('cards must be an array'); if(cards.length!==13) throw new Error('must provide exactly 13 cards'); const seen=new Set; for(const c of cards){ if(!isCard(c)) throw new Error(`invalid card: ${c}`); if(seen.has(c)) throw new Error(`duplicate card: ${c}`); seen.add(c);} return cards; }

  /** Ranking */
  function parseCard(c){ return { rank: /** @type {number} */(RANK_TO_VAL.get(c[0])), suit: c[1] }; }
  function isStraight(vals){ const u=[...new Set(vals)].sort((a,b)=>a-b); if(u.length<5) return {is:false,high:0}; for(let i=0;i<=u.length-5;i++){ const s=u.slice(i,i+5); let ok=true; for(let j=1;j<5;j++){ if(s[j]-s[j-1]!==1){ok=false;break;} } if(ok) return {is:true, high:s[4]}; } if(u.includes(14)&&[2,3,4,5].every(v=>u.includes(v))) return {is:true,high:5}; return {is:false,high:0}; }
  function handRank5(hand){ const cards=hand.cards; if(cards.length!==5) throw new Error('handRank5 expects 5'); const parsed=cards.map(parseCard); const ranks=parsed.map(p=>p.rank).sort((a,b)=>b-a); const suits=parsed.map(p=>p.suit); const byR=new Map; for(const r of ranks) byR.set(r,(byR.get(r)||0)+1); const byS=new Map; for(const s of suits) byS.set(s,(byS.get(s)||0)+1); const flush=[...byS.values()].some(c=>c===5); const st=isStraight(ranks); if(flush&&st.is) return {category:8, primary:[st.high], kickers:[], name:'Straight Flush'}; const four=[...byR.entries()].find(([,c])=>c===4); if(four){ const quad=four[0]; const kicker=ranks.find(r=>r!==quad); return {category:7, primary:[quad], kickers:[kicker], name:'Four of a Kind'}; } const trips=[...byR.entries()].filter(([,c])=>c===3).map(([r])=>r).sort((a,b)=>b-a); const pairs=[...byR.entries()].filter(([,c])=>c===2).map(([r])=>r).sort((a,b)=>b-a); if(trips.length>=1 && (pairs.length>=1 || trips.length>=2)){ const t=trips[0]; const p=pairs.length?pairs[0]:trips[1]; return {category:6, primary:[t,p], kickers:[], name:'Full House'}; } if(flush) return {category:5, primary:ranks, kickers:[], name:'Flush'}; if(st.is) return {category:4, primary:[st.high], kickers:[], name:'Straight'}; if(trips.length>=1){ const t=trips[0]; const kick=ranks.filter(r=>r!==t).slice(0,2); return {category:3, primary:[t], kickers:kick, name:'Three of a Kind'}; } if(pairs.length>=2){ const [p1,p2]=pairs.slice(0,2); const hi=Math.max(p1,p2), lo=Math.min(p1,p2); const kicker=ranks.find(r=>r!==p1 && r!==p2); return {category:2, primary:[hi,lo], kickers:[kicker], name:'Two Pair'}; } if(pairs.length===1){ const p=pairs[0]; const kick=ranks.filter(r=>r!==p).slice(0,3); return {category:1, primary:[p], kickers:kick, name:'One Pair'}; } return {category:0, primary:ranks, kickers:[], name:'High Card'}; }
  function handRank3(hand){ const cards=hand.cards; if(cards.length!==3) throw new Error('handRank3 expects 3'); const ranks=cards.map(c=>/** @type {number} */(RANK_TO_VAL.get(c[0]))).sort((a,b)=>b-a); const by=new Map; for(const r of ranks) by.set(r,(by.get(r)||0)+1); for(const [r,c] of by) if(c===3) return {category:2, primary:[r], kickers:[], name:'Trips (Front)'}; for(const [r,c] of by) if(c===2){ const k=ranks.find(x=>x!==r); return {category:1, primary:[r], kickers:[k], name:'Pair (Front)'}; } return {category:0, primary:ranks, kickers:[], name:'High (Front)'}; }
  function compareRankTuple(a,b){ if(a.category!==b.category) return a.category-b.category; const p=cmpLex(a.primary,b.primary); if(p) return p; return cmpLex(a.kickers,b.kickers); }

  /** Royalties */
  function royalties5(hand, pos){ const r=handRank5(hand); let base=0; switch(r.category){ case 4: base=2; break; case 5: base=4; break; case 6: base=6; break; case 7: base=10; break; case 8: base=15; break; default: base=0; } return pos==='middle'? base*2 : base; }
  function royalties3(hand){ const r=handRank3(hand); if(r.category===2) return 10; if(r.category===1) return FRONT_PAIR_ROYALTY[r.primary[0]]||0; return 0; }

  /** Foul detection */
  function best3From5LikeFront(h){ const r5=handRank5(h); if(r5.category>=6 || r5.category===3 || r5.category===7){ const trip=r5.primary[0]; if(trip) return {category:2, primary:[trip], kickers:[], name:'AsFront Trips'}; } const ranks=h.cards.map(c=>/** @type {number} */(RANK_TO_VAL.get(c[0]))).sort((a,b)=>b-a); const by=new Map; for(const r of ranks) by.set(r,(by.get(r)||0)+1); const pairs=[...by.entries()].filter(([,c])=>c>=2).map(([r])=>r).sort((a,b)=>b-a); if(pairs.length){ const p=pairs[0]; const k=ranks.find(x=>x!==p); return {category:1, primary:[p], kickers:[k], name:'AsFront Pair'}; } return {category:0, primary:ranks.slice(0,3), kickers:[], name:'AsFront High'}; }
  function isFoul(front, middle, back){ const cm=handRank5(middle), cb=handRank5(back); if(compareRankTuple(cb,cm)<0) return true; const cf=handRank3(front), mF=best3From5LikeFront(middle); if(compareRankTuple(mF,cf)<0) return true; return false; }

  /** Heuristics & Optimizer */
  function rank5Vector(cards){ const r=handRank5({cards}); return [r.category, ...r.primary, ...r.kickers]; }
  function heuristicPairSplit(cards){ const all5=combinations(cards,5).sort((a,b)=>cmpLex(rank5Vector(b),rank5Vector(a))); if(!all5.length) return null; const back=all5[0]; const remain8=cards.filter(c=>!back.includes(c)); const mids=combinations(remain8,5).sort((a,b)=>cmpLex(rank5Vector(b),rank5Vector(a))); if(!mids.length) return null; const middle=mids[0]; const front={cards: remain8.filter(c=>!middle.includes(c)).slice(0,3)}; const foul=isFoul(front,{cards:middle},{cards:back}); const roy=royalties3(front)+royalties5({cards:middle},'middle')+royalties5({cards:back},'back'); return {front, middle:{cards:middle}, back:{cards:back}, foul, royalties:roy, score_estimate: roy+(foul?-50:0), rationale:'Greedy: best back, next middle'}; }
  function heuristicSetBack(cards,t){ const sortedBack=combinations(cards,5).sort((a,b)=>cmpLex(rank5Vector(b),rank5Vector(a))).slice(0, Math.max(5, t.backsCap>>1)); let best=null; for(const back of sortedBack){ const remain8=cards.filter(c=>!back.includes(c)); const mids=combinations(remain8,5).sort((a,b)=>cmpLex(rank5Vector(b),rank5Vector(a))).slice(0, Math.max(10, t.middlesCap>>1)); for(const middle of mids){ const front={cards: remain8.filter(c=>!middle.includes(c)).slice(0,3)}; const foul=isFoul(front,{cards:middle},{cards:back}); const roy=royalties3(front)+royalties5({cards:middle},'middle')+royalties5({cards:back},'back'); const comp=roy+(foul? -t.foulPenalty/1.2 : t.nonFoulBonusHeuristic); const cand={front,middle:{cards:middle},back:{cards:back},foul,royalties:roy,score_estimate:comp,rationale:'SetBack heuristic'}; if(!best || (cand.score_estimate||0)>(best.score_estimate||0)) best=cand; } } return best; }
  function heuristicFlushChase(cards){ const buckets={S:[],H:[],D:[],C:[]}; for(const c of cards) buckets[c[1]].push(c); const bestSuit=Object.values(buckets).sort((a,b)=>b.length-a.length)[0]||[]; let back=[]; if(bestSuit.length>=5) back=bestSuit.slice(0,5); else back=combinations(cards,5).sort((a,b)=>cmpLex(rank5Vector(b),rank5Vector(a)))[0]; const remain8=cards.filter(c=>!back.includes(c)); const middle=combinations(remain8,5).sort((a,b)=>cmpLex(rank5Vector(b),rank5Vector(a)))[0]; const front={cards: remain8.filter(c=>!middle.includes(c)).slice(0,3)}; const foul=isFoul(front,{cards:middle},{cards:back}); const roy=royalties3(front)+royalties5({cards:middle},'middle')+royalties5({cards:back},'back'); return {front,middle:{cards:middle},back:{cards:back},foul,royalties:roy,score_estimate: roy+(foul?-100:5), rationale:'FlushChase heuristic'}; }

  function shapeKey(c, strict){ const f=handRank3(c.front), m=handRank5(c.middle), b=handRank5(c.back); if(!strict) return `${b.category}-${m.category}-${f.category}`; const p0=(x)=>x.primary[0]??0; return `${b.category}:${p0(b)}-${m.category}:${p0(m)}-${f.category}:${p0(f)}`; }
  function uniqShapes(cands, strict){ const seen=new Set, out=[]; for(const c of cands){ const key=shapeKey(c, strict); if(!seen.has(key)){ seen.add(key); out.push(c); } } return out; }

  function generateCandidates(cards, opts){ const t=Object.assign({}, DEFAULT_TUNING, opts||{}); validate13(cards); const cands=[]; const h1=heuristicSetBack(cards,t); if(h1) cands.push(h1); const h2=heuristicPairSplit(cards); if(h2) cands.push(h2); const h3=heuristicFlushChase(cards); if(h3) cands.push(h3); const backs=combinations(cards,5).sort((a,b)=>cmpLex(rank5Vector(b),rank5Vector(a))).slice(0,t.backsCap); for(const back of backs){ const remain8=cards.filter(c=>!back.includes(c)); const mids=combinations(remain8,5).sort((a,b)=>cmpLex(rank5Vector(b),rank5Vector(a))).slice(0,t.middlesCap); for(const middle of mids){ const front={cards: remain8.filter(c=>!middle.includes(c))}; const foul=isFoul(front,{cards:middle},{cards:back}); const roy=royalties3(front)+royalties5({cards:middle},'middle')+royalties5({cards:back},'back'); const shapeBonus=(handRank5({cards:back}).category - handRank5({cards:middle}).category) * t.shapeBonusWeight; const comp=roy+(foul? -t.foulPenalty : t.nonFoulBonus + shapeBonus); cands.push({front, middle:{cards:middle}, back:{cards:back}, foul, royalties:roy, score_estimate:comp, rationale:'Enumerated'}); } } const dedup=uniqShapes(cands, t.strictDedupe); dedup.sort((a,b)=> (b.score_estimate||0) - (a.score_estimate||0)); const k=Math.min(Math.max(1, (t.k|0)||3), 10); return { ok:true, candidates: dedup.slice(0,k), params: t }; }

  /** Stats & Diagnostics */
  function summarize(cands){ const n=cands.length||1; const arr=cands.map(c=>c.royalties); const foul=cands.reduce((a,c)=>a+(c.foul?1:0),0); return { n:cands.length, foulCount:foul, foulRate:foul/(cands.length||1), avgRoyalties: arr.reduce((a,b)=>a+b,0)/n, minRoyalties: Math.min(...arr,0), maxRoyalties: Math.max(...arr,0) }; }
  function categoryHistogram(cands){ const h={front:{},middle:{},back:{}}; for(const c of cands){ const f=handRank3(c.front).category, m=handRank5(c.middle).category, b=handRank5(c.back).category; h.front[f]=(h.front[f]||0)+1; h.middle[m]=(h.middle[m]||0)+1; h.back[b]=(h.back[b]||0)+1; } return h; }
  function shapeHistogram(cands){ const h={}; for(const c of cands){ const key=shapeKey(c, true); h[key]=(h[key]||0)+1; } return h; }
  function topShape(cands){ const h=shapeHistogram(cands); let best=null, n=-1; for(const [k,v] of Object.entries(h)) if(v>n){ best=k; n=v; } return { shape: best, count: n }; }

  /** Capped Optimal (offline/controlled) */
  function findOptimal(cards, opts){ validate13(cards); const limit=Math.max(1, (opts&&opts.maxExplorations)||5000); const backs=combinations(cards,5); let best=null, seen=0; outer: for(const back of backs){ const remain8=cards.filter(c=>!back.includes(c)); const mids=combinations(remain8,5); for(const middle of mids){ seen++; if(seen>limit) break outer; const front={cards: remain8.filter(c=>!middle.includes(c))}; const foul=isFoul(front,{cards:middle},{cards:back}); const roy=royalties3(front)+royalties5({cards:middle},'middle')+royalties5({cards:back},'back'); const score=roy+(foul? -1000 : 50 + (handRank5({cards:back}).category - handRank5({cards:middle}).category)); const cand={front,middle:{cards:middle},back:{cards:back},foul,royalties:roy,score_estimate:score,rationale:'Brute (capped)'}; if(!best || (cand.score_estimate||0)>(best.score_estimate||0)) best=cand; } } return { best, explored: seen, cappedAt: limit }; }

  const BSX={ isCard, validate13, handRank5, handRank3, compareRankTuple, royalties5, royalties3, isFoul, generateCandidates, FRONT_PAIR_ROYALTY };
  const BSXStats={ summarize, categoryHistogram, shapeHistogram, topShape };
  const BSXOptimal={ findOptimal };
  try{ globalThis.BSX=BSX; globalThis.BSXStats=BSXStats; globalThis.BSXOptimal=BSXOptimal; }catch{}
  // eslint-disable-next-line no-undef
  if(typeof module!=='undefined' && module && module.exports){ module.exports={BSX, BSXStats, BSXOptimal}; }
})();
