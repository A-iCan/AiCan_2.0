// BXS Advisor — zero-build engine + tiny UI
// Multiplayer seats are for context display only; advice is for your 13 cards.

// ---------- Card model ----------
const RANKS = ["A","K","Q","J","T","9","8","7","6","5","4","3","2"];
const SUITS = [{key:"S", sym:"♠"}, {key:"H", sym:"♥"}, {key:"D", sym:"♦"}, {key:"C", sym:"♣"}];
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
  return { rank: rank, suit: suit };
}

function cardStr(card) { return card ? `${card.rank}${card.suit}` : ""; }
function showCardPill(card) {
  const symbol = SUITS.find(suitObj=>suitObj.key===card.suit)?.sym ?? card.suit;
  const color = (card.suit==="H"||card.suit==="D") ? "text-red-300 border-red-500" : "text-gray-200 border-gray-400";
  return `<span class="px-2 py-1 border ${color} rounded font-mono">${card.rank}${symbol}</span>`;
}

// ---------- Hand evaluation ----------
function eval5(cards) {
  // Returns {cat, ranks} where higher cat, then lexicographically higher ranks => stronger.
  // cat order: 8 SF, 7 Four, 6 Full, 5 Flush, 4 Straight, 3 Trips, 2 TwoPair, 1 Pair, 0 High
  const rankValues = cards.map(card=>RANK_VAL[card.rank]).sort((a,b)=>b-a);
  const suitMap = new Map(); const rankMap = new Map();
  for (const card of cards) {
    suitMap.set(card.suit, (suitMap.get(card.suit)||0)+1);
    rankMap.set(card.rank, (rankMap.get(card.rank)||0)+1);
  }
  const isFlush = Array.from(suitMap.values()).some(v=>v===5);
  const uniqueRanks = [...new Set(rankValues)];
  const isStraight = (() => {
    // Handle A-5 straight: ranks e.g. [14,5,4,3,2]
    const straight = (arr) => arr.every((v,i)=> i===0 || arr[i-1]===v+1);
    if (uniqueRanks.length !== 5) return false;
    if (straight(uniqueRanks)) return true;
    // A-5 wheel
    const wheel = [5,4,3,2,1]; // represent A as 1
    const rankValuesAceAsOne = rankValues.map(v => v === 14 ? 1 : v).sort((a,b)=>b-a);
    const uniqueRanksAceAsOne = [...new Set(rankValuesAceAsOne)];
    return uniqueRanksAceAsOne.length===5 && straight(uniqueRanksAceAsOne);
  })();

  // Count ranks
  const counts = [...rankMap.entries()]  // [rankChar, count]
    .map(([rankChar, count]) => ({ rankChar, rankValue:RANK_VAL[rankChar], count }))
    .sort((a,b)=> (b.count - a.count) || (b.rankValue - a.rankValue)); // by count desc then rank desc

  // Straight Flush
  if (isFlush && isStraight) {
    return { cat:8, ranks:rankLexOrderForStraight(rankValues) };
  }
  // Four of a kind
  if (counts[0].count === 4) {
    const kicker = counts.find(x=>x.count===1).rankValue;
    return { cat:7, ranks:[counts[0].rankValue, kicker] };
  }
  // Full house
  if (counts[0].count === 3 && counts[1].count === 2) {
    return { cat:6, ranks:[counts[0].rankValue, counts[1].rankValue] };
  }
  // Flush
  if (isFlush) {
    return { cat:5, ranks:rankValues };
  }
  // Straight
  if (isStraight) {
    return { cat:4, ranks:rankLexOrderForStraight(rankValues) };
  }
  // Trips
  if (counts[0].count === 3) {
    const kickers = counts.filter(x=>x.count===1).map(x=>x.rankValue);
    return { cat:3, ranks:[counts[0].rankValue, ...kickers] };
  }
  // Two pair
  if (counts[0].count === 2 && counts[1].count === 2) {
    const kicker = counts.find(x=>x.count===1).rankValue;
    return { cat:2, ranks:[counts[0].rankValue, counts[1].rankValue, kicker] };
  }
  // One pair
  if (counts[0].count === 2) {
    const kickers = counts.filter(x=>x.count===1).map(x=>x.rankValue);
    return { cat:1, ranks:[counts[0].rankValue, ...kickers] };
  }
  // High
  return { cat:0, ranks:rankValues };
}

function rankLexOrderForStraight(rankValuesDescending) {
  // Normalize A-5 as the lowest straight
  const uniqueRanks = [...new Set(rankValuesDescending)];
  const rankValuesAceAsOne = rankValuesDescending.map(v => v===14 ? 1 : v).sort((a,b)=>b-a);
  const uniqueRanksAceAsOne = [...new Set(rankValuesAceAsOne)];
  if (uniqueRanks.length===5 && uniqueRanksAceAsOne.length===5 && uniqueRanksAceAsOne[0]===5 && uniqueRanksAceAsOne[4]===1) {
    return [5,4,3,2,1]; // represent wheel lowest
  }
  return uniqueRanks;
}

function eval3(cards) {
  // 3-card top hand: Trips (2), Pair (1), High (0)
  const rankValues = cards.map(card=>RANK_VAL[card.rank]).sort((a,b)=>b-a);
  const rankMap = new Map();
  for (const card of cards) rankMap.set(card.rank, (rankMap.get(card.rank)||0)+1);
  const counts = [...rankMap.entries()].map(([rankChar, count])=>({rankChar, rankValue:RANK_VAL[rankChar], count}))
                .sort((a,b)=> (b.count - a.count) || (b.rankValue - a.rankValue));
  if (counts[0].count===3) return { cat:2, ranks:[counts[0].rankValue] };
  if (counts[0].count===2) {
    const kicker = counts.find(x=>x.count===1).rankValue;
    return { cat:1, ranks:[counts[0].rankValue, kicker] };
  }
  return { cat:0, ranks:rankValues };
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
  const topEval = eval3(top3), midEval = eval5(mid5), botEval = eval5(bot5);
  // Convert eval → numeric strength
  const strength = (evaluation, baseRankCount) => evaluation.cat*1e6 + evaluation.ranks.reduce((acc,v,i)=> acc + v*Math.pow(100,(baseRankCount-i)),0);
  const strengthBottom = strength(botEval,5), strengthMiddle = strength(midEval,5), strengthTop = strength(topEval,3);
  // Weighting: bottom 3x, middle 2x, top 1x; small bonus for strong ordering margins
  let score = 3*strengthBottom + 2*strengthMiddle + 1*strengthTop;

  // Margin bonuses to prefer safer order (reduce foul risks against unknown opponents)
  const midVsBot = cmpEval(midEval,botEval);
  if (midVsBot<0) score += 500; // bottom strictly stronger than middle
  // If top ≤ middle "pair-lattice" give small bonus
  if (topEval.cat<=1 && midEval.cat>=1) score += 100;

  return score;
}

function chooseArrangement(cards13) {
  if (cards13.length !== 13) return { ok:false, reason:"Need exactly 13 cards." };
  // Enumerate: choose bottom 5 (1287), middle 5 from remaining (56), top = remaining 3 => ~72K candidates (fast in browser)
  let best = null;
  let iterationCount = 0;

  for (const bottomHand of combos(cards13, 5)) {
    const remaining8 = diffSet(cards13, bottomHand);
    for (const middleHand of combos(remaining8, 5)) {
      const topHand = diffSet(remaining8, middleHand); // 3 cards
      iterationCount++;
      if (!isValidOrder(topHand, middleHand, bottomHand)) continue;
      const score = heuristicScore(topHand, middleHand, bottomHand);
      if (!best || score > best.score) {
        best = { top: topHand, mid: middleHand, bot: bottomHand, score };
      }
    }
  }
  if (!best) return { ok:false, reason:"All valid arrangements foul. Try a different composition.", iter: iterationCount };
  return { ok:true, ...best, iter: iterationCount };
}

function diffSet(setA, setB) {
  // multiset difference by identity index
  const used = new Array(setA.length).fill(false);
  for (const element of setB) {
    let found = false;
    for (let i=0;i<setA.length;i++) {
      if (!used[i] && setA[i].rank===element.rank && setA[i].suit===element.suit) { used[i]=true; found=true; break; }
    }
    if (!found) throw new Error("diffSet: element not found");
  }
  const result = [];
  for (let i=0;i<setA.length;i++) if (!used[i]) result.push(setA[i]);
  return result;
}

// ---------- UI wiring ----------
const rankButtons = document.getElementById("rankButtons");
const suitButtons = document.getElementById("suitButtons");
const addCardBtn = document.getElementById("addCardBtn");
const selectedCardSpan = document.getElementById("selectedCard");
const yourCardsDiv = document.getElementById("yourCards");
const cardCountSpan = document.getElementById("cardCount");
const suggestBtn = document.getElementById("suggestBtn");
const clearBtn = document.getElementById("clearBtn");
const statusSpan = document.getElementById("status");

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

function pillHtml(card, index, isMine=true, seatIndex=null) {
  const btn = `<button data-idx="${index}" data-seat="${seatIndex??""}"
     class="px-2 py-1 rounded bg-gray-700 hover:bg-gray-600 border border-gray-600 font-mono">${card.rank}${SUITS.find(suitObj=>suitObj.key===card.suit).sym}</button>`;
  return btn;
}

function renderYourCards() {
  yourCardsDiv.innerHTML = yourCards.map((card,index)=> pillHtml(card,index)).join("");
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
  for (let seatIndex=0;seatIndex<SEAT_COUNT;seatIndex++){
    const seatBox = document.createElement("div");
    seatBox.className = "bg-gray-900 rounded p-3";
    seatBox.innerHTML = `
      <div class="flex items-center justify-between">
        <div class="text-sm text-gray-300 font-semibold">Seat ${seatIndex+1}</div>
        <button class="px-2 py-1 text-xs bg-gray-700 hover:bg-gray-600 rounded add-seat-card">Add</button>
      </div>
      <div class="mt-2 flex flex-wrap gap-2 seat-cards"></div>
    `;
    const cardsWrap = seatBox.querySelector(".seat-cards");
    cardsWrap.innerHTML = seatCards[seatIndex].map((card,index)=> pillHtml(card,index,false,seatIndex)).join("");
    // add handlers
    seatBox.querySelector(".add-seat-card").addEventListener("click", ()=>{
      // add last selected (if any)
      const pendingCard = getPendingCardObj();
      if (pendingCard) {
        seatCards[seatIndex].push(pendingCard);
        renderContext();
      } else {
        status("Select a rank and suit first.");
      }
    });
    contextSeatsDiv.appendChild(seatBox);

    cardsWrap.querySelectorAll("button").forEach(btn=>{
      btn.addEventListener("click", ()=>{
        const cardIndex = parseInt(btn.dataset.idx,10);
        const seatIdx = parseInt(btn.dataset.seat,10);
        seatCards[seatIdx].splice(cardIndex,1);
        renderContext();
      });
    });
  }
}

function status(msg) { statusSpan.textContent = msg ?? ""; }

function setSelectedView() {
  const pendingCard = getPendingCardObj();
  selectedCardSpan.textContent = pendingCard ? `${pendingCard.rank}${SUITS.find(suitObj=>suitObj.key===pendingCard.suit).sym}` : "—";
  addCardBtn.disabled = !pendingCard || yourCards.length>=13;
}

function getPendingCardObj(){
  if (!pendingRank || !pendingSuit) return null;
  return { rank: pendingRank, suit: pendingSuit };
}

function initInputs() {
  // Ranks
  rankButtons.innerHTML = "";
  RANKS.forEach(rankChar=>{
    const button = document.createElement("button");
    button.textContent = rankChar;
    button.className = "px-2 py-1 rounded bg-gray-700 hover:bg-gray-600";
    button.addEventListener("click", ()=>{ pendingRank = rankChar; setSelectedView();});
    rankButtons.appendChild(button);
  });
  // Suits
  suitButtons.innerHTML = "";
  SUITS.forEach(suitObj=>{
    const button = document.createElement("button");
    button.textContent = suitObj.sym;
    button.className = "px-2 py-1 rounded " + ((suitObj.key==="H"||suitObj.key==="D")? "bg-red-900 hover:bg-red-800" : "bg-gray-700 hover:bg-gray-600");
    button.addEventListener("click", ()=>{ pendingSuit = suitObj.key; setSelectedView();});
    suitButtons.appendChild(button);
  });

  addCardBtn.addEventListener("click", ()=>{
    const pendingCard = getPendingCardObj();
    if (!pendingCard) return;
    if (yourCards.length>=13) { status("You already have 13 cards."); return; }
    // prevent duplicate beyond deck rules? We assume single deck; allow duplicates for speed (you can enforce if needed)
    yourCards.push(pendingCard);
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

  suggestBtn.addEventListener("click", ()=>{
    if (yourCards.length!==13) { status("Enter exactly 13 cards first."); return; }
    status("Computing...");
    // Deduplicate to avoid impossible duplicates (optional)
    const result = chooseArrangement(yourCards);
    if (!result.ok) { status(result.reason || "No valid arrangement."); return; }
    status(`OK • Searched ${result.iter.toLocaleString()} candidates.`);
    // Render
    topHandDiv.innerHTML = result.top.map(card=> showCardPill(card)).join("");
    midHandDiv.innerHTML = result.mid.map(card=> showCardPill(card)).join("");
    botHandDiv.innerHTML = result.bot.map(card=> showCardPill(card)).join("");

    const topEvaluation = eval3(result.top), midEvaluation = eval5(result.mid), botEvaluation = eval5(result.bot);
    topMetaDiv.textContent = `Top: ${label3(topEvaluation)}`;
    midMetaDiv.textContent = `Middle: ${label5(midEvaluation)}`;
    botMetaDiv.textContent = `Bottom: ${label5(botEvaluation)}`;

    const note = (!isValidOrder(result.top, result.mid, result.bot))
      ? "Warning: This arrangement fouls."
      : "Valid ordering (bottom ≥ middle ≥ top).";
    explanationDiv.textContent = `${note} Heuristic score: ${result.score}`;
  });

  renderYourCards();
  renderContext();
  setSelectedView();
}

function label5(evaluation){
  const names = ["High","Pair","Two Pair","Trips","Straight","Flush","Full House","Four of a Kind","Straight Flush"];
  return `${names[evaluation.cat]} ${evaluation.ranks.map(n=>n).join("-")}`;
}
function label3(evaluation){
  const names = ["High","Pair","Trips"];
  return `${names[evaluation.cat]} ${evaluation.ranks.map(n=>n).join("-")}`;
}

initInputs();

// ---------- Jules guardrails (tiny vectors) ----------
export function _test_eval() {
  // Minimal correctness sanity checks; subagents will expand this suite.
  const toCardHelper = (cardString)=> toCard(cardString);
  const hand = (...cardStrings)=> cardStrings.map(toCardHelper);
  // Flush > straight (not SF)
  const flushHand = eval5(hand("AS","QS","7S","5S","2S"));
  const straightHand = eval5(hand("9C","8D","7H","6C","5S"));
  if (!(flushHand.cat>straightHand.cat)) throw new Error("Flush should beat Straight");
  // Four > Full
  const fourOfKindHand = eval5(hand("9C","9D","9H","9S","2S"));
  const fullHouseHand = eval5(hand("TD","TH","TS","9S","9H"));
  if (!(fourOfKindHand.cat>fullHouseHand.cat)) throw new Error("Four should beat Full House");
  // 3-card: trips > pair > high
  const tripsHand = eval3(hand("KH","KD","KC"));
  const pairHand = eval3(hand("QH","QD","3C"));
  const highCardHand = eval3(hand("AS","8D","4C"));
  if (!(tripsHand.cat>pairHand.cat && pairHand.cat>highCardHand.cat)) throw new Error("3-card ranking order failed");
  return "ok";
}
