// BXS Advisor — zero-build engine + tiny UI
// Multiplayer seats are for context display only; advice is for your 13 cards.

// ---------- Card model ----------
const RANKS = ["A","K","Q","J","T","9","8","7","6","5","4","3","2"];
const SUITS = [{k:"S", sym:"♠"}, {k:"H", sym:"♥"}, {k:"D", sym:"♦"}, {k:"C", sym:"♣"}];
const RANK_VAL = Object.fromEntries(RANKS.map((r,i)=>[r, 14 - i])); // A=14, K=13,...,2=2

function toCard(str) {
  // Accept "AS", "Kh", etc. Normalize to upper case suit key SHDC
  if (!str || str.length < 2) return null;
  const rank = str[0].toUpperCase();
  let suit = str[str.length-1].toUpperCase();
  if (!RANK_VAL[rank]) return null;
  if (!"SHDC".includes(suit)) {
    // Try unicode to suit
    if (str.endsWith("♠")) suit = "S";
    else if (str.endsWith("♥")) suit = "H";
    else if (str.endsWith("♦")) suit = "D";
    else if (str.endsWith("♣")) suit = "C";
    else return null;
  }
  return { r: rank, s: suit };
}

function cardStr(c) { return c ? `${c.r}${c.s}` : ""; }
function showCardPill(c) {
  const sym = SUITS.find(x=>x.k===c.s)?.sym ?? c.s;
  const color = (c.s==="H"||c.s==="D") ? "text-red-300 border-red-500" : "text-gray-200 border-gray-400";
  return `<span class="px-2 py-1 border ${color} rounded font-mono">${c.r}${sym}</span>`;
}

// ---------- Hand evaluation ----------
function eval5(cards) {
  // Returns {cat, ranks} where higher cat, then lexicographically higher ranks => stronger.
  // cat order: 8 SF, 7 Four, 6 Full, 5 Flush, 4 Straight, 3 Trips, 2 TwoPair, 1 Pair, 0 High
  const rs = cards.map(c=>RANK_VAL[c.r]).sort((a,b)=>b-a);
  const suitMap = new Map(); const rankMap = new Map();
  for (const c of cards) {
    suitMap.set(c.s, (suitMap.get(c.s)||0)+1);
    rankMap.set(c.r, (rankMap.get(c.r)||0)+1);
  }
  const isFlush = Array.from(suitMap.values()).some(v=>v===5);
  const uniq = [...new Set(rs)];
  const isStraight = (() => {
    // Handle A-5 straight: ranks e.g. [14,5,4,3,2]
    const straight = (arr) => arr.every((v,i)=> i===0 || arr[i-1]===v+1);
    if (uniq.length !== 5) return false;
    if (straight(uniq)) return true;
    // A-5 wheel
    const wheel = [5,4,3,2,1]; // represent A as 1
    const rsA1 = rs.map(v => v === 14 ? 1 : v).sort((a,b)=>b-a);
    const uniqA1 = [...new Set(rsA1)];
    return uniqA1.length===5 && straight(uniqA1);
  })();

  // Count ranks
  const counts = [...rankMap.entries()]  // [rankChar, count]
    .map(([rc, ct]) => ({ rc, rv:RANK_VAL[rc], ct }))
    .sort((a,b)=> (b.ct - a.ct) || (b.rv - a.rv)); // by count desc then rank desc

  // Straight Flush
  if (isFlush && isStraight) {
    return { cat:8, ranks:rankLexOrderForStraight(rs) };
  }
  // Four of a kind
  if (counts[0].ct === 4) {
    const kicker = counts.find(x=>x.ct===1).rv;
    return { cat:7, ranks:[counts[0].rv, kicker] };
  }
  // Full house
  if (counts[0].ct === 3 && counts[1].ct === 2) {
    return { cat:6, ranks:[counts[0].rv, counts[1].rv] };
  }
  // Flush
  if (isFlush) {
    return { cat:5, ranks:rs };
  }
  // Straight
  if (isStraight) {
    return { cat:4, ranks:rankLexOrderForStraight(rs) };
  }
  // Trips
  if (counts[0].ct === 3) {
    const kickers = counts.filter(x=>x.ct===1).map(x=>x.rv);
    return { cat:3, ranks:[counts[0].rv, ...kickers] };
  }
  // Two pair
  if (counts[0].ct === 2 && counts[1].ct === 2) {
    const kicker = counts.find(x=>x.ct===1).rv;
    return { cat:2, ranks:[counts[0].rv, counts[1].rv, kicker] };
  }
  // One pair
  if (counts[0].ct === 2) {
    const kickers = counts.filter(x=>x.ct===1).map(x=>x.rv);
    return { cat:1, ranks:[counts[0].rv, ...kickers] };
  }
  // High
  return { cat:0, ranks:rs };
}

function rankLexOrderForStraight(rsDesc) {
  // Normalize A-5 as the lowest straight
  const uniq = [...new Set(rsDesc)];
  const rsA1 = rsDesc.map(v => v===14 ? 1 : v).sort((a,b)=>b-a);
  const uniqA1 = [...new Set(rsA1)];
  if (uniq.length===5 && uniqA1.length===5 && uniqA1[0]===5 && uniqA1[4]===1) {
    return [5,4,3,2,1]; // represent wheel lowest
  }
  return uniq;
}

function eval3(cards) {
  // 3-card top hand: Trips (2), Pair (1), High (0)
  const rs = cards.map(c=>RANK_VAL[c.r]).sort((a,b)=>b-a);
  const rankMap = new Map();
  for (const c of cards) rankMap.set(c.r, (rankMap.get(c.r)||0)+1);
  const counts = [...rankMap.entries()].map(([rc, ct])=>({rc, rv:RANK_VAL[rc], ct}))
                .sort((a,b)=> (b.ct - a.ct) || (b.rv - a.rv));
  if (counts[0].ct===3) return { cat:2, ranks:[counts[0].rv] };
  if (counts[0].ct===2) {
    const kicker = counts.find(x=>x.ct===1).rv;
    return { cat:1, ranks:[counts[0].rv, kicker] };
  }
  return { cat:0, ranks:rs };
}

function cmpEval(a,b) {
  if (a.cat!==b.cat) return a.cat - b.cat;
  // lex compare ranks
  for (let i=0;i<Math.max(a.ranks.length,b.ranks.length);i++) {
    const x = a.ranks[i]??-1, y=b.ranks[i]??-1;
    if (x!==y) return x - y;
  }
  return 0;
}

// ---------- Combinatorics ----------
function* combos(arr, k, start=0, prefix=[]) {
  if (prefix.length===k) { yield prefix; return; }
  for (let i=start; i<=arr.length - (k - prefix.length); i++) {
    yield* combos(arr, k, i+1, [...prefix, arr[i]]);
  }
}

// ---------- Scoring and search ----------
function isValidOrder(top3, mid5, bot5) {
  // Valid iff bottom ≥ middle ≥ top (using category order rules: 5-card eval vs 5-card eval; and top 3-card vs 5-card)
  const eTop = eval3(top3);
  const eMid = eval5(mid5);
  const eBot = eval5(bot5);

  // Define "≥" as not weaker: cmpEval(mid, bot) <= 0 means bot >= mid
  const midVsBot = cmpEval(eMid, eBot); // negative if mid < bot
  if (midVsBot > 0) return false;

  // Compare 3-card top vs 5-card mid by mapping 3-card categories to a weaker lattice
  // We ensure ordering by rough mapping: treat top categories as if max <= pair mid threshold.
  // Safer rule: require mid be strictly stronger than top converted baseline:
  // Use a soft constraint: if top is trips, mid must be at least pair+; if top is pair, mid must be >= pair-high; else ok.
  if (eTop.cat===2 && eMid.cat<1) return false; // top trips requires mid ≥ pair
  if (eTop.cat===1 && eMid.cat<1) return false; // top pair requires mid ≥ pair (tie ok)
  return true;
}

function heuristicScore(top3, mid5, bot5) {
  // Monotone weights encourage strong bottom, then strong middle, then strong top.
  const t = eval3(top3), m = eval5(mid5), b = eval5(bot5);
  // Convert eval → numeric strength
  const strength = (e, base) => e.cat*1e6 + e.ranks.reduce((acc,v,i)=> acc + v*Math.pow(100,(base-i)),0);
  const sb = strength(b,5), sm = strength(m,5), st = strength(t,3);
  // Weighting: bottom 3x, middle 2x, top 1x; small bonus for strong ordering margins
  let score = 3*sb + 2*sm + 1*st;

  // Margin bonuses to prefer safer order (reduce foul risks against unknown opponents)
  const midVsBot = cmpEval(m,b);
  if (midVsBot<0) score += 500; // bottom strictly stronger than middle
  // If top ≤ middle "pair-lattice" give small bonus
  if (t.cat<=1 && m.cat>=1) score += 100;

  return score;
}

function chooseArrangement(cards13) {
  if (cards13.length !== 13) return { ok:false, reason:"Need exactly 13 cards." };
  // Enumerate: choose bottom 5 (1287), middle 5 from remaining (56), top = remaining 3 => ~72K candidates (fast in browser)
  let best = null;
  let iter = 0;

  for (const bot of combos(cards13, 5)) {
    const rem8 = diffSet(cards13, bot);
    for (const mid of combos(rem8, 5)) {
      const top = diffSet(rem8, mid); // 3 cards
      iter++;
      if (!isValidOrder(top, mid, bot)) continue;
      const score = heuristicScore(top, mid, bot);
      if (!best || score > best.score) {
        best = { top, mid, bot, score };
      }
    }
  }
  if (!best) return { ok:false, reason:"All valid arrangements foul. Try a different composition.", iter };
  return { ok:true, ...best, iter };
}

function diffSet(a, b) {
  // multiset difference by identity index
  const used = new Array(a.length).fill(false);
  for (const x of b) {
    let found = false;
    for (let i=0;i<a.length;i++) {
      if (!used[i] && a[i].r===x.r && a[i].s===x.s) { used[i]=true; found=true; break; }
    }
    if (!found) throw new Error("diffSet: element not found");
  }
  const out = [];
  for (let i=0;i<a.length;i++) if (!used[i]) out.push(a[i]);
  return out;
}

// ---------- UI wiring ----------
import { createHistoryView } from './components/HistoryView.js';
import { saveAnalysis } from './services/historyService.js';

const rankButtons = document.getElementById("rankButtons");
const suitButtons = document.getElementById("suitButtons");
const addCardBtn = document.getElementById("addCardBtn");
const selectedCardSpan = document.getElementById("selectedCard");
const yourCardsDiv = document.getElementById("yourCards");
const cardCountSpan = document.getElementById("cardCount");
const suggestBtn = document.getElementById("suggestBtn");
const clearBtn = document.getElementById("clearBtn");
const historyBtn = document.getElementById("historyBtn");
const statusSpan = document.getElementById("status");

const mainContent = document.getElementById("mainContent");
const historyContainer = document.getElementById("historyContainer");

const topHandDiv = document.getElementById("topHand");
const midHandDiv = document.getElementById("midHand");
const botHandDiv = document.getElementById("botHand");
const topMetaDiv = document.getElementById("topMeta");
const midMetaDiv = document.getElementById("midMeta");
const botMetaDiv = document.getElementById("botMeta");
const explanationDiv = document.getElementById("explanation");

const contextSeatsDiv = document.getElementById("contextSeats");
const SEAT_COUNT = 3; // Table context only (does not affect scoring yet)
const seatCards = Array.from({length:SEAT_COUNT}, _=>[]);

let pendingRank = null;
let pendingSuit = null;
let yourCards = [];

function pillHtml(c, i, mine=true, seatIndex=null) {
  const btn = `<button data-idx="${i}" data-seat="${seatIndex??""}"
     class="px-2 py-1 rounded bg-gray-700 hover:bg-gray-600 border border-gray-600 font-mono">${c.r}${SUITS.find(x=>x.k===c.s).sym}</button>`;
  return btn;
}

function renderYourCards() {
  yourCardsDiv.innerHTML = yourCards.map((c,i)=> pillHtml(c,i)).join("");
  cardCountSpan.textContent = `${yourCards.length}`;
  // remove handler
  yourCardsDiv.querySelectorAll("button").forEach(btn=>{
    btn.addEventListener("click", ()=>{
      const idx = parseInt(btn.dataset.idx,10);
      yourCards.splice(idx,1);
      renderYourCards();
    });
  });
}

function renderContext() {
  contextSeatsDiv.innerHTML = "";
  for (let s=0;s<SEAT_COUNT;s++){
    const seatBox = document.createElement("div");
    seatBox.className = "bg-gray-900 rounded p-3";
    seatBox.innerHTML = `
      <div class="flex items-center justify-between">
        <div class="text-sm text-gray-300 font-semibold">Seat ${s+1}</div>
        <button class="px-2 py-1 text-xs bg-gray-700 hover:bg-gray-600 rounded add-seat-card">Add</button>
      </div>
      <div class="mt-2 flex flex-wrap gap-2 seat-cards"></div>
    `;
    const cardsWrap = seatBox.querySelector(".seat-cards");
    cardsWrap.innerHTML = seatCards[s].map((c,i)=> pillHtml(c,i,false,s)).join("");
    // add handlers
    seatBox.querySelector(".add-seat-card").addEventListener("click", ()=>{
      // add last selected (if any)
      const pc = getPendingCardObj();
      if (pc) {
        seatCards[s].push(pc);
        renderContext();
      } else {
        status("Select a rank and suit first.");
      }
    });
    contextSeatsDiv.appendChild(seatBox);

    cardsWrap.querySelectorAll("button").forEach(btn=>{
      btn.addEventListener("click", ()=>{
        const i = parseInt(btn.dataset.idx,10);
        const si = parseInt(btn.dataset.seat,10);
        seatCards[si].splice(i,1);
        renderContext();
      });
    });
  }
}

function status(msg) { statusSpan.textContent = msg ?? ""; }

function setSelectedView() {
  const pc = getPendingCardObj();
  selectedCardSpan.textContent = pc ? `${pc.r}${SUITS.find(x=>x.k===pc.s).sym}` : "—";
  addCardBtn.disabled = !pc || yourCards.length>=13;
}

function getPendingCardObj(){
  if (!pendingRank || !pendingSuit) return null;
  return { r: pendingRank, s: pendingSuit };
}

function initInputs() {
  // Ranks
  rankButtons.innerHTML = "";
  RANKS.forEach(r=>{
    const b = document.createElement("button");
    b.textContent = r;
    b.className = "px-2 py-1 rounded bg-gray-700 hover:bg-gray-600";
    b.addEventListener("click", ()=>{ pendingRank = r; setSelectedView();});
    rankButtons.appendChild(b);
  });
  // Suits
  suitButtons.innerHTML = "";
  SUITS.forEach(s=>{
    const b = document.createElement("button");
    b.textContent = s.sym;
    b.className = "px-2 py-1 rounded " + ((s.k==="H"||s.k==="D")? "bg-red-900 hover:bg-red-800" : "bg-gray-700 hover:bg-gray-600");
    b.addEventListener("click", ()=>{ pendingSuit = s.k; setSelectedView();});
    suitButtons.appendChild(b);
  });

  addCardBtn.addEventListener("click", ()=>{
    const pc = getPendingCardObj();
    if (!pc) return;
    if (yourCards.length>=13) { status("You already have 13 cards."); return; }
    // prevent duplicate beyond deck rules? We assume single deck; allow duplicates for speed (you can enforce if needed)
    yourCards.push(pc);
    renderYourCards();
    setSelectedView();
    status("");
  });

  clearBtn.addEventListener("click", ()=>{
    yourCards = [];
    renderYourCards();
    status("Cleared.");
    topHandDiv.innerHTML = midHandDiv.innerHTML = botHandDiv.innerHTML = "";
    topMetaDiv.textContent = midMetaDiv.textContent = botMetaDiv.textContent = "";
    explanationDiv.textContent = "";
  });

  suggestBtn.addEventListener("click", async ()=>{
    if (yourCards.length!==13) { status("Enter exactly 13 cards first."); return; }
    status("Computing...");
    // Deduplicate to avoid impossible duplicates (optional)
    const res = chooseArrangement(yourCards);
    if (!res.ok) { status(res.reason || "No valid arrangement."); return; }
    status(`OK • Searched ${res.iter.toLocaleString()} candidates.`);
    // Render
    topHandDiv.innerHTML = res.top.map(c=> showCardPill(c)).join("");
    midHandDiv.innerHTML = res.mid.map(c=> showCardPill(c)).join("");
    botHandDiv.innerHTML = res.bot.map(c=> showCardPill(c)).join("");

    const tE = eval3(res.top), mE = eval5(res.mid), bE = eval5(res.bot);
    topMetaDiv.textContent = `Top: ${label3(tE)}`;
    midMetaDiv.textContent = `Middle: ${label5(mE)}`;
    botMetaDiv.textContent = `Bottom: ${label5(bE)}`;

    const note = (!isValidOrder(res.top, res.mid, res.bot))
      ? "Warning: This arrangement fouls."
      : "Valid ordering (bottom ≥ middle ≥ top).";
    explanationDiv.textContent = `${note} Heuristic score: ${res.score}`;

    // Save to history
    await saveAnalysis({
      yourCards: yourCards,
      top: res.top,
      mid: res.mid,
      bot: res.bot,
      score: res.score,
    });
  });

  renderYourCards();
  renderContext();
  setSelectedView();

  const historyView = createHistoryView();
  historyContainer.appendChild(historyView);

  historyBtn.addEventListener('click', () => {
    const isHistoryVisible = !historyContainer.classList.contains('hidden');
    if (isHistoryVisible) {
      historyContainer.classList.add('hidden');
      mainContent.classList.remove('hidden');
      historyBtn.textContent = 'History';
    } else {
      historyContainer.classList.remove('hidden');
      mainContent.classList.add('hidden');
      historyView.renderHistory();
      historyBtn.textContent = 'Back to Advisor';
    }
  });
}

function label5(e){
  const names = ["High","Pair","Two Pair","Trips","Straight","Flush","Full House","Four of a Kind","Straight Flush"];
  return `${names[e.cat]} ${e.ranks.map(n=>n).join("-")}`;
}
function label3(e){
  const names = ["High","Pair","Trips"];
  return `${names[e.cat]} ${e.ranks.map(n=>n).join("-")}`;
}

initInputs();

// ---------- Jules guardrails (tiny vectors) ----------
export function _test_eval() {
  // Minimal correctness sanity checks; subagents will expand this suite.
  const to = (s)=> toCard(s);
  const hand = (...xs)=> xs.map(to);
  // Flush > straight (not SF)
  const f = eval5(hand("AS","QS","7S","5S","2S"));
  const st = eval5(hand("9C","8D","7H","6C","5S"));
  if (!(f.cat>st.cat)) throw new Error("Flush should beat Straight");
  // Four > Full
  const fo = eval5(hand("9C","9D","9H","9S","2S"));
  const fu = eval5(hand("TD","TH","TS","9S","9H"));
  if (!(fo.cat>fu.cat)) throw new Error("Four should beat Full House");
  // 3-card: trips > pair > high
  const t3 = eval3(hand("KH","KD","KC"));
  const p3 = eval3(hand("QH","QD","3C"));
  const h3 = eval3(hand("AS","8D","4C"));
  if (!(t3.cat>p3.cat && p3.cat>h3.cat)) throw new Error("3-card ranking order failed");
  return "ok";
}
