import { getBestAction } from './lib/blackjack.js';
import type { Card, GameRules } from './lib/types.js';
import { backendApi } from './services/backendApi.js';
import type { Card as ApiCard } from './services/backendApi.js';

/*** ---------- Utility/Domain ---------- ***/
const RANKS = ['A','2','3','4','5','6','7','8','9','T','J','Q','K'];
const RANK_TO_VAL = (r: string) => (r==='A'?11:(r==='T'||r==='J'||r==='Q'||r==='K'?10:parseInt(r, 10)));
const HI_LO = (r: string) => ['2','3','4','5','6'].includes(r)? 1 : (['7','8','9'].includes(r)? 0 : -1);

function rankToCard(rank: string): Card {
    return { rank, value: RANK_TO_VAL(rank) };
}

function handValue(cards: string[]){
  let total = 0, aces = 0;
  for(const r of cards){ const v = RANK_TO_VAL(r); total += v; if(r==='A') aces++; }
  while(total>21 && aces>0){ total -= 10; aces--; }
  return { total, soft: aces>0 };
}

/*** ---------- Table / State ---------- ***/
const state = {
  decks:6, 
  dealerRule:'h17' as const, 
  shuffler:'hand' as 'hand' | 'csm',
  dealerUp:'A',
  seats:4,
  hands: [] as string[][],
  rc:0, tc:0, betUnits:1,
  undo:[] as any[],
  metrics: {
    winRate: null as number | null,
    strategy: null as string | null,
    guardrailStatus: null as string | null,
    handsPlayed: 0
  }
};

function init(){
  // dealer ranks buttons
  const upContainer = document.getElementById('dealerUpButtons');
  RANKS.forEach(r => {
    const btn = document.createElement('button');
    btn.textContent = r;
    btn.dataset.rank = r;
    btn.onclick = () => {
        const oldRank = state.dealerUp;
        const newRank = r;
        if (oldRank === newRank) return;

        if (state.shuffler !== 'csm') {
            if (oldRank) {
                state.rc -= HI_LO(oldRank);
            }
            state.rc += HI_LO(newRank);
        }

        state.dealerUp = newRank;
        pushUndo({type:'dealer', prev: oldRank, new: newRank});
        updateDealerButtons();
        recompute();
    };
    upContainer!.appendChild(btn);
  });
  
  state.rc = (state.shuffler === 'csm' ? 0 : HI_LO(state.dealerUp));
  updateDealerButtons();

  // listeners
  sel<HTMLSelectElement>('decks').onchange = e => { state.decks=parseInt((e.target as HTMLSelectElement).value,10); recompute(); };
  sel<HTMLSelectElement>('shuffler').onchange = e => { state.shuffler= (e.target as HTMLSelectElement).value as 'hand' | 'csm'; resetShoe(); };
  sel<HTMLSelectElement>('seatCount').onchange = e => { state.seats=parseInt((e.target as HTMLSelectElement).value,10); layoutSeats(); recompute(); };
  sel('tapPlus').onclick = ()=> tapCount(+1);
  sel('tapZero').onclick = ()=> tapCount(0);
  sel('tapMinus').onclick = ()=> tapCount(-1);
  sel('undo').onclick = undoLast;
  sel('reset').onclick = resetShoe;

  layoutSeats();
  recompute();
  // Initial metrics fetch
  updateMetrics();
  // Refresh metrics every 5 seconds
  setInterval(updateMetrics, 5000);
}

function updateDealerButtons() {
    document.querySelectorAll('#dealerUpButtons button').forEach(btn => {
        const htmlBtn = btn as HTMLButtonElement;
        if (htmlBtn.dataset.rank === state.dealerUp) {
            htmlBtn.classList.add('active');
        } else {
            htmlBtn.classList.remove('active');
        }
    });
}

function layoutSeats(){
  const host = sel('seats');
  host.innerHTML = '';
  state.hands = Array.from({length:state.seats}, ()=>[]);
  for(let i=0;i<state.seats;i++){
    host.appendChild(seatView(i));
  }
}

function seatView(idx: number){
  const div = document.createElement('div');
  div.className='seat';
  const seatLabel = idx === 0 ? 'Your Hand (Seat 1)' : `Seat ${idx+1}`;
  const adviceDisplay = idx === 0 ? '<div class="advice" id="adv-0">—</div>' : '<div class="help" style="color: #7c8aa5;">Context only</div>';
  
  div.innerHTML = `
    <div class="row" style="justify-content:space-between; margin-bottom: 8px;">
      <div class="tag">${seatLabel}</div>
      ${adviceDisplay}
    </div>
    <div class="card-buttons" id="cb-${idx}"></div>
    <div class="row" style="justify-content:space-between; margin-top: 8px;">
        <div class="help" id="hv-${idx}">Hand: —</div>
        <button class="ghost" id="clr-${idx}">Clear</button>
    </div>
    <div class="cards" id="cards-${idx}" style="margin-top: 8px;"></div>
  `;

  const cardButtonsContainer = div.querySelector(`#cb-${idx}`);
  RANKS.forEach(r => {
      const btn = document.createElement('button');
      btn.textContent = r;
      btn.onclick = () => { addCard(idx, r); };
      cardButtonsContainer!.appendChild(btn);
  });

  div.querySelector(`#clr-${idx}`)!.addEventListener('click', ()=> { clearSeat(idx); });
  return div;
}

function addCard(seat: number, rank: string){
  state.hands[seat].push(rank);
  const delta = (state.shuffler==='csm'? 0 : HI_LO(rank));
  state.rc += delta;
  pushUndo({type:'card',delta, seat});
  recompute();
}

function clearSeat(seat: number){
  const hand = state.hands[seat];
  const count = hand.length;
  for(let i=0; i<count; i++){
    const rank = hand.pop();
    if(rank) {
      const delta = (state.shuffler === 'csm' ? 0 : HI_LO(rank));
      state.rc -= delta;
    }
  }
  // No undo for a full clear.
  recompute();
}

function tapCount(v: number){
  if(state.shuffler==='csm' && v!==0) return;
  state.rc += v; 
  pushUndo({type:'tap', delta:v});
  recompute();
}

function undoLast(){
  const op = state.undo.pop(); if(!op) return;
  if(op.type==='tap'){
      state.rc -= op.delta;
  }
  if(op.type==='card'){
      const { seat } = op;
      const rank = state.hands[seat].pop();
      if(rank) {
        state.rc -= op.delta;
      }
  }
  if(op.type==='dealer'){
      const { prev, new: newRank } = op;
      if (state.shuffler !== 'csm') {
          state.rc -= HI_LO(newRank);
          if (prev) {
              state.rc += HI_LO(prev);
          }
      }
      state.dealerUp = prev;
      updateDealerButtons();
  }
  recompute();
}

function pushUndo(entry: any){ state.undo.push(entry); }

function resetShoe() {
    state.hands = Array.from({length: state.seats}, () => []);
    state.rc = 0;
    state.undo = [];
    state.dealerUp = 'A'; // Reset dealer card to default
    if (state.shuffler !== 'csm') {
        state.rc = HI_LO(state.dealerUp);
    }
    updateDealerButtons();
    recompute();
}

async function updateMetrics() {
  try {
    const [metricsRes, stateRes] = await Promise.all([
      backendApi.getLatestMetrics(),
      backendApi.getState()
    ]);

    state.metrics.winRate = metricsRes.metric.win_rate;
    state.metrics.strategy = stateRes.feature_flag.strategy_name;
    state.metrics.guardrailStatus = metricsRes.metric.regression_detected ? 'ARMED' : 'SAFE';
    state.metrics.handsPlayed = metricsRes.metric.hands_played;

    sel('winRate').textContent = state.metrics.winRate !== null 
      ? `${(state.metrics.winRate * 100).toFixed(1)}%` 
      : '—';
    sel('strategy').textContent = state.metrics.strategy || '—';
    sel('guardrail').textContent = state.metrics.guardrailStatus || '—';
  } catch (error) {
    console.warn('Failed to fetch metrics from backend:', error);
    sel('winRate').textContent = '—';
    sel('strategy').textContent = '—';
    sel('guardrail').textContent = '—';
  }
}

/*** ---------- Recompute & Render ---------- ***/
async function recompute(){
  const cardsSeen = state.hands.reduce((n,h)=>n+h.length, 0) + (state.dealerUp?1:0);
  const decksRemaining = Math.max(0.5, state.decks - cardsSeen/52);
  state.tc = (state.shuffler==='csm') ? 0 : (state.rc / decksRemaining);
  state.betUnits = state.shuffler === 'csm' ? 1 : Math.max(1, Math.round(state.tc));

  // advice per seat
  for(let i=0;i<state.hands.length;i++){ await renderSeat(i); }

  // kpis
  sel('rc').textContent = state.rc.toFixed(0);
  sel('tc').textContent = (state.tc>=0?'+':'') + state.tc.toFixed(2);
  sel('bet').textContent = state.betUnits.toString();

  // fetch metrics from backend
  updateMetrics();
}

async function renderSeat(idx: number){
  const hand = state.hands[idx];
  const hv = handValue(hand);
  const hvEl = sel(`hv-${idx}`);
  const cardsEl = sel(`cards-${idx}`);
  cardsEl.innerHTML = hand.map(r=>`<span class="tag">${r}</span>`).join('');
  hvEl.textContent = hand.length? `Hand: ${hv.soft?'Soft ':'Hard '}${hv.total}` : 'Hand: —';

  // Only show advice for Seat 1 (idx 0) - other seats are just for card counting context
  if (idx === 0 && hand.length >= 2 && state.dealerUp) {
      // Try backend API first, fallback to local calculation
      try {
          const playerHand: ApiCard[] = hand.map(r => ({ rank: r, suit: 'H' }));
          const dealerCard: ApiCard = { rank: state.dealerUp, suit: 'D' };
          const deckCount = Math.floor((state.decks * 52) - (state.hands.reduce((n,h)=>n+h.length, 0) + 1));
          
          const adviceResponse = await backendApi.getAdvice({
              player_hand: playerHand,
              dealer_card: dealerCard,
              deck_count: deckCount
          });
          
          sel(`adv-0`).textContent = adviceResponse.advice;
      } catch (error) {
          // Fallback to local calculation if API fails
          console.warn('Backend API unavailable, using local calculation:', error);
          const playerHand: Card[] = hand.map(rankToCard);
          const dealerHand: Card[] = [rankToCard(state.dealerUp)];
          const rules: GameRules = {
              isCsm: state.shuffler === 'csm',
              dealerRule: 'h17',
              doubleAfterSplit: true,
          };
          const advice = getBestAction(playerHand, dealerHand, state.tc, rules);
          sel(`adv-0`).textContent = advice;
      }
  } else if (idx === 0) {
      sel(`adv-0`).textContent = '—';
  }
}

/*** ---------- Helpers ---------- ***/
function sel<T extends HTMLElement>(id: string): T { return document.getElementById(id) as T; }

/*** ---------- Boot ---------- ***/
document.addEventListener('DOMContentLoaded', init);
