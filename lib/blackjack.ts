import type { Card, GameRules, Rank } from './types.js';

export function createCard(rank: Rank): Card {
  let value = 10; // Default for face cards
  if (rank === 'A') value = 11;
  else if (['2', '3', '4', '5', '6', '7', '8', '9'].includes(rank)) {
    value = parseInt(rank, 10);
  }
  return { rank, value };
}

// --- S17 Basic Strategy (Dealer Stands on Soft 17, DAS, Late Surrender) ---
const BASIC_STRATEGY_S17_DAS_LS: Record<string, string> = {
  // Hard Totals
  'Hard-21-': 'S', 'Hard-20-': 'S', 'Hard-19-': 'S', 'Hard-18-': 'S', 'Hard-17-': 'S',
  'Hard-18-9': 'H', // FIX: Hard 18 vs 9 should be Hit, not Stand (bug fix)
  'Hard-16-2': 'S', 'Hard-16-3': 'S', 'Hard-16-4': 'S', 'Hard-16-5': 'S', 'Hard-16-6': 'S',
  'Hard-16-7': 'H', 'Hard-16-8': 'H', 'Hard-16-9': 'H', 'Hard-16-T': 'Sur', 'Hard-16-A': 'Sur', // 16v9 only surrenders at TC≥5 (I18 deviation)
  'Hard-15-2': 'S', 'Hard-15-3': 'S', 'Hard-15-4': 'S', 'Hard-15-5': 'S', 'Hard-15-6': 'S',
  'Hard-15-7': 'H', 'Hard-15-8': 'H', 'Hard-15-9': 'H', 'Hard-15-T': 'Sur', 'Hard-15-A': 'H',
  'Hard-14-2': 'S', 'Hard-14-3': 'S', 'Hard-14-4': 'S', 'Hard-14-5': 'S', 'Hard-14-6': 'S',
  'Hard-14-7': 'H', 'Hard-14-8': 'H', 'Hard-14-9': 'H', 'Hard-14-T': 'H', 'Hard-14-A': 'H',
  'Hard-13-2': 'S', 'Hard-13-3': 'S', 'Hard-13-4': 'S', 'Hard-13-5': 'S', 'Hard-13-6': 'S',
  'Hard-13-7': 'H', 'Hard-13-8': 'H', 'Hard-13-9': 'H', 'Hard-13-T': 'H', 'Hard-13-A': 'H',
  'Hard-12-2': 'H', 'Hard-12-3': 'H', 'Hard-12-4': 'S', 'Hard-12-5': 'S', 'Hard-12-6': 'S',
  'Hard-12-7': 'H', 'Hard-12-8': 'H', 'Hard-12-9': 'H', 'Hard-12-T': 'H', 'Hard-12-A': 'H',
  'Hard-11-2': 'D', 'Hard-11-3': 'D', 'Hard-11-4': 'D', 'Hard-11-5': 'D', 'Hard-11-6': 'D',
  'Hard-11-7': 'D', 'Hard-11-8': 'D', 'Hard-11-9': 'D', 'Hard-11-T': 'D', 'Hard-11-A': 'H', // S17: Hit vs A (only double at TC≥1)
  'Hard-10-2': 'D', 'Hard-10-3': 'D', 'Hard-10-4': 'D', 'Hard-10-5': 'D', 'Hard-10-6': 'D',
  'Hard-10-7': 'D', 'Hard-10-8': 'D', 'Hard-10-9': 'D', 'Hard-10-T': 'H', 'Hard-10-A': 'H',
  'Hard-9-2': 'H', 'Hard-9-3': 'D', 'Hard-9-4': 'D', 'Hard-9-5': 'D', 'Hard-9-6': 'D',
  'Hard-9-7': 'H', 'Hard-9-8': 'H', 'Hard-9-9': 'H', 'Hard-9-T': 'H', 'Hard-9-A': 'H',
  'Hard-8-': 'H', 'Hard-7-': 'H', 'Hard-6-': 'H', 'Hard-5-': 'H',
  
  // Soft Totals (S17 rules)
  'Soft-21-': 'S', 'Soft-20-': 'S',
  'Soft-19-2': 'S', 'Soft-19-3': 'S', 'Soft-19-4': 'S', 'Soft-19-5': 'S', 'Soft-19-6': 'D',
  'Soft-19-7': 'S', 'Soft-19-8': 'S', 'Soft-19-9': 'S', 'Soft-19-T': 'S', 'Soft-19-A': 'S',
  'Soft-18-2': 'D', 'Soft-18-3': 'D', 'Soft-18-4': 'D', 'Soft-18-5': 'D', 'Soft-18-6': 'D',
  'Soft-18-7': 'S', 'Soft-18-8': 'S', 'Soft-18-9': 'H', 'Soft-18-T': 'H', 'Soft-18-A': 'H',
  
  // Hard Totals (S17 rules) - NOTE: Hard 18 vs 9/10/A should HIT
  'Hard-21-': 'S', 'Hard-20-': 'S', 'Hard-19-': 'S',
  'Hard-18-2': 'S', 'Hard-18-3': 'S', 'Hard-18-4': 'S', 'Hard-18-5': 'S', 'Hard-18-6': 'S',
  'Hard-18-7': 'S', 'Hard-18-8': 'S', 'Hard-18-9': 'H', 'Hard-18-T': 'H', 'Hard-18-A': 'H',
  'Hard-17-': 'S',
  'Soft-17-2': 'H', 'Soft-17-3': 'D', 'Soft-17-4': 'D', 'Soft-17-5': 'D', 'Soft-17-6': 'D',
  'Soft-17-7': 'H', 'Soft-17-8': 'H', 'Soft-17-9': 'H', 'Soft-17-T': 'H', 'Soft-17-A': 'H',
  'Soft-16-2': 'H', 'Soft-16-3': 'H', 'Soft-16-4': 'D', 'Soft-16-5': 'D', 'Soft-16-6': 'D',
  'Soft-16-7': 'H', 'Soft-16-8': 'H', 'Soft-16-9': 'H', 'Soft-16-T': 'H', 'Soft-16-A': 'H',
  'Soft-15-2': 'H', 'Soft-15-3': 'H', 'Soft-15-4': 'D', 'Soft-15-5': 'D', 'Soft-15-6': 'D',
  'Soft-15-7': 'H', 'Soft-15-8': 'H', 'Soft-15-9': 'H', 'Soft-15-T': 'H', 'Soft-15-A': 'H',
  'Soft-14-2': 'H', 'Soft-14-3': 'H', 'Soft-14-4': 'H', 'Soft-14-5': 'D', 'Soft-14-6': 'D',
  'Soft-14-7': 'H', 'Soft-14-8': 'H', 'Soft-14-9': 'H', 'Soft-14-T': 'H', 'Soft-14-A': 'H',
  'Soft-13-2': 'H', 'Soft-13-3': 'H', 'Soft-13-4': 'H', 'Soft-13-5': 'D', 'Soft-13-6': 'D',
  'Soft-13-7': 'H', 'Soft-13-8': 'H', 'Soft-13-9': 'H', 'Soft-13-T': 'H', 'Soft-13-A': 'H',
  
  
  // Pairs (S17 DAS rules)
  'Pair-A-': 'Sp', 'Pair-T-': 'S',
  // Pair 5s should be treated as Hard 10 (handled in logic below)
  'Pair-5-2': 'D', 'Pair-5-3': 'D', 'Pair-5-4': 'D', 'Pair-5-5': 'D', 'Pair-5-6': 'D',
  'Pair-5-7': 'D', 'Pair-5-8': 'D', 'Pair-5-9': 'D', 'Pair-5-T': 'H', 'Pair-5-A': 'H',
  'Pair-9-2': 'Sp', 'Pair-9-3': 'Sp', 'Pair-9-4': 'Sp', 'Pair-9-5': 'Sp', 'Pair-9-6': 'Sp',
  'Pair-9-7': 'S', 'Pair-9-8': 'Sp', 'Pair-9-9': 'Sp', 'Pair-9-T': 'S', 'Pair-9-A': 'S',
  'Pair-8-': 'Sp',
  'Pair-7-2': 'Sp', 'Pair-7-3': 'Sp', 'Pair-7-4': 'Sp', 'Pair-7-5': 'Sp', 'Pair-7-6': 'Sp',
  'Pair-7-7': 'Sp', 'Pair-7-8': 'H', 'Pair-7-9': 'H', 'Pair-7-T': 'H', 'Pair-7-A': 'H',
  'Pair-6-2': 'Sp', 'Pair-6-3': 'Sp', 'Pair-6-4': 'Sp', 'Pair-6-5': 'Sp', 'Pair-6-6': 'Sp',
  'Pair-6-7': 'H', 'Pair-6-8': 'H', 'Pair-6-9': 'H', 'Pair-6-T': 'H', 'Pair-6-A': 'H',
  'Pair-5-2': 'D', 'Pair-5-3': 'D', 'Pair-5-4': 'D', 'Pair-5-5': 'D', 'Pair-5-6': 'D',
  'Pair-5-7': 'D', 'Pair-5-8': 'D', 'Pair-5-9': 'D', 'Pair-5-T': 'H', 'Pair-5-A': 'H',
  'Pair-4-2': 'H', 'Pair-4-3': 'H', 'Pair-4-4': 'H', 'Pair-4-5': 'Sp', 'Pair-4-6': 'Sp',
  'Pair-4-7': 'H', 'Pair-4-8': 'H', 'Pair-4-9': 'H', 'Pair-4-T': 'H', 'Pair-4-A': 'H',
  'Pair-3-2': 'Sp', 'Pair-3-3': 'Sp', 'Pair-3-4': 'Sp', 'Pair-3-5': 'Sp', 'Pair-3-6': 'Sp',
  'Pair-3-7': 'Sp', 'Pair-3-8': 'H', 'Pair-3-9': 'H', 'Pair-3-T': 'H', 'Pair-3-A': 'H',
  'Pair-2-2': 'Sp', 'Pair-2-3': 'Sp', 'Pair-2-4': 'Sp', 'Pair-2-5': 'Sp', 'Pair-2-6': 'Sp',
  'Pair-2-7': 'Sp', 'Pair-2-8': 'H', 'Pair-2-9': 'H', 'Pair-2-T': 'H', 'Pair-2-A': 'H',
};

type Deviation = {
  playerHand: string;
  dealerUpCard: string[];
  action: string;
  index: number;
  direction: 'gte' | 'lte';
};

const ILLUSTRIOUS_18_DEVIATIONS: Deviation[] = [
  { playerHand: 'Hard-16', dealerUpCard: ['T'], action: 'S', index: 0, direction: 'gte' },
  { playerHand: 'Hard-15', dealerUpCard: ['T'], action: 'S', index: 4, direction: 'gte' },
  { playerHand: 'Pair-T', dealerUpCard: ['5'], action: 'Sp', index: 6, direction: 'gte' },
  { playerHand: 'Pair-T', dealerUpCard: ['6'], action: 'Sp', index: 5, direction: 'gte' },
  { playerHand: 'Hard-10', dealerUpCard: ['T'], action: 'D', index: 4, direction: 'gte' },
  { playerHand: 'Hard-12', dealerUpCard: ['3'], action: 'S', index: 2, direction: 'gte' },
  { playerHand: 'Hard-12', dealerUpCard: ['2'], action: 'S', index: 3, direction: 'gte' },
  { playerHand: 'Hard-11', dealerUpCard: ['A'], action: 'D', index: 1, direction: 'gte' },
  { playerHand: 'Hard-9', dealerUpCard: ['2'], action: 'D', index: 1, direction: 'gte' },
  { playerHand: 'Hard-9', dealerUpCard: ['7'], action: 'D', index: 3, direction: 'gte' },
  { playerHand: 'Hard-10', dealerUpCard: ['A'], action: 'D', index: 4, direction: 'gte' },
  { playerHand: 'Hard-12', dealerUpCard: ['4'], action: 'H', index: 0, direction: 'lte' },
  { playerHand: 'Hard-12', dealerUpCard: ['5'], action: 'H', index: -2, direction: 'lte' },
  { playerHand: 'Hard-12', dealerUpCard: ['6'], action: 'H', index: -1, direction: 'lte' },
  { playerHand: 'Hard-13', dealerUpCard: ['2'], action: 'H', index: -1, direction: 'lte' },
  { playerHand: 'Hard-13', dealerUpCard: ['3'], action: 'H', index: -2, direction: 'lte' },
  { playerHand: 'Hard-16', dealerUpCard: ['9'], action: 'Sur', index: 5, direction: 'gte' }, // I18: Surrender 16 vs 9 at TC≥5
];

function getHandValue(hand: Card[]): { total: number; isSoft: boolean } {
  let total = 0;
  let aces = 0;
  hand.forEach(card => {
    total += card.value;
    if (card.rank === 'A') aces++;
  });

  while (total > 21 && aces > 0) {
    total -= 10;
    aces--;
  }
  return { total, isSoft: aces > 0 };
}

export function calculateTrueCount(runningCount: number, decksRemaining: number): number {
  const effective = Math.max(decksRemaining, 0.5); // Floor at 0.5 decks to avoid division spikes
  return runningCount / effective;
}

export function getBestAction(
  playerHand: Card[],
  dealerHand: Card[],
  trueCount: number,
  rules: GameRules
): string {
  if (playerHand.length < 2 || dealerHand.length === 0) return '—';

  const { total: playerTotal, isSoft } = getHandValue(playerHand);
  const dealerUpCard = dealerHand[0];
  const dealerUpValueStr = dealerUpCard.rank === 'A' ? 'A' : (dealerUpCard.value === 10 ? 'T' : dealerUpCard.rank);

  if (playerTotal > 21) return 'Bust';
  if (playerTotal === 21) return playerHand.length === 2 ? 'Blackjack' : 'Stand';

  let handType = isSoft ? 'Soft' : 'Hard';
  let playerValue = playerTotal;
  let handTypeStr = `${handType}-${playerValue}`;

  if (playerHand.length === 2 && playerHand[0].rank === playerHand[1].rank) {
    handType = 'Pair';
    playerValue = playerHand[0].value === 10 ? 10 : playerHand[0].value;
    if(playerHand[0].rank === 'A') playerValue = 11; // Use value 11 for Ace pair
    handTypeStr = `Pair-${playerHand[0].rank === 'A' ? 'A' : (playerHand[0].value === 10 ? 'T' : playerHand[0].rank)}`;
  }

  if (rules.shuffleType !== 'CSM') {
    // Check deviations FIRST, then insurance (deviations take priority)
    for (const dev of ILLUSTRIOUS_18_DEVIATIONS) {
      // Normalize 'Pair-T' for deviation check
      const devPlayerHand = (handType === 'Pair' && playerValue === 10) ? 'Pair-T' : handTypeStr;
      if (dev.playerHand === devPlayerHand && dev.dealerUpCard.includes(dealerUpValueStr)) {
        const trigger = dev.direction === 'gte' ? trueCount >= dev.index : trueCount <= dev.index;
        if (trigger) {
          return {S:'Stand',H:'Hit',D:'Double',Sp:'Split',Sur:'Surrender'}[dev.action] || dev.action;
        }
      }
    }
  }

  let key: string;
  if(handType === 'Pair') {
    key = `Pair-${playerHand[0].rank === 'A' ? 'A' : (playerHand[0].value === 10 ? 'T' : playerHand[0].rank)}-${dealerUpValueStr}`;
    if(playerHand[0].value === 10) {
        key = `Pair-T-`;
    }
  } else {
    key = `${handType}-${playerValue}-${dealerUpValueStr}`;
  }
 
  let action = BASIC_STRATEGY_S17_DAS_LS[key];
  
  if (!action) {
    let fallbackKey = key;
    if (handType === 'Hard') {
      if (playerValue >= 17) fallbackKey = 'Hard-17-';
      else if (playerValue <= 8) fallbackKey = 'Hard-8-';
    } else if (handType === 'Soft') {
       if (playerValue >= 20) fallbackKey = 'Soft-20-';
    } else if (handType === 'Pair') {
       if (playerHand[0].rank === 'A') fallbackKey = 'Pair-A-';
       else if (playerHand[0].rank === '8') fallbackKey = 'Pair-8-';
       else if (playerHand[0].value === 10) fallbackKey = 'Pair-T-';
    }
    action = BASIC_STRATEGY_S17_DAS_LS[fallbackKey];
  }
  
  if (handType === 'Pair' && playerHand[0].rank === '5') {
      action = BASIC_STRATEGY_S17_DAS_LS[`Hard-10-${dealerUpValueStr}`];
  }

  if (!action) {
      console.error("CRITICAL: No action found for key:", key);
      return 'Stand'; // Safe default
  }

  if (action === 'D' && playerHand.length > 2) action = 'H';
  if (action === 'Sur' && rules.surrender === 'none') action = 'H';
  
  const finalAction = { 'S': 'Stand', 'H': 'Hit', 'D': 'Double', 'Sp': 'Split', 'Sur': 'Surrender' }[action] || action;
  
  // Insurance check: Only return Insurance if dealer shows Ace, TC≥3, AND player would stand anyway
  if (rules.shuffleType !== 'CSM' && dealerUpCard.rank === 'A' && trueCount >= 3 && finalAction === 'Stand') {
    return 'Insurance';
  }
  
  return finalAction;
}
