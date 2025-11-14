import { Card, Rank, Advice, HandValue, DealerRule } from '../types';

// --- Hi-Lo tag ---
export const getCardCountValue = (card: Card): number => {
  if (['T','J','Q','K','A'].includes(card.rank)) return -1;
  if (['2','3','4','5','6'].includes(card.rank)) return 1;
  return 0;
};

// --- Hand value ---
export const getHandNumericValue = (hand: Card[]): HandValue => {
  let total = 0, aces = 0;
  for (const c of hand) {
    if (c.rank === 'A') { aces++; total += 11; }
    else if (['K','Q','J','T'].includes(c.rank)) total += 10;
    else total += parseInt(c.rank as string, 10);
  }
  while (total > 21 && aces > 0) { total -= 10; aces--; }
  return { total, soft: aces > 0 && total <= 21 };
};

// --- Dealer upcard normalization (A=11, T/J/Q/K=10, 2..9=int) ---
const dealerRankToNumber = (r: Rank): number => {
  if (r === 'A') return 11;
  if (['T','J','Q','K'].includes(r)) return 10;
  return parseInt(r as string, 10);
};

// --- Illustrious 18 (S17 baseline; use H17 to tweak a small subset) ---
type Dev = { key: string; index: number; cmp: 'gte' | 'lte'; action: Advice };
const devs: Dev[] = [
  // Insurance
  { key: 'INSURANCE-A', index: 3, cmp: 'gte', action: 'STAND' }, // (special case handled below, action placeholder)

  // Stand on 16 vs 10 at TC >= 0
  { key: 'HARD-16-10', index: 0, cmp: 'gte', action: 'STAND' },
  // Stand on 15 vs 10 at TC >= 4
  { key: 'HARD-15-10', index: 4, cmp: 'gte', action: 'STAND' },

  // Split 10,10 vs 5/6 (aggressive index)
  { key: 'PAIR-10-5', index: 6, cmp: 'gte', action: 'SPLIT' },
  { key: 'PAIR-10-6', index: 4, cmp: 'gte', action: 'SPLIT' }, // CORRECTED: was 5, now 4 per canonical I18

  // Double 10 vs 10 at TC >= 4
  { key: 'HARD-10-10', index: 4, cmp: 'gte', action: 'DOUBLE' },

  // 12 vs 3 at TC >= 2; 12 vs 2 at TC >= 3
  { key: 'HARD-12-3', index: 2, cmp: 'gte', action: 'STAND' },
  { key: 'HARD-12-2', index: 3, cmp: 'gte', action: 'STAND' },

  // 11 vs Ace at TC >= 1
  { key: 'HARD-11-11', index: 1, cmp: 'gte', action: 'DOUBLE' },

  // 9 vs 2 at TC >= 1; 9 vs 7 at TC >= 3
  { key: 'HARD-9-2', index: 1, cmp: 'gte', action: 'DOUBLE' },
  { key: 'HARD-9-7', index: 3, cmp: 'gte', action: 'DOUBLE' },

  // 10 vs Ace at TC >= 4
  { key: 'HARD-10-11', index: 4, cmp: 'gte', action: 'DOUBLE' },

  // Negative index reversals
  { key: 'HARD-12-4', index: 0, cmp: 'lte', action: 'HIT' },
  { key: 'HARD-12-5', index: -2, cmp: 'lte', action: 'HIT' },
  { key: 'HARD-12-6', index: -1, cmp: 'lte', action: 'HIT' },
  { key: 'HARD-13-2', index: -1, cmp: 'lte', action: 'HIT' },
  { key: 'HARD-13-3', index: -2, cmp: 'lte', action: 'HIT' },

  // Surrender 16 vs 9 at TC >= 5
  { key: 'HARD-16-9', index: 5, cmp: 'gte', action: 'SURRENDER' },
];

// --- Basic Strategy (S17 baseline; H17 tweaks inline) ---
export const getAdvice = (player: Card[], dealer: Card, trueCount: number, dealerRule: DealerRule): Advice => {
  if (player.length < 2 || !dealer) return 'PENDING';

  const pv = getHandNumericValue(player);
  const du = dealerRankToNumber(dealer.rank);

  // natural / bust guardrails
  if (pv.total > 21) return 'INVALID';
  if (pv.total === 21 && player.length === 2) return 'STAND';

  // Check if this is a pair (needed for deviation logic)
  const isPair = player.length === 2 && player[0].rank === player[1].rank;
  const pair10 = isPair && ['T','J','Q','K'].includes(player[0].rank);
  
  // Pair splitting (standard S17) - but check deviations first for pairs of 10s
  if (isPair && !pair10) {
    const r = player[0].rank;
    if (r === 'A' || r === '8') return 'SPLIT';
    if (r === '9') { if (![7,10,11].includes(du)) return 'SPLIT'; else /* 9 vs 7/10/A */ return 'STAND'; }
    if (r === '7') { if (du <= 7) return 'SPLIT'; }
    if (r === '6') { if (du <= 6) return 'SPLIT'; }
    // Pair of 5s: treat as Hard 10 (never split, follow hard 10 logic below)
    if (r === '5') {
      // Hard 10 vs 2-9 = Double, vs 10/A = Hit
      return (du <= 9) ? 'DOUBLE' : 'HIT';
    }
    if (r === '4') { if (du === 5 || du === 6) return 'SPLIT'; }
    if (r === '2' || r === '3') { if (du <= 7) return 'SPLIT'; }
  }

  // Apply Illustrious 18 deviations (includes Insurance)
  // Insurance special: only when dealer Ace up and index condition
  if (dealer.rank === 'A') {
    const insuranceDev = devs.find(d => d.key === 'INSURANCE-A');
    if (insuranceDev && trueCount >= insuranceDev.index) {
      // In a simple UI, surface via a badge or string; real table action is side-bet
      // We do not return 'INSURANCE' as an Advice type (keeps UI simple).
      // You can show a UI note if dealer A and TC>=3.
    }
  }
  // Build hand key for deviation lookup
  const handKey = (() => {
    if (pair10) return `PAIR-10-${du}`;
    const label = pv.soft ? 'SOFT' : 'HARD';
    return `${label}-${pv.total}-${du}`;
  })();

  for (const d of devs) {
    if (d.key === handKey) {
      const ok = d.cmp === 'gte' ? (trueCount >= d.index) : (trueCount <= d.index);
      if (ok) return d.action;
    }
  }
  
  // For pairs of 10s, if no deviation triggered, default to stand
  if (pair10) return 'STAND';

  // Soft totals (S17 baseline, small H17 tweaks where appropriate)
  if (pv.soft) {
    if (pv.total >= 20) return 'STAND';
    if (pv.total === 19) {
      if (dealerRule === 'h17' && du === 6) return 'DOUBLE';
      return 'STAND';
    }
    if (pv.total === 18) {
      if (du >= 2 && du <= 6) return 'DOUBLE';
      if (du === 7 || du === 8) return 'STAND';
      return 'HIT';
    }
    if (pv.total === 17) return (du >= 3 && du <= 6) ? 'DOUBLE' : 'HIT';
    if (pv.total === 16 || pv.total === 15) return (du >= 4 && du <= 6) ? 'DOUBLE' : 'HIT';
    if (pv.total === 14 || pv.total === 13) return (du === 5 || du === 6) ? 'DOUBLE' : 'HIT';
    return 'HIT';
  }

  // Hard totals
  if (pv.total >= 19) return 'STAND';  // 19-21 always stand
  if (pv.total === 18) {
    // 18 vs 9,10,A = Hit (Basic Strategy exception)
    if (du >= 9) return 'HIT';
    return 'STAND';
  }
  if (pv.total === 17) return 'STAND';
  if (pv.total <= 8) return 'HIT';
  if (pv.total === 12) {
    // 12 vs 4,5,6 = Stand; 12 vs 2,3,7-A = Hit (Basic Strategy)
    if (du >= 4 && du <= 6) return 'STAND';
    return 'HIT';
  }
  if (pv.total === 11) return 'DOUBLE';
  if (pv.total === 10) return (du <= 9) ? 'DOUBLE' : 'HIT';
  if (pv.total === 9)  return (du >= 3 && du <= 6) ? 'DOUBLE' : 'HIT';
  // 13–16
  if (pv.total >= 13 && pv.total <= 16) {
    // Against dealer 2-6: Stand
    if (du >= 2 && du <= 6) return 'STAND';
    // Against dealer 7-A: Hit (unless surrender available and advantageous)
    // 15 vs 10 and 16 vs 9/10/A can surrender at TC=0 with late surrender
    if (rules.surrender === 'late') {
      if (pv.total === 15 && du === 10) return 'SURRENDER';
      if (pv.total === 16 && du >= 9) return 'SURRENDER';
    }
    return 'HIT';
  }
  return 'HIT';
};

