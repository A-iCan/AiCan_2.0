/**
 * Real Blackjack Monte Carlo Simulator
 *
 * Features:
 * - Multi-deck shoe with proper shuffle
 * - Hi-Lo running and true count
 * - Player: basic strategy (no splits v1), double support
 * - Dealer: stands on soft 17 (S17)
 * - Bankroll and ROI tracking
 * - CSV output for statistical analysis
 *
 * Optional: Hook to Enhanced engine (set useEnhanced=true to override basic strategy)
 */

import { decideBasic, type Action } from "./basicStrategy.js";

type Card = number; // 2..11 (Ace=11)
const ACE = 11;

// Enhanced engine types - we'll try to import but gracefully degrade
type EnhancedCard = { rank: string; value: number };
type GameRules = {
  decks: number;
  dealerStandsOnSoft17: boolean;
  doubleAfterSplit: boolean;
  surrender: 'late' | 'none';
  shuffleType: 'Shoe' | 'Continuous';
};

let enhancedAnalyzeHand: any = null;

// Try to import Enhanced engine at runtime
async function loadEnhancedEngine() {
  try {
    const module = await import("../lib/blackjack-enhanced.js");
    enhancedAnalyzeHand = module.analyzeHand;
    console.error("✓ Enhanced engine loaded successfully");
  } catch (e) {
    console.error("⚠ Enhanced engine not available, using basic strategy only");
  }
}

interface SimResult {
  profit: number;
  trueCount: number;
  outcome: "W" | "L" | "P"; // Win, Loss, Push
}

interface SimStats {
  rounds: number;
  wins: number;
  losses: number;
  pushes: number;
  bankroll: number;
  roi: number;
  avgBet: number;
  avgTrueCount: number;
}

/**
 * Shoe: Multi-deck shoe with Hi-Lo counting
 */
class Shoe {
  cards: Card[] = [];
  index = 0;
  running = 0;
  decks: number;

  constructor(decks: number) {
    this.decks = decks;
    this.shuffle();
  }

  shuffle() {
    this.cards = [];
    // Standard deck: 4 of each rank 2-10, Ace=11
    const ranks = [2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, ACE];
    for (let d = 0; d < this.decks; d++) {
      for (let suit = 0; suit < 4; suit++) {
        this.cards.push(...ranks);
      }
    }
    // Fisher-Yates shuffle
    for (let i = this.cards.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [this.cards[i], this.cards[j]] = [this.cards[j], this.cards[i]];
    }
    this.index = 0;
    this.running = 0;
  }

  needShuffle(penetration: number): boolean {
    return this.index >= Math.floor(this.cards.length * penetration);
  }

  deal(): Card {
    if (this.index >= this.cards.length) this.shuffle();
    const c = this.cards[this.index++];
    // Hi-Lo running count: 2-6 = +1, 7-9 = 0, 10/A = -1
    if (c >= 2 && c <= 6) this.running += 1;
    else if (c === 10 || c === ACE) this.running -= 1;
    return c;
  }

  trueCount(): number {
    const decksRemaining = Math.max(
      0.5,
      (this.cards.length - this.index) / 52
    );
    return this.running / decksRemaining;
  }

  penetrationPercent(): number {
    return (this.index / this.cards.length) * 100;
  }
}

/**
 * Calculate hand value
 */
function handValue(cards: Card[]): { total: number; soft: boolean } {
  let total = 0;
  let aces = 0;
  for (const c of cards) {
    total += c;
    if (c === ACE) aces++;
  }
  // Downgrade aces from 11 to 1 while busting
  while (total > 21 && aces > 0) {
    total -= 10;
    aces--;
  }
  // Soft hand: at least one Ace counted as 11
  const soft = aces > 0 && total <= 21;
  return { total, soft };
}

/**
 * Dealer plays hand (stands on soft 17 = S17)
 */
function dealerPlay(shoe: Shoe, dealer: Card[]): number {
  while (true) {
    const { total, soft } = handValue(dealer);
    if (total > 21) return total;
    if (total > 17) return total;
    if (total === 17 && !soft) return total; // Hard 17 stands
    if (total === 17 && soft) return total; // Soft 17 stands (S17 rule)
    dealer.push(shoe.deal());
  }
}

/**
 * Player decision: basic strategy or enhanced (if available)
 */
function decideAction(
  player: Card[],
  dealerUp: Card,
  useEnhanced: boolean,
  shoe: Shoe
): Action {
  // Optional: call Enhanced engine
  if (useEnhanced) {
    const action = tryEnhanced(player, dealerUp, shoe);
    if (action) return action;
  }
  // Fallback to basic strategy
  const { total, soft } = handValue(player);
  return decideBasic(total, soft, dealerUp === ACE ? 11 : dealerUp);
}

/**
 * Convert numeric card to Enhanced engine format
 */
function numCardToEnhanced(value: number): EnhancedCard {
  const rankMap: { [key: number]: string } = {
    2: '2', 3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 8: '8', 9: '9', 10: 'T', 11: 'A'
  };
  return { rank: rankMap[value] || '?', value };
}

/**
 * Convert Enhanced engine action to simulator action
 */
function enhancedActionToSimAction(action: string): Action {
  const actionMap: { [key: string]: Action } = {
    'HIT': 'H',
    'STAND': 'S',
    'DOUBLE': 'D',
    'SPLIT': 'H', // Can't split in v1, treat as hit
    'SURRENDER': 'H', // Can't surrender in v1, treat as hit
    'INSURANCE': 'H', // Not primary action, ignore
  };
  return actionMap[action] || 'H';
}

/**
 * Try Enhanced engine for hand analysis
 * Falls back to basic strategy if Enhanced is unavailable
 */
function tryEnhanced(player: Card[], dealerUp: Card, shoe: Shoe): Action | null {
  if (!enhancedAnalyzeHand) {
    return null; // Fall back to basic strategy
  }

  try {
    // Convert cards to Enhanced format
    const playerHand = player.map(numCardToEnhanced);
    const dealerCard = numCardToEnhanced(dealerUp);

    // Game rules for S17 6-deck shoe
    const rules: GameRules = {
      decks: 6,
      dealerStandsOnSoft17: true,
      doubleAfterSplit: true,
      surrender: 'late',
      shuffleType: 'Shoe',
    };

    // Get analysis from Enhanced engine
    const analysis = enhancedAnalyzeHand(
      playerHand,
      dealerCard,
      shoe.trueCount(),
      10, // Base unit bet (will be scaled by Kelly in resolveRound)
      rules
    );

    // Convert action back to simulator format
    return enhancedActionToSimAction(analysis.bestAction);
  } catch (e) {
    // If Enhanced engine throws, gracefully fall back
    console.error("Enhanced engine error:", e);
    return null;
  }
}

/**
 * Resolve one round of blackjack
 */
function resolveRound(
  shoe: Shoe,
  minBet: number,
  maxBet: number,
  kellyFraction: number,
  useEnhanced: boolean = false
): SimResult {
  // Calculate stake based on true count (simple Kelly scaling)
  const tc = shoe.trueCount();
  const stake = Math.min(
    maxBet,
    Math.max(minBet, Math.round(minBet * (1 + kellyFraction * Math.max(0, tc))))
  );

  // Deal
  const player: Card[] = [shoe.deal(), shoe.deal()];
  const dealer: Card[] = [shoe.deal(), shoe.deal()];
  const dealerUp = dealer[0];

  // Check for blackjacks
  const playerHV = handValue(player);
  const dealerHV = handValue(dealer);
  const playerBJ = player.length === 2 && playerHV.total === 21;
  const dealerBJ = dealer.length === 2 && dealerHV.total === 21;

  if (playerBJ && dealerBJ) return { profit: 0, trueCount: tc, outcome: "P" };
  if (playerBJ) return { profit: 1.5 * stake, trueCount: tc, outcome: "W" };
  if (dealerBJ) return { profit: -stake, trueCount: tc, outcome: "L" };

  // Player play with double support (no splits v1)
  let bet = stake;
  while (true) {
    const action = decideAction(player, dealerUp, useEnhanced, shoe);
    if (action === "S") break; // Stand
    if (action === "D" && player.length === 2) {
      // Double down
      bet *= 2;
      player.push(shoe.deal());
      break;
    }
    // Hit
    player.push(shoe.deal());
    if (handValue(player).total > 21) break;
  }

  // Resolve
  const pv = handValue(player).total;
  if (pv > 21) return { profit: -bet, trueCount: tc, outcome: "L" };

  const dv = dealerPlay(shoe, dealer);
  if (dv > 21) return { profit: +bet, trueCount: tc, outcome: "W" };
  if (pv > dv) return { profit: +bet, trueCount: tc, outcome: "W" };
  if (pv < dv) return { profit: -bet, trueCount: tc, outcome: "L" };
  return { profit: 0, trueCount: tc, outcome: "P" };
}

/**
 * Parse command-line arguments
 */
function parseArgs(): {
  decks: number;
  penetration: number;
  rounds: number;
  minBet: number;
  maxBet: number;
  kellyFraction: number;
  csv: boolean;
  useEnhanced: boolean;
} {
  const arg = (name: string, defaultValue: string) => {
    const i = process.argv.indexOf(name);
    return i >= 0 ? process.argv[i + 1] : defaultValue;
  };
  return {
    decks: Number(arg("--decks", "6")),
    penetration: Number(arg("--penetration", "0.75")),
    rounds: Number(arg("--rounds", "100000")),
    minBet: Number(arg("--minBet", "10")),
    maxBet: Number(arg("--maxBet", "200")),
    kellyFraction: Number(arg("--kellyFraction", "0.5")),
    csv: process.argv.includes("--csv"),
    useEnhanced: process.argv.includes("--enhanced"),
  };
}

/**
 * Main simulation loop
 */
async function main() {
  // Load Enhanced engine (if available)
  await loadEnhancedEngine();

  const params = parseArgs();
  const shoe = new Shoe(params.decks);

  let bankroll = 0;
  let wins = 0;
  let losses = 0;
  let pushes = 0;
  let totalBet = 0;
  let totalTC = 0;

  // CSV header
  if (params.csv) {
    console.log("round,profit,true_count,outcome,bankroll,penetration");
  }

  for (let i = 0; i < params.rounds; i++) {
    // Auto-shuffle at penetration
    if (shoe.needShuffle(params.penetration)) {
      shoe.shuffle();
    }

    const result = resolveRound(
      shoe,
      params.minBet,
      params.maxBet,
      params.kellyFraction,
      params.useEnhanced
    );
    bankroll += result.profit;
    totalBet += params.minBet; // Approximate
    totalTC += result.trueCount;

    if (result.outcome === "W") wins++;
    else if (result.outcome === "L") losses++;
    else pushes++;

    if (params.csv) {
      const pen = shoe.penetrationPercent();
      console.log(
        `${i + 1},${result.profit.toFixed(2)},${result.trueCount.toFixed(
          2
        )},${result.outcome},${bankroll.toFixed(2)},${pen.toFixed(1)}`
      );
    }
  }

  // Summary stats
  const roi = bankroll / totalBet;
  const stats: SimStats = {
    rounds: params.rounds,
    wins,
    losses,
    pushes,
    bankroll,
    roi,
    avgBet: totalBet / params.rounds,
    avgTrueCount: totalTC / params.rounds,
  };

  console.error(JSON.stringify(stats, null, 2));
}

main().catch((e) => {
  console.error("Error:", e);
  process.exit(1);
});
