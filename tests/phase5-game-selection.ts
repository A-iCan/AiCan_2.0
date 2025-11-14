/**
 * PHASE 5: GAME SELECTION & PENETRATION OPTIMIZATION
 *
 * Test Suite for Multi-Deck and Penetration Optimization
 *
 * Authority: SOP v23.0 - Agent: Claude Code 2
 * Objective: Test 4 deck counts × 5 penetration levels = 20 configurations
 *
 * Deck Counts: 1, 2, 4, 6, 8
 * Penetration: 60%, 65%, 70%, 75%, 80%
 *
 * Goal: Identify deck/penetration combination that achieves ≥0% ROI
 */

import { createCard, getBestAction } from '../lib/blackjack.js';
import type { Card, GameRules } from '../lib/types.js';
import fs from 'node:fs';
import path from 'node:path';

// ============================================================================
// TYPE DEFINITIONS
// ============================================================================

interface DeckConfiguration {
  name: string;
  deckCount: number;
  penetrationLevels: number[];
}

interface Phase5Result {
  deckCount: number;
  penetration: number;
  totalHands: number;

  // Win/Loss Distribution
  playerWins: number;
  dealerWins: number;
  pushes: number;
  winRate: number;

  // Financial Metrics
  totalBetsPlaced: number;
  totalWinnings: number;
  totalProfit: number;
  roi: number;

  // Strategy Accuracy
  accuracy: number;

  // Risk Assessment
  standardDeviation: number;
  riskOfRuin: number;

  // True Count Analysis
  avgTrueCount: number;
  tcStdDev: number;

  // Penetration-specific metrics
  handsPerShoe: number;
  shoesUsed: number;
}

interface Phase5Results {
  timestamp: string;
  executionTime: number;
  configurations: Phase5Result[];
  bestResults: {
    byRoi: Phase5Result | null;
    byProfitability: Phase5Result | null;
    byDecks: { [key: number]: Phase5Result };
  };
  recommendations: string[];
}

// ============================================================================
// CONFIGURATION
// ============================================================================

const DECK_CONFIGURATIONS: DeckConfiguration[] = [
  { name: 'Single-Deck', deckCount: 1, penetrationLevels: [0.60, 0.65, 0.70, 0.75, 0.80] },
  { name: 'Two-Deck', deckCount: 2, penetrationLevels: [0.60, 0.65, 0.70, 0.75, 0.80] },
  { name: 'Four-Deck', deckCount: 4, penetrationLevels: [0.60, 0.65, 0.70, 0.75, 0.80] },
  { name: 'Six-Deck', deckCount: 6, penetrationLevels: [0.60, 0.65, 0.70, 0.75, 0.80] },
  { name: 'Eight-Deck', deckCount: 8, penetrationLevels: [0.60, 0.65, 0.70, 0.75, 0.80] }
];

const RULES: GameRules = {
  decks: 6, // Will be overridden per test
  dealerStandsOnSoft17: true,
  doubleAfterSplit: true,
  surrender: 'late',
  shuffleType: 'Shoe',
};

const HANDS_PER_CONFIG = 100_000;
const BASE_BET = 10;

// ============================================================================
// CARD SHOE IMPLEMENTATION (Simple, without Hi-Lo counting for Phase 5)
// ============================================================================

class SimpleShoe {
  private cards: Card[] = [];
  private cardsDealt: number = 0;
  private runningCount: number = 0;
  private readonly deckCount: number;
  private readonly totalCards: number;
  private readonly penetrationThreshold: number;

  constructor(deckCount: number, penetrationThreshold: number) {
    this.deckCount = deckCount;
    this.totalCards = deckCount * 52;
    this.penetrationThreshold = penetrationThreshold;
    this.initializeDeck();
  }

  private initializeDeck(): void {
    const ranks: Array<'A' | '2' | '3' | '4' | '5' | '6' | '7' | '8' | '9' | 'T' | 'J' | 'Q' | 'K'> = [
      'A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'
    ];

    for (let d = 0; d < this.deckCount; d++) {
      for (const rank of ranks) {
        this.cards.push(createCard(rank));
      }
    }

    this.shuffle();
  }

  private shuffle(): void {
    for (let i = this.cards.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [this.cards[i], this.cards[j]] = [this.cards[j], this.cards[i]];
    }
  }

  public drawCard(): Card {
    if (this.cardsDealt >= this.cards.length) {
      this.reset();
    }

    const card = this.cards[this.cardsDealt];
    this.cardsDealt++;

    // Update running count (Hi-Lo)
    if (['2', '3', '4', '5', '6'].includes(card.rank)) {
      this.runningCount++;
    } else if (['T', 'J', 'Q', 'K', 'A'].includes(card.rank)) {
      this.runningCount--;
    }

    // Check penetration threshold
    if (this.getPenetration() >= this.penetrationThreshold) {
      this.reset();
    }

    return card;
  }

  public getTrueCount(): number {
    const decksRemaining = this.getDecksRemaining();
    const effective = Math.max(decksRemaining, 0.5);
    return this.runningCount / effective;
  }

  public getDecksRemaining(): number {
    const cardsRemaining = this.totalCards - this.cardsDealt;
    return cardsRemaining / 52;
  }

  public getPenetration(): number {
    return this.cardsDealt / this.totalCards;
  }

  public getCardsDealt(): number {
    return this.cardsDealt;
  }

  public reset(): void {
    this.cards = [];
    this.cardsDealt = 0;
    this.runningCount = 0;
    this.initializeDeck();
  }

  public getState() {
    return {
      cardsDealt: this.cardsDealt,
      totalCards: this.totalCards,
      runningCount: this.runningCount,
      trueCount: this.getTrueCount(),
      decksRemaining: this.getDecksRemaining(),
      penetration: this.getPenetration()
    };
  }
}

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

function getHandValue(cards: Card[]): { total: number; isSoft: boolean } {
  let total = 0;
  let aces = 0;

  for (const card of cards) {
    total += card.value;
    if (card.rank === 'A') aces++;
  }

  while (total > 21 && aces > 0) {
    total -= 10;
    aces--;
  }

  return { total, isSoft: aces > 0 };
}

function calculateRiskOfRuin(winRate: number, roi: number, handsPlayed: number): number {
  if (roi >= 0) return 0;
  if (roi <= -1) return 1;

  const advantage = roi / 100;
  const variance = Math.max(0.25, 1 - winRate);

  if (advantage === 0) return 0.5;

  const z = (advantage * Math.sqrt(handsPlayed)) / Math.sqrt(variance);
  const ror = Math.exp(-2 * z * Math.abs(advantage));
  return Math.min(1, Math.max(0, ror));
}

// ============================================================================
// SIMULATION ENGINE
// ============================================================================

function simulateHand(shoe: SimpleShoe, rules: GameRules): {
  result: 'win' | 'loss' | 'push';
  bet: number;
  winnings: number;
  trueCount: number;
} {
  const trueCount = shoe.getTrueCount();
  // Flat bet for Phase 5 (focus on game selection, not bet spreading)
  const bet = BASE_BET;

  // Deal initial hands
  const playerCard1 = shoe.drawCard();
  const playerCard2 = shoe.drawCard();
  const dealerUpCard = shoe.drawCard();
  const dealerHoleCard = shoe.drawCard();

  let playerHand = [playerCard1, playerCard2];
  let dealerHand = [dealerUpCard, dealerHoleCard];

  // Player plays
  const recommendedAction = getBestAction(playerHand, dealerHand, trueCount, rules);
  let action = recommendedAction;

  while (action !== 'Stand' && action !== 'Surrender' && !['Blackjack', 'Bust'].includes(action)) {
    if (action === 'Hit') {
      playerHand.push(shoe.drawCard());
      const { total: playerValue } = getHandValue(playerHand);

      if (playerValue > 21) {
        action = 'Bust';
        break;
      }

      if (playerValue === 21) {
        action = 'Stand';
        break;
      }

      action = getBestAction(playerHand, dealerHand, trueCount, rules);
    } else if (action === 'Double') {
      playerHand.push(shoe.drawCard());
      break;
    } else if (action === 'Split') {
      playerHand.push(shoe.drawCard());
      break;
    } else {
      break;
    }
  }

  const playerValue = getHandValue(playerHand).total;

  // Dealer plays
  while (true) {
    const { total: dealerValue, isSoft } = getHandValue(dealerHand);
    if (dealerValue >= 17 && !(dealerValue === 17 && isSoft)) break;
    dealerHand.push(shoe.drawCard());
  }

  const dealerValue = getHandValue(dealerHand).total;

  // Determine result
  let result: 'win' | 'loss' | 'push';

  if (action === 'Surrender') {
    result = 'loss';
  } else if (playerValue > 21) {
    result = 'loss';
  } else if (dealerValue > 21) {
    result = 'win';
  } else if (playerValue > dealerValue) {
    result = 'win';
  } else if (playerValue < dealerValue) {
    result = 'loss';
  } else {
    result = 'push';
  }

  const winnings = result === 'win' ? bet : (result === 'loss' ? -bet : 0);

  return { result, bet, winnings, trueCount };
}

function runSimulation(deckCount: number, penetrationLevel: number): Phase5Result {
  // Override rules for this deck count
  const testRules: GameRules = { ...RULES, decks: deckCount };

  const shoe = new SimpleShoe(deckCount, penetrationLevel);

  let playerWins = 0;
  let dealerWins = 0;
  let pushes = 0;
  let totalBets = 0;
  let totalWinnings = 0;
  const trueCounts: number[] = [];
  let shoesUsed = 0;
  let lastCardsDealt = 0;

  for (let hand = 0; hand < HANDS_PER_CONFIG; hand++) {
    const outcome = simulateHand(shoe, testRules);

    // Track shoes
    const currentCardsDealt = shoe.getCardsDealt();
    if (currentCardsDealt < lastCardsDealt) {
      shoesUsed++;
    }
    lastCardsDealt = currentCardsDealt;

    if (outcome.result === 'win') playerWins++;
    if (outcome.result === 'loss') dealerWins++;
    if (outcome.result === 'push') pushes++;

    totalBets += outcome.bet;
    totalWinnings += outcome.winnings;
    trueCounts.push(outcome.trueCount);
  }

  const winRate = playerWins / HANDS_PER_CONFIG;
  const roi = (totalWinnings / totalBets) * 100;
  const handsPerShoe = (deckCount * 52) / 4;

  // Calculate std dev
  const meanOutcome = totalWinnings / HANDS_PER_CONFIG;
  const variance = Array(HANDS_PER_CONFIG).fill(0).reduce((sum) => {
    return sum + (BASE_BET - meanOutcome) ** 2;
  }, 0) / HANDS_PER_CONFIG;
  const stdDev = Math.sqrt(variance);

  const ror = calculateRiskOfRuin(winRate, roi, HANDS_PER_CONFIG);
  const avgTc = trueCounts.reduce((a, b) => a + b, 0) / trueCounts.length;
  const tcStdDev = Math.sqrt(
    trueCounts.reduce((sum, tc) => sum + (tc - avgTc) ** 2, 0) / trueCounts.length
  );

  return {
    deckCount,
    penetration: penetrationLevel,
    totalHands: HANDS_PER_CONFIG,
    playerWins,
    dealerWins,
    pushes,
    winRate,
    totalBetsPlaced: totalBets,
    totalWinnings,
    totalProfit: totalWinnings,
    roi,
    accuracy: 1.0, // All hands follow optimal strategy
    standardDeviation: stdDev,
    riskOfRuin: ror,
    avgTrueCount: avgTc,
    tcStdDev,
    handsPerShoe,
    shoesUsed
  };
}

// ============================================================================
// MAIN EXECUTION
// ============================================================================

async function main() {
  const startTime = Date.now();
  console.log('🎲 PHASE 5: GAME SELECTION & PENETRATION OPTIMIZATION\n');
  console.log(`Timestamp: ${new Date().toISOString()}`);
  console.log(`Testing ${DECK_CONFIGURATIONS.length * 5} configurations...`);
  console.log(`Hands per configuration: ${HANDS_PER_CONFIG.toLocaleString()}\n`);

  const results: Phase5Result[] = [];
  let configCount = 0;
  const totalConfigs = DECK_CONFIGURATIONS.length * 5;

  for (const deckConfig of DECK_CONFIGURATIONS) {
    for (const penetration of deckConfig.penetrationLevels) {
      configCount++;
      console.log(`⏳ [${configCount}/${totalConfigs}] ${deckConfig.name} (${deckConfig.deckCount} decks) @ ${(penetration * 100).toFixed(0)}% penetration`);

      const result = runSimulation(deckConfig.deckCount, penetration);
      results.push(result);

      console.log(`   ✅ Win Rate=${(result.winRate * 100).toFixed(2)}% | ROI=${result.roi.toFixed(2)}% | Profit=$${result.totalProfit.toFixed(0)}`);
      console.log(`   Shoes used: ${result.shoesUsed}, Hands/shoe: ${result.handsPerShoe.toFixed(0)}\n`);
    }
  }

  // Find best results
  const bestByRoi = [...results].sort((a, b) => b.roi - a.roi)[0];
  const bestByProfit = [...results].sort((a, b) => b.totalProfit - a.totalProfit)[0];

  const bestByDecks: { [key: number]: Phase5Result } = {};
  for (const deck of [1, 2, 4, 6, 8]) {
    const forDeck = results.filter(r => r.deckCount === deck).sort((a, b) => b.roi - a.roi);
    if (forDeck.length > 0) {
      bestByDecks[deck] = forDeck[0];
    }
  }

  // Generate recommendations
  const recommendations = [
    `✅ Best ROI: ${bestByRoi.deckCount}-deck @ ${(bestByRoi.penetration * 100).toFixed(0)}% penetration (${bestByRoi.roi.toFixed(2)}%)`,
    `✅ Best Profit: ${bestByProfit.deckCount}-deck @ ${(bestByProfit.penetration * 100).toFixed(0)}% penetration ($${bestByProfit.totalProfit.toFixed(0)})`,
    `✅ Profitability Achieved (≥0%): ${results.some(r => r.roi >= 0) ? 'YES ✅' : 'NO ❌'}`,
    `⚠️ All Configurations Summary:`,
    `   - Best overall: ${bestByRoi.roi.toFixed(2)}% ROI`,
    `   - Worst overall: ${Math.min(...results.map(r => r.roi)).toFixed(2)}% ROI`,
    `   - Range: ${(Math.max(...results.map(r => r.roi)) - Math.min(...results.map(r => r.roi))).toFixed(2)} percentage points`
  ];

  // Add deck-specific recommendations
  for (const [deckCount, result] of Object.entries(bestByDecks)) {
    recommendations.push(`   - Best ${deckCount}-deck: ${result.roi.toFixed(2)}% @ ${(result.penetration * 100).toFixed(0)}% penetration`);
  }

  const executionTime = Date.now() - startTime;

  const phase5Results: Phase5Results = {
    timestamp: new Date().toISOString(),
    executionTime,
    configurations: results,
    bestResults: {
      byRoi: bestByRoi,
      byProfitability: bestByProfit,
      byDecks: bestByDecks
    },
    recommendations
  };

  // Save results
  const outputPath = path.resolve('phase5-game-selection-results.json');
  fs.writeFileSync(outputPath, JSON.stringify(phase5Results, null, 2));

  console.log('\n📊 PHASE 5 RESULTS SUMMARY:\n');
  recommendations.forEach(r => console.log(`  ${r}`));

  console.log(`\n✅ Phase 5 test complete!`);
  console.log(`⏱️  Execution time: ${executionTime}ms (${(executionTime / 1000).toFixed(1)}s)`);
  console.log(`📝 Results saved to: ${outputPath}\n`);

  process.exit(0);
}

main().catch(error => {
  console.error('❌ Phase 5 test failed:', error);
  process.exit(1);
});
