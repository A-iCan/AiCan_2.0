import React, { useEffect, useMemo, useReducer, useRef, useCallback } from 'react';
import { ALL_RANKS, Rank, Card, Advice, TableState, Action, DealerRule, PayoutRule, Seat } from './types';
import { getCardCountValue, getAdvice } from './lib/blackjack';

// ---- Reducer ----
const uid = () => Math.random().toString(36).slice(2);

const initialSeats = (n = 3): Seat[] =>
  Array.from({ length: n }, (_, i) => ({ id: `seat-${i+1}`, ranks: ['', ''], advice: 'PENDING', isIndexPlay: false }));

const initialState: TableState = {
  numberOfDecks: 6,
  dealerRule: 's17',
  payoutRule: '3:2',

  runningCount: 0,
  cardsOnTable: [],
  uncertainDetections: [],
  manualCards: [],

  seats: initialSeats(3),
  dealerRank: '',

  captureMode: 'camera',
  isCapturing: false,
  isLoading: false,
  error: null,
  showManualInput: false,

  history: (() => {
    try { return JSON.parse(localStorage.getItem('blackjackHistoryMulti') || '[]'); } catch { return []; }
  })(),
};

function reducer(state: TableState, action: Action): TableState {
  switch (action.type) {
    case 'SET_RULE': return { ...state, [action.key]: action.value };
    case 'SET_DEALER': return { ...state, dealerRank: action.rank };
    case 'ADD_SEAT': return { ...state, seats: [...state.seats, { id: `seat-${uid()}`, ranks: ['', ''], advice: 'PENDING', isIndexPlay: false }] };
    case 'REMOVE_SEAT': return { ...state, seats: state.seats.filter(s => s.id !== action.seatId) };
    case 'SET_SEAT_CARD': {
      return {
        ...state,
        seats: state.seats.map(s => s.id === action.seatId ? { ...s, ranks: s.ranks.map((r, i) => i === action.index ? action.rank : r) } : s),
      };
    }
    case 'ADD_SEAT_CARD_SLOT':
      return { ...state, seats: state.seats.map(s => s.id === action.seatId ? (s.ranks.length < 8 ? { ...s, ranks: [...s.ranks, ''] } : s) : s) };
    case 'REMOVE_SEAT_CARD_SLOT':
      return { ...state, seats: state.seats.map(s => s.id === action.seatId ? { ...s, ranks: s.ranks.filter((_, i) => i !== action.index) } : s) };
    case 'SET_CAPTURE_MODE': return { ...state, captureMode: action.mode };
    case 'CAPTURE_START': return { ...state, isCapturing: true, isLoading: true, error: null };
    case 'CAPTURE_STOP': return { ...state, isCapturing: false, isLoading: false };
    case 'SET_LOADING': return { ...state, isLoading: !!action.value };
    case 'SET_ERROR': return { ...state, error: action.message, isCapturing: action.message ? false : state.isCapturing };
    case 'RESET_SHOE': return { ...state, runningCount: 0, cardsOnTable: [], uncertainDetections: [], manualCards: [], error: null };
    case 'PUSH_CARDS': return { ...state, cardsOnTable: [...state.cardsOnTable, ...action.cards], uncertainDetections: action.uncertain };
    case 'SET_RUNNING_COUNT': return { ...state, runningCount: state.runningCount + action.delta };
    case 'WRITE_HISTORY': return { ...state, history: [action.entry, ...state.history].slice(0, 100) };
    case 'CLEAR_HISTORY': return { ...state, history: [] };
    case 'SYNC_SEAT_ADVICE': {
      return { ...state, seats: state.seats.map(s => s.id === action.seatId ? { ...s, advice: action.advice, isIndexPlay: action.isIndexPlay } : s) };
    }
    // Manual card input cases
    case 'TOGGLE_MANUAL_INPUT': {
      return { ...state, showManualInput: !state.showManualInput };
    }
    case 'ADD_MANUAL_CARD': {
      const newManualCard = { ...action.card, id: uid(), timestamp: Date.now() };
      return { ...state, manualCards: [...state.manualCards, newManualCard] };
    }
    case 'REMOVE_MANUAL_CARD': {
      return { ...state, manualCards: state.manualCards.filter(c => c.id !== action.cardId) };
    }
    case 'CLEAR_MANUAL_CARDS': {
      return { ...state, manualCards: [] };
    }
    case 'CONFIRM_MANUAL_CARDS': {
      if (state.manualCards.length === 0) return state;
      const cardsToAdd = state.manualCards.map(({ id, timestamp, ...card }) => card);
      const delta = cardsToAdd.reduce((acc, c) => acc + getCardCountValue(c), 0);
      return {
        ...state,
        cardsOnTable: [...state.cardsOnTable, ...cardsToAdd],
        runningCount: state.runningCount + delta,
        manualCards: [],
        showManualInput: false,
      };
    }
    default: return state;
  }
}

// ---- App ----
export default function App() {
  const [state, dispatch] = useReducer(reducer, initialState);

  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const analysisTimeoutRef = useRef<number | null>(null);
  const [stream, setStream] = React.useState<MediaStream | null>(null);

  const dealerCard: Card | null = state.dealerRank ? { rank: state.dealerRank as Rank, suit: 'S' } : null;
  const decksRemaining = useMemo(() => (state.numberOfDecks * 52 - state.cardsOnTable.length) / 52, [state.numberOfDecks, state.cardsOnTable.length]);
  const trueCount = decksRemaining > 0 ? state.runningCount / Math.max(0.5, decksRemaining) : 0;

  // House edge + advantage (keep your current model)
  const houseEdge = useMemo(() => {
    let edge = -0.005;
    if (state.payoutRule === '6:5') edge += 0.0135;
    if (state.dealerRule === 'h17') edge += 0.0021;
    if (state.numberOfDecks === 1) edge -= 0.0002;
    else if (state.numberOfDecks === 2) edge += 0.0035;
    else if (state.numberOfDecks === 4) edge += 0.0051;
    else if (state.numberOfDecks === 8) edge += 0.0061;
    return edge;
  }, [state.payoutRule, state.dealerRule, state.numberOfDecks]);
  const playerAdvantage = (trueCount * 0.005) - houseEdge;

  // Capture controls (kept simple, same behavior as your current app)
  const startCapture = useCallback(async () => {
    try {
      dispatch({ type: 'SET_ERROR', message: null });
      dispatch({ type: 'CAPTURE_START' });
      const mediaStream = state.captureMode === 'camera'
        ? await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })
        : await navigator.mediaDevices.getDisplayMedia({ video: true });

      setStream(mediaStream);
      if (videoRef.current) videoRef.current.srcObject = mediaStream;
    } catch (err) {
      dispatch({ type: 'SET_ERROR', message: `Failed to start ${state.captureMode} capture. Please grant permissions.` });
      dispatch({ type: 'CAPTURE_STOP' });
    } finally {
      dispatch({ type: 'SET_LOADING', value: false });
    }
  }, [state.captureMode]);

  const stopCapture = useCallback(() => {
    if (stream) stream.getTracks().forEach(t => t.stop());
    setStream(null);
    dispatch({ type: 'CAPTURE_STOP' });
  }, [stream]);

  const analyzeFrame = useCallback(async () => {
    if (!videoRef.current || !canvasRef.current || state.isLoading) return;
    const video = videoRef.current;
    if (video.videoWidth === 0 || video.videoHeight === 0) return;

    dispatch({ type: 'SET_LOADING', value: true });
    const canvas = canvasRef.current;
    canvas.width = video.videoWidth; canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    if (!ctx) { dispatch({ type: 'SET_ERROR', message: 'Canvas context not available' }); dispatch({ type: 'SET_LOADING', value: false }); return; }
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    const base64Image = canvas.toDataURL('image/jpeg', 0.5).split(',')[1];

    try {
      // wire in your identifyCardsInImage adapter if desired
      // const detections = await identifyCardsInImage(base64Image);
      const detections: { rank: Rank; suit: 'H'|'D'|'C'|'S'; confidence: number; reasoning?: string }[] = []; // placeholder
      const CONF = 0.7;
      const confident = detections.filter(d => d.confidence >= CONF);
      const uncertain = detections.filter(d => d.confidence < CONF);

      // compute delta vs existing table
      const prev = new Map(state.cardsOnTable.map(c => [`${c.rank}${c.suit}`, 0]));
      state.cardsOnTable.forEach(c => prev.set(`${c.rank}${c.suit}`, (prev.get(`${c.rank}${c.suit}`) || 0) + 1));
      const cur = new Map<string, number>();
      confident.forEach(c => cur.set(`${c.rank}${c.suit}`, (cur.get(`${c.rank}${c.suit}`) || 0) + 1));
      const newCards: Card[] = [];
      cur.forEach((count, key) => {
        const prevCount = prev.get(key) || 0;
        if (count > prevCount) {
          const rank = key[0] as Rank;
          const suit = key[1] as 'H'|'D'|'C'|'S';
          for (let i=0;i<count-prevCount;i++) newCards.push({ rank, suit });
        }
      });

      if (newCards.length) {
        const delta = newCards.reduce((acc, c) => acc + getCardCountValue(c), 0);
        dispatch({ type: 'SET_RUNNING_COUNT', delta });
        dispatch({ type: 'PUSH_CARDS', cards: newCards, uncertain });
      } else {
        dispatch({ type: 'PUSH_CARDS', cards: [], uncertain });
      }
    } catch (err: any) {
      if (String(err?.message || '').includes('RESOURCE_EXHAUSTED')) {
        dispatch({ type: 'SET_ERROR', message: 'Rate limit reached. Stopping analysis. Please wait and restart.' });
        stopCapture();
      } else {
        dispatch({ type: 'SET_ERROR', message: 'AI analysis failed. Analysis has stopped.' });
      }
      throw err;
    } finally {
      dispatch({ type: 'SET_LOADING', value: false });
    }
  }, [state.cardsOnTable, state.isLoading, stopCapture]);

  useEffect(() => {
    if (!state.isCapturing) return;
    const loop = async () => {
      try {
        await analyzeFrame();
        analysisTimeoutRef.current = window.setTimeout(loop, 2500);
      } catch {
        // stop loop on error
      }
    };
    loop();
    return () => { if (analysisTimeoutRef.current) window.clearTimeout(analysisTimeoutRef.current); analysisTimeoutRef.current = null; };
  }, [state.isCapturing, analyzeFrame]);

  // Compute advice per seat
  useEffect(() => {
    if (!dealerCard) {
      state.seats.forEach(s => dispatch({ type: 'SYNC_SEAT_ADVICE', seatId: s.id, advice: 'PENDING', isIndexPlay: false }));
      return;
    }

    for (const seat of state.seats) {
      const player: Card[] = seat.ranks.filter((r): r is Rank => !!r).map(r => ({ rank: r, suit: 'S' }));
      if (player.length >= 2) {
        const bs = getAdvice(player, dealerCard, 0, state.dealerRule as DealerRule);
        const idx = getAdvice(player, dealerCard, trueCount, state.dealerRule as DealerRule);
        const isIdx = bs !== idx;
        dispatch({ type: 'SYNC_SEAT_ADVICE', seatId: seat.id, advice: idx, isIndexPlay: isIdx });

        if (idx !== 'PENDING' && idx !== 'INVALID') {
          dispatch({
            type: 'WRITE_HISTORY',
            entry: { id: new Date().toISOString() + Math.random(), seatId: seat.id, playerHand: player, dealer: dealerCard, advice: idx }
          });
        }
      } else {
        dispatch({ type: 'SYNC_SEAT_ADVICE', seatId: seat.id, advice: 'PENDING', isIndexPlay: false });
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state.seats.map(s => s.ranks.join('')).join('|'), state.dealerRank, trueCount, state.dealerRule]);

  useEffect(() => { localStorage.setItem('blackjackHistoryMulti', JSON.stringify(state.history)); }, [state.history]);
  useEffect(() => () => { if (stream) stream.getTracks().forEach(t => t.stop()); if (analysisTimeoutRef.current) clearTimeout(analysisTimeoutRef.current!); }, [stream]);

  const bettingAdvice = useMemo(() => {
    if (trueCount >= 5) return { units: '8-12x', text: 'Maximum Bet' };
    if (trueCount >= 3) return { units: '4x', text: 'Aggressive Bet' };
    if (trueCount >= 2) return { units: '2x', text: 'Moderate Bet' };
    if (trueCount >= 1) return { units: '1-2x', text: 'Ramp Bets' };
    return { units: '1x', text: 'Minimum Bet' };
  }, [trueCount]);

  const handleSeatRank = (seatId: string, index: number, rank: Rank | '') =>
    dispatch({ type: 'SET_SEAT_CARD', seatId, index, rank });
  const addSeat = () => dispatch({ type: 'ADD_SEAT' });
  const removeSeat = (seatId: string) => dispatch({ type: 'REMOVE_SEAT', seatId });
  const addSeatSlot = (seatId: string) => dispatch({ type: 'ADD_SEAT_CARD_SLOT', seatId });
  const removeSeatSlot = (seatId: string, index: number) => dispatch({ type: 'REMOVE_SEAT_CARD_SLOT', seatId, index });

  return (
    <div className="min-h-screen bg-[#111827] text-gray-200 p-4 sm:p-6 lg:p-8">
      <canvas ref={canvasRef} className="hidden"></canvas>
      <div className="max-w-7xl mx-auto">
        <header className="text-center mb-8">
          <h1 className="text-4xl sm:text-5xl font-bold text-white tracking-tight">
            Blackjack AI <span className="text-emerald-400">Card Counter</span>
          </h1>
          <p className="text-gray-400 mt-2">Simple, reliable, multiplayer workhorse. Index-play smart.</p>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Left: Video + Controls */}
          <div className="flex flex-col gap-6">
            <div className="bg-[#1F2937] p-4 rounded-lg border border-gray-700">
              <video ref={videoRef} autoPlay playsInline muted className={`w-full rounded-md aspect-video bg-black object-cover ${!state.isCapturing ? 'hidden' : ''}`}></video>
              {!state.isCapturing && (
                <div className="aspect-video w-full flex flex-col items-center justify-center bg-black rounded-md">
                  <p className="text-gray-400">Video feed is off</p>
                  <p className="text-sm text-gray-500">Start capture to begin</p>
                </div>
              )}
            </div>

            <div className="bg-[#1F2937] p-4 rounded-lg border border-gray-700">
              <h3 className="text-lg font-semibold text-center mb-4">Session Controls</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="flex rounded-md">
                  <button onClick={() => dispatch({ type: 'SET_CAPTURE_MODE', mode: 'camera' })} className={`flex-1 px-4 py-2 border text-sm rounded-l-md ${state.captureMode==='camera' ? 'bg-emerald-500 text-white border-emerald-500' : 'bg-gray-700 text-gray-300 border-gray-600'}`}>Camera</button>
                  <button onClick={() => dispatch({ type: 'SET_CAPTURE_MODE', mode: 'screen' })} className={`flex-1 px-4 py-2 border text-sm rounded-r-md ${state.captureMode==='screen' ? 'bg-emerald-500 text-white border-emerald-500' : 'bg-gray-700 text-gray-300 border-gray-600'}`}>Screen</button>
                </div>
                <div>
                  {!state.isCapturing ? (
                    <button onClick={startCapture} disabled={state.isLoading} className="w-full h-full bg-emerald-500 hover:bg-emerald-600 text-white font-bold py-2 px-4 rounded-md">{state.isLoading ? 'Starting...' : 'Start Capture'}</button>
                  ) : (
                    <button onClick={stopCapture} className="w-full h-full bg-rose-500 hover:bg-rose-600 text-white font-bold py-2 px-4 rounded-md">Stop Capture</button>
                  )}
                </div>
                <button onClick={() => dispatch({ type: 'RESET_SHOE' })} className="sm:col-span-2 w-full bg-blue-500 hover:bg-blue-600 text-white font-bold py-2 px-4 rounded-md">Reset Shoe</button>
              </div>
              {state.error && <p className="text-red-400 text-sm mt-4 text-center">{state.error}</p>}
              {state.isLoading && <p className="text-blue-400 text-sm mt-4 text-center animate-pulse">Analyzing frame...</p>}
            </div>

            {state.uncertainDetections.length > 0 && (
              <div className="bg-[#1F2937] p-4 rounded-lg border border-yellow-600/50">
                <h3 className="text-lg font-semibold text-center mb-3 text-yellow-400">Uncertain Detections</h3>
                <div className="flex flex-wrap gap-3">
                  {state.uncertainDetections.map((c, i) => (
                    <div key={i} className="bg-[#374151] p-2 rounded-md text-center">
                      <p className="font-bold">{c.rank}{c.suit}</p>
                      <p className="text-xs text-yellow-400">{Math.round(c.confidence * 100)}%</p>
                    </div>
                  ))}
                </div>
                <p className="text-xs text-gray-500 mt-2">These are not counted until confirmed by confidence threshold.</p>
              </div>
            )}

            <button onClick={() => dispatch({ type: 'TOGGLE_MANUAL_INPUT' })} className="w-full bg-purple-500 hover:bg-purple-600 text-white font-bold py-2 px-4 rounded-md">
              {state.showManualInput ? '✕ Close Manual Input' : '+ Add Cards Manually'}
            </button>

            {state.showManualInput && (
              <ManualCardInputDialog state={state} dispatch={dispatch} />
            )}

            <div className="bg-[#1F2937] p-4 rounded-lg border border-gray-700">
              <h3 className="text-lg font-semibold text-center mb-4">Game Rules</h3>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div><label className="block text-sm mb-1">Decks</label><input type="number" min={1} max={8} value={state.numberOfDecks} onChange={e => dispatch({ type: 'SET_RULE', key: 'numberOfDecks', value: parseInt(e.target.value||'6',10) })} className="w-full bg-[#374151] border border-gray-600 rounded-md py-2 px-3"/></div>
                <div><label className="block text-sm mb-1">BJ Payout</label><select value={state.payoutRule} onChange={e => dispatch({ type: 'SET_RULE', key: 'payoutRule', value: e.target.value as PayoutRule })} className="w-full bg-[#374151] border border-gray-600 rounded-md py-2 px-2"><option value="3:2">3 : 2</option><option value="6:5">6 : 5</option></select></div>
                <div><label className="block text-sm mb-1">Dealer S17</label><select value={state.dealerRule} onChange={e => dispatch({ type: 'SET_RULE', key: 'dealerRule', value: e.target.value as DealerRule })} className="w-full bg-[#374151] border border-gray-600 rounded-md py-2 px-2"><option value="h17">Hits</option><option value="s17">Stands</option></select></div>
              </div>
            </div>
          </div>

          {/* Right: Stats + Multiplayer Seats */}
          <div className="flex flex-col gap-6">
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
              <Stat label="Running Count" value={state.runningCount} />
              <Stat label="True Count" value={trueCount.toFixed(2)} />
              <Stat label="Cards Seen" value={state.cardsOnTable.length} />
              <Stat label="House Edge" value={`${(houseEdge * 100).toFixed(2)}%`} />
              <Stat label="Player Adv." value={`${(playerAdvantage * 100).toFixed(2)}%`} />
              <Stat label="Decks Left" value={decksRemaining.toFixed(1)} />
            </div>

            <div className="bg-[#1F2937] p-4 rounded-lg border border-gray-700 space-y-4">
              <h3 className="text-lg font-semibold text-center">Dealer Up Card</h3>
              <select value={state.dealerRank} onChange={e => dispatch({ type: 'SET_DEALER', rank: e.target.value as Rank | '' })} className="w-full sm:w-1/2 md:w-1/3 bg-[#374151] border border-gray-600 rounded-md py-2 px-2">
                <option value="">--</option>
                {ALL_RANKS.map(r => <option key={`d-${r}`} value={r}>{r}</option>)}
              </select>
              {state.dealerRank === 'A' && trueCount >= 3 && (
                <p className="text-xs text-purple-300">Insurance favorable (True Count ≥ 3).</p>
              )}
            </div>

            <div className="bg-[#1F2937] p-4 rounded-lg border border-gray-700">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-lg font-semibold">Seats</h3>
                <div className="flex gap-2">
                  <button onClick={addSeat} className="px-3 py-1 bg-emerald-600 rounded-md">Add Seat</button>
                </div>
              </div>

              <div className="space-y-4">
                {state.seats.map(seat => (
                  <div key={seat.id} className="bg-[#111827] p-3 rounded-md border border-gray-700">
                    <div className="flex items-center justify-between mb-2">
                      <h4 className="font-semibold">Seat {seat.id}</h4>
                      <div className="flex gap-2">
                        <span className={`px-2 py-1 rounded text-xs ${seat.isIndexPlay ? 'bg-purple-500/20 text-purple-300' : 'bg-gray-600/20 text-gray-300'}`}>
                          {seat.isIndexPlay ? 'Index Play' : 'Basic Play'}
                        </span>
                        {state.seats.length > 1 && <button onClick={() => removeSeat(seat.id)} className="text-sm text-rose-300">Remove</button>}
                      </div>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
                      {seat.ranks.map((r, i) => (
                        <div key={i} className="relative">
                          <select value={r} onChange={e => handleSeatRank(seat.id, i, e.target.value as Rank | '')} className="w-full bg-[#374151] border border-gray-600 rounded-md py-2 pl-3 pr-8">
                            <option value="">--</option>
                            {ALL_RANKS.map(rr => <option key={`${seat.id}-${i}-${rr}`} value={rr}>{rr}</option>)}
                          </select>
                          {seat.ranks.length > 2 && (
                            <button onClick={() => removeSeatSlot(seat.id, i)} className="absolute right-1 top-1/2 -translate-y-1/2 text-gray-400 hover:text-white">✕</button>
                          )}
                        </div>
                      ))}
                      {seat.ranks.length < 8 && (
                        <button onClick={() => addSeatSlot(seat.id)} className="w-full border-2 border-dashed border-gray-600 rounded-md text-gray-500 hover:text-white">+</button>
                      )}
                    </div>

                    <div className="mt-3 text-sm">
                      <span className="uppercase text-gray-400">Advice:</span>{' '}
                      <strong className={{
                        'HIT': 'text-emerald-300',
                        'STAND': 'text-rose-300',
                        'DOUBLE': 'text-blue-300',
                        'SPLIT': 'text-yellow-300',
                        'SURRENDER': 'text-gray-300',
                        'PENDING': 'text-gray-400',
                        'INVALID': 'text-gray-400',
                      }[seat.advice]}>{seat.advice}</strong>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-[#1F2937] p-4 rounded-lg border border-gray-700 text-center">
              <p className="text-sm text-gray-400 uppercase">Betting Advice</p>
              <p className="text-2xl font-bold text-blue-300">{bettingAdvice.units}</p>
              <p className="text-sm text-gray-300">{bettingAdvice.text}</p>
            </div>

            <div className="bg-[#1F2937] p-4 rounded-lg border border-gray-700">
              <div className="flex justify-between items-center mb-3">
                <h3 className="text-lg font-semibold">Hand History</h3>
                {state.history.length > 0 && <button onClick={() => dispatch({ type: 'CLEAR_HISTORY' })} className="text-sm text-blue-300">Clear</button>}
              </div>
              <div className="max-h-48 overflow-y-auto space-y-2 pr-2">
                {state.history.length === 0 ? (
                  <p className="text-gray-500 text-center py-4">No hands recorded yet.</p>
                ) : (
                  state.history.map(h => (
                    <div key={h.id} className="bg-[#374151] p-2 rounded-md flex justify-between items-center text-sm">
                      <div><span className="font-semibold text-gray-300">{h.seatId}:</span> {h.playerHand.map(c => c.rank).join(', ')} vs <span className="font-semibold text-gray-300">D:</span> {h.dealer.rank}</div>
                      <span className="font-bold px-2 py-1 rounded-md text-xs bg-gray-500/20">{h.advice}</span>
                    </div>
                  ))
                )}
              </div>
            </div>

          </div>
        </div>
      </div>
    </div>
  );
}

const Stat: React.FC<{ label: string; value: string | number }> = ({ label, value }) => (
  <div className="bg-[#1F2937] p-4 rounded-lg text-center border border-gray-700">
    <p className="text-xs text-gray-400 uppercase tracking-wider">{label}</p>
    <p className="text-3xl font-bold">{value}</p>
  </div>
);

const ManualCardInputDialog: React.FC<{ state: TableState; dispatch: React.Dispatch<Action> }> = ({ state, dispatch }) => {
  const [selectedRank, setSelectedRank] = React.useState<Rank | ''>('');
  const [selectedSuit, setSelectedSuit] = React.useState<Suit>('H');

  const handleAddCard = () => {
    if (selectedRank) {
      dispatch({ type: 'ADD_MANUAL_CARD', card: { rank: selectedRank, suit: selectedSuit } });
      setSelectedRank('');
      setSelectedSuit('H');
    }
  };

  return (
    <div className="bg-[#1F2937] p-4 rounded-lg border border-purple-500/50">
      <h3 className="text-lg font-semibold text-center mb-4 text-purple-300">Manual Card Input</h3>

      <div className="space-y-4">
        <p className="text-sm text-gray-400 text-center">
          Use this to manually add cards if image detection is inaccurate or unavailable.
        </p>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-sm text-gray-300 mb-2">Rank</label>
            <select
              value={selectedRank}
              onChange={e => setSelectedRank(e.target.value as Rank | '')}
              className="w-full bg-[#374151] border border-gray-600 rounded-md py-2 px-2 text-sm"
            >
              <option value="">--Select--</option>
              {ALL_RANKS.map(r => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm text-gray-300 mb-2">Suit</label>
            <select
              value={selectedSuit}
              onChange={e => setSelectedSuit(e.target.value as Suit)}
              className="w-full bg-[#374151] border border-gray-600 rounded-md py-2 px-2 text-sm"
            >
              <option value="H">♥ Hearts</option>
              <option value="D">♦ Diamonds</option>
              <option value="C">♣ Clubs</option>
              <option value="S">♠ Spades</option>
            </select>
          </div>
        </div>

        <button
          onClick={handleAddCard}
          disabled={!selectedRank}
          className="w-full bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 text-white font-bold py-2 px-4 rounded-md"
        >
          {selectedRank && selectedSuit ? `Add ${selectedRank}${selectedSuit}` : 'Select Rank & Suit'}
        </button>
      </div>

      {state.manualCards.length > 0 && (
        <div className="mt-4 pt-4 border-t border-purple-500/30">
          <h4 className="text-sm font-semibold text-purple-300 mb-2">Cards to Add ({state.manualCards.length})</h4>
          <div className="flex flex-wrap gap-2 mb-3">
            {state.manualCards.map((card, i) => (
              <div
                key={card.id}
                className="bg-purple-600/20 border border-purple-400 rounded-md px-3 py-2 flex items-center gap-2"
              >
                <span className="font-semibold">{card.rank}{card.suit}</span>
                <button
                  onClick={() => dispatch({ type: 'REMOVE_MANUAL_CARD', cardId: card.id })}
                  className="text-purple-300 hover:text-red-400 text-xs font-bold"
                >
                  ✕
                </button>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-2 gap-2">
            <button
              onClick={() => dispatch({ type: 'CLEAR_MANUAL_CARDS' })}
              className="bg-red-600 hover:bg-red-700 text-white font-bold py-2 px-4 rounded-md text-sm"
            >
              Clear All
            </button>
            <button
              onClick={() => dispatch({ type: 'CONFIRM_MANUAL_CARDS' })}
              className="bg-green-600 hover:bg-green-700 text-white font-bold py-2 px-4 rounded-md text-sm"
            >
              Confirm & Add
            </button>
          </div>

          <p className="text-xs text-gray-500 mt-2">
            These cards will be added to the shoe and counted in the running count.
          </p>
        </div>
      )}
    </div>
  );
};

