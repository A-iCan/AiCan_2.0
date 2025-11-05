// Blackjack Workhorse - AIS No-Build Harness
// S17, DAS, Late Surrender, Illustrious 18
// Multiplayer context (3 seats) → Single-seat advice (Seat 1 only)

const RANKS = ['A','2','3','4','5','6','7','8','9','T','J','Q','K'];
const seats = [{name:'You', hand:[]},{name:'Seat2', hand:[]},{name:'Seat3', hand:[]}];
const dealer = { up: null };

// Hi-Lo counting
function hiLo(rank){ 
  if('23456'.includes(rank)) return 1; 
  if('789'.includes(rank)) return 0; 
  return -1; 
}

// Card value
function cardValue(rank){ 
  if(rank==='A') return 11; 
  if('TJQK'.includes(rank)) return 10; 
  return parseInt(rank,10); 
}

// Hand value calculation
function handValue(cards){
  let total=0, aces=0;
  for(const r of cards){ 
    total+=cardValue(r); 
    if(r==='A') aces++; 
  }
  while(total>21 && aces>0){ total-=10; aces--; }
  return { total, soft: aces>0 };
}

// Verified S17 Basic Strategy (from lib/blackjack.ts)
const BASIC_S17 = {
  'Hard-21':'S','Hard-20':'S','Hard-19':'S','Hard-18':'S','Hard-17':'S',
  'Hard-18-9':'H','Hard-18-T':'H','Hard-18-A':'H',
  'Hard-16-2':'S','Hard-16-3':'S','Hard-16-4':'S','Hard-16-5':'S','Hard-16-6':'S',
  'Hard-16-7':'H','Hard-16-8':'H','Hard-16-9':'H','Hard-16-T':'Sur','Hard-16-A':'Sur',
  'Hard-15-2':'S','Hard-15-3':'S','Hard-15-4':'S','Hard-15-5':'S','Hard-15-6':'S',
  'Hard-15-7':'H','Hard-15-8':'H','Hard-15-9':'H','Hard-15-T':'Sur','Hard-15-A':'H',
  'Hard-14-2':'S','Hard-14-3':'S','Hard-14-4':'S','Hard-14-5':'S','Hard-14-6':'S',
  'Hard-14-7':'H','Hard-14-8':'H','Hard-14-9':'H','Hard-14-T':'H','Hard-14-A':'H',
  'Hard-13-2':'S','Hard-13-3':'S','Hard-13-4':'S','Hard-13-5':'S','Hard-13-6':'S',
  'Hard-13-7':'H','Hard-13-8':'H','Hard-13-9':'H','Hard-13-T':'H','Hard-13-A':'H',
  'Hard-12-2':'H','Hard-12-3':'H','Hard-12-4':'S','Hard-12-5':'S','Hard-12-6':'S',
  'Hard-12-7':'H','Hard-12-8':'H','Hard-12-9':'H','Hard-12-T':'H','Hard-12-A':'H',
  'Hard-11-2':'D','Hard-11-3':'D','Hard-11-4':'D','Hard-11-5':'D','Hard-11-6':'D',
  'Hard-11-7':'D','Hard-11-8':'D','Hard-11-9':'D','Hard-11-T':'D','Hard-11-A':'H',
  'Hard-10-2':'D','Hard-10-3':'D','Hard-10-4':'D','Hard-10-5':'D','Hard-10-6':'D',
  'Hard-10-7':'D','Hard-10-8':'D','Hard-10-9':'D','Hard-10-T':'H','Hard-10-A':'H',
  'Hard-9-2':'H','Hard-9-3':'D','Hard-9-4':'D','Hard-9-5':'D','Hard-9-6':'D',
  'Hard-9-7':'H','Hard-9-8':'H','Hard-9-9':'H','Hard-9-T':'H','Hard-9-A':'H',
  'Hard-8':'H','Soft-21':'S','Soft-20':'S',
  'Soft-19-2':'S','Soft-19-3':'S','Soft-19-4':'S','Soft-19-5':'S','Soft-19-6':'D',
  'Soft-19-7':'S','Soft-19-8':'S','Soft-19-9':'S','Soft-19-T':'S','Soft-19-A':'S',
  'Soft-18-2':'D','Soft-18-3':'D','Soft-18-4':'D','Soft-18-5':'D','Soft-18-6':'D',
  'Soft-18-7':'S','Soft-18-8':'S','Soft-18-9':'H','Soft-18-T':'H','Soft-18-A':'H',
  'Soft-17-2':'H','Soft-17-3':'D','Soft-17-4':'D','Soft-17-5':'D','Soft-17-6':'D',
  'Soft-17-7':'H','Soft-17-8':'H','Soft-17-9':'H','Soft-17-T':'H','Soft-17-A':'H',
  'Soft-16-4':'D','Soft-16-5':'D','Soft-16-6':'D',
  'Soft-15-4':'D','Soft-15-5':'D','Soft-15-6':'D',
  'Soft-14-5':'D','Soft-14-6':'D',
  'Soft-13-5':'D','Soft-13-6':'D',
  'Pair-A':'Sp','Pair-T':'S',
  'Pair-9-2':'Sp','Pair-9-3':'Sp','Pair-9-4':'Sp','Pair-9-5':'Sp','Pair-9-6':'Sp',
  'Pair-9-7':'S','Pair-9-8':'Sp','Pair-9-9':'Sp','Pair-9-T':'S','Pair-9-A':'S',
  'Pair-8':'Sp',
  'Pair-7-2':'Sp','Pair-7-3':'Sp','Pair-7-4':'Sp','Pair-7-5':'Sp','Pair-7-6':'Sp',
  'Pair-7-7':'Sp','Pair-7-8':'H','Pair-7-9':'H','Pair-7-T':'H','Pair-7-A':'H',
  'Pair-6-2':'Sp','Pair-6-3':'Sp','Pair-6-4':'Sp','Pair-6-5':'Sp','Pair-6-6':'Sp',
  'Pair-6-7':'H','Pair-6-8':'H','Pair-6-9':'H','Pair-6-T':'H','Pair-6-A':'H',
  'Pair-4-5':'Sp','Pair-4-6':'Sp',
  'Pair-3-2':'Sp','Pair-3-3':'Sp','Pair-3-4':'Sp','Pair-3-5':'Sp','Pair-3-6':'Sp',
  'Pair-3-7':'Sp','Pair-2-2':'Sp','Pair-2-3':'Sp','Pair-2-4':'Sp','Pair-2-5':'Sp',
  'Pair-2-6':'Sp','Pair-2-7':'Sp'
};

// Illustrious 18 Deviations (verified from lib/blackjack.ts)
const I18 = [
  {hand:'Hard-16',dealer:['T'],action:'S',index:0,dir:'gte'},
  {hand:'Hard-15',dealer:['T'],action:'S',index:4,dir:'gte'},
  {hand:'Pair-T',dealer:['5'],action:'Sp',index:6,dir:'gte'},
  {hand:'Pair-T',dealer:['6'],action:'Sp',index:5,dir:'gte'},
  {hand:'Hard-10',dealer:['T'],action:'D',index:4,dir:'gte'},
  {hand:'Hard-12',dealer:['3'],action:'S',index:2,dir:'gte'},
  {hand:'Hard-12',dealer:['2'],action:'S',index:3,dir:'gte'},
  {hand:'Hard-11',dealer:['A'],action:'D',index:1,dir:'gte'},
  {hand:'Hard-9',dealer:['2'],action:'D',index:1,dir:'gte'},
  {hand:'Hard-9',dealer:['7'],action:'D',index:3,dir:'gte'},
  {hand:'Hard-10',dealer:['A'],action:'D',index:4,dir:'gte'},
  {hand:'Hard-12',dealer:['4'],action:'H',index:0,dir:'lte'},
  {hand:'Hard-12',dealer:['5'],action:'H',index:-2,dir:'lte'},
  {hand:'Hard-12',dealer:['6'],action:'H',index:-1,dir:'lte'},
  {hand:'Hard-13',dealer:['2'],action:'H',index:-1,dir:'lte'},
  {hand:'Hard-13',dealer:['3'],action:'H',index:-2,dir:'lte'},
  {hand:'Hard-16',dealer:['9'],action:'Sur',index:5,dir:'gte'}
];

function classifyHand(cards){
  if(cards.length===2 && cards[0]===cards[1]) return {type:'Pair', val:cards[0]};
  const {total,soft} = handValue(cards);
  return {type: soft ? 'Soft':'Hard', val: total};
}

function bestAction(player, dealerUp, trueCount){
  const handClassification = classifyHand(player);
  const dealerCard = dealerUp==='A'?'A':(cardValue(dealerUp)===10?'T':dealerUp);
  
  // Illustrious 18 deviations first
  for (const deviation of I18) {
    const handMatch = deviation.hand === `${handClassification.type}-${handClassification.val}` || (deviation.hand==='Pair-T' && handClassification.type==='Pair' && cardValue(handClassification.val)===10);
    if (handMatch && deviation.dealer.includes(dealerCard)) {
      const ok = deviation.dir==='gte' ? trueCount>=deviation.index : trueCount<=deviation.index;
      if(ok) {
        const actionMap={S:'Stand',H:'Hit',D:'Double',Sp:'Split',Sur:'Surrender'};
        return actionMap[deviation.action] || deviation.action;
      }
    }
  }
  
  // Basic strategy lookup
  let key = `${handClassification.type}-${handClassification.val}-${dealerCard}`;
  let action = BASIC_S17[key];
  
  // Fallbacks for hard/soft totals
  if(!action && handClassification.type==='Hard'){
    action = BASIC_S17[`Hard-${handClassification.val}`];
    if(!action && handClassification.val>=17) action = 'S';
    if(!action && handClassification.val<=8) action = 'H';
  }
  if(!action && handClassification.type==='Soft'){
    action = BASIC_S17[`Soft-${handClassification.val}-${dealerCard}`];
    if(!action && handClassification.val>=20) action = 'S';
  }
  if(!action && handClassification.type==='Pair'){
    action = BASIC_S17[`Pair-${handClassification.val}-${dealerCard}`] || BASIC_S17[`Pair-${handClassification.val}`];
  }
  
  const actionMap = {S:'Stand',H:'Hit',D:'Double',Sp:'Split',Sur:'Surrender'};
  return actionMap[action] || 'Hit';
}

// Simple UI helpers
const createElement = (tagName,attrs,children)=>{const element=document.createElement(tagName); Object.assign(element,attrs||{}); if(children) children.forEach(child=>element.append(child)); return element;};
const createTextNode = textContent=>document.createTextNode(textContent);
const root = document.getElementById('app')||document.body;

const state = { runningCount:0, decks:6, decksRemaining:6, seatIdx:0 };

function render(){
  root.innerHTML='';
  
  // Count display
  const tc = (state.runningCount/Math.max(0.5,state.decksRemaining)).toFixed(2);
  const betSpread = Math.max(1, Math.floor(parseFloat(tc))-1);
  
  const header = createElement('div',{style:'margin-bottom:20px;padding:12px;background:#f0f0f0;border-radius:4px'},[
    createElement('h3',{},[ createTextNode('Count Status')]),
    createElement('div',{},[ createTextNode(`Running Count: ${state.runningCount}`)]),
    createElement('div',{},[ createTextNode(`True Count: ${tc}`)]),
    createElement('div',{},[ createTextNode(`Bet Spread (TC-1): ${betSpread} units`)])
  ]);
  
  // Target selector
  const select=createElement('select',{onchange:e=>{state.seatIdx=e.target.value; render()}});
  seats.forEach((seat,i)=>select.append(createElement('option',{value:i},[createTextNode(seat.name)])));
  select.append(createElement('option',{value:'dealer'},[createTextNode('Dealer Up-Card')]));
  const tgt = createElement('div',{style:'margin:12px 0'},[createTextNode('Add card to: '), select]);
  
  // Rank buttons
  const ranks = createElement('div',{style:'margin:12px 0'}, RANKS.map(r=>createElement('button',{innerText:r,onclick:()=>addRank(r)})));
  
  // Table display
  const board = createElement('div',{style:'margin:20px 0;padding:12px;background:#fafafa;border-radius:4px'},[
    createElement('h3',{},[ createTextNode('Table')]),
    createElement('div',{},[ createTextNode(`Dealer: ${dealer.up||'(none)'}`)]),
    ...seats.map(s=>createElement('div',{},[ createTextNode(`${s.name}: ${s.hand.join(' ') || '(empty)'}`)])),
    createElement('hr',{style:'margin:12px 0'}),
    createElement('div',{className:'advice'},[ createTextNode(`Advice: ${computeAdvice()}`)])
  ]);
  
  const clear = createElement('button',{onclick:()=>{seats.forEach(s=>s.hand=[]);dealer.up=null;state.runningCount=0;state.decksRemaining=state.decks;render();},style:'background:#ff6666;color:white'},[createTextNode('Clear All')]);
  
  root.append(header,tgt,ranks,board,clear);
}

function addRank(r){
  state.runningCount += hiLo(r);
  state.decksRemaining = Math.max(0.5, state.decks - (seenCards()+1)/52);
  const sel = document.querySelector('select').value;
  if(sel==='dealer'){ dealer.up = r; }
  else { seats[+sel].hand.push(r); }
  render();
}

function seenCards(){ 
  return seats.reduce((n,s)=>n+s.hand.length,0)+(dealer.up?1:0); 
}

function computeAdvice(){
  if(!dealer.up || seats[0].hand.length===0) return 'Waiting for hand...';
  const tc = state.runningCount/Math.max(0.5,state.decksRemaining);
  return bestAction(seats[0].hand, dealer.up, tc);
}

// Initialize
render();
