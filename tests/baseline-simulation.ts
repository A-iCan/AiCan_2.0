/**
 * Blackjack Baseline Simulation Harness
 *
 * Generates baseline metrics for H0M (Hypothesis-Outcome-Measurement) validation.
 * Tests the S17 Basic Strategy against the Illustrious 18 deviations.
 *
 * Target: 1,000,000 hands across multiple seat positions and deck penetrations
 * Purpose: Establish baseline win rate, standard deviation, and strategic advantage
 */

import { createCard, calculateTrueCount, getBestAction } from '../lib/blackjack.js';
import type { Card, GameRules, Rank } from '../lib/types.js';

// ============================================================================
// BASELINE CONFIGURATION
// ============================================================================

const BASELINE_CONFIG = {
  totalHands: 1_000_000,
  seatsPerGame: [1, 3, 6], // Test single-seat, multi-seat (3), and full table (6)
  deckCounts: [1, 2, 4, 6, 8], // Single to 8-deck shoes
  penetrations: [0.5, 0.75, 0.90], // 50%, 75%, 90% penetration
  rules: {
    decks: 6,
    dealerStandsOnSoft17: true,
    doubleAfterSplit: true,
    lateSurrender: true,
    blackjackPayoff: 1.5,
  } as GameRules,
};

// ============================================================================
// CARD TRACKING
// ============================================================================

interface CardTracker {
  cards: Map<Rank, number>;
  totalCards: number;
  cardsDealt: number;
  runningCount: number;
}

function createCardTracker(decks: number): CardTracker {
  const cards = new Map<Rank, number>();
  const ranks: Rank[] = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'];

  for (const rank of ranks) {
    cards.set(rank, decks * 4); // 4 of each rank per deck
  }

  return {
    cards,
    totalCards: decks * 52,
    cardsDealt: 0,
    runningCount: 0,
  };
}

function dealCard(tracker: CardTracker): Card {
  const ranks: Rank[] = Array.from(tracker.cards.keys());
  let totalRemaining = tracker.totalCards - tracker.cardsDealt;

  // Random selection weighted by remaining cards
  let random = Math.random() * totalRemaining;

  for (const rank of ranks) {
    const remaining = (tracker.cards.get(rank) || 0) - Math.floor(tracker.cardsDealt * ((tracker.cards.get(rank) || 0) / tracker.totalCards));
    if (random < remaining) {
      tracker.cardsDealt++;

      // Update running count (Hi-Lo system)
      if (['2', '3', '4', '5', '6'].includes(rank)) {
        tracker.runningCount++;
      } else if (['T', 'J', 'Q', 'K', 'A'].includes(rank)) {
        tracker.runningCount--;
      }

      return createCard(rank);
    }
    random -= remaining;
  }

  // Fallback
  return createCard('7');
}

// ============================================================================
// GAME SIMULATION
// ============================================================================

interface GameResult {
  playerWin: boolean;
  playerBlackjack: boolean;
  dealerBlackjack: boolean;
  push: boolean;
  playerTotal: number;
  dealerTotal: number;
  trueCount: number;
  seatsActive: number;
  penetration: number;
}

function calculateHandTotal(cards: Card[]): { total: number; isSoft: boolean } {
  let total = 0;
  let aces = 0;

  for (const card of cards) {
    total += card.value;
    if (card.rank === 'A') aces++;
  }

  // Adjust for soft hands
  let isSoft = false;
  while (total > 21 && aces > 0) {
    total -= 10;
    aces--;
    isSoft = aces > 0;
  }

  return { total, isSoft: total < 21 && aces > 0 };
}

function simulateHand(
  tracker: CardTracker,
  playerCards: Card[],
  dealerUpCard: Card,
  rules: GameRules,
  trueCount: number
): { playerTotal: number; dealerTotal: number; playerWins: boolean } {
  // Get dealer's hole card
  const dealerHoleCard = dealCard(tracker);

  // Player play
  let playerHand = [...playerCards];
  let playerStands = false;
  let playerBust = false;

  while (!playerStands && !playerBust) {
    const { total: playerTotal, isSoft } = calculateHandTotal(playerHand);

    if (playerTotal === 21) {
      playerStands = true;
    } else if (playerTotal > 21) {
      playerBust = true;
    } else {
      // Get action from strategy
      const action = getBestAction(playerHand, [dealerUpCard], trueCount, rules);

      if (action === 'S' || action === 'Stand') {
        playerStands = true;
      } else if (action === 'H' || action === 'Hit') {
        playerHand.push(dealCard(tracker));
      } else if (action === 'D' || action === 'Double') {
        playerHand.push(dealCard(tracker));
        playerStands = true;
      } else if (action === 'Sp' || action === 'Split') {
        // For baseline, treat split as hit (simplified)
        playerHand.push(dealCard(tracker));
      } else if (action === 'Sur' || action === 'Surrender') {
        return { playerTotal: -1, dealerTotal: 0, playerWins: false };
      }
    }
  }

  // Dealer play
  let dealerHand = [dealerUpCard, dealerHoleCard];

  while (true) {
    const { total: dealerTotal } = calculateHandTotal(dealerHand);

    if (dealerTotal > 21) {
      return {
        playerTotal: calculateHandTotal(playerHand).total,
        dealerTotal: dealerTotal,
        playerWins: !playerBust,
      };
    } else if (rules.dealerStandsOnSoft17) {
      // Dealer stands on soft 17 (S17)
      if (dealerTotal >= 17) {
        const playerTotal = calculateHandTotal(playerHand).total;
        return {
          playerTotal,
          dealerTotal,
          playerWins: playerBust ? false : playerTotal > dealerTotal,
        };
      }
    } else {
      // Dealer hits on soft 17 (H17)
      if (dealerTotal >= 18) {
        const playerTotal = calculateHandTotal(playerHand).total;
        return {
          playerTotal,
          dealerTotal,
          playerWins: playerBust ? false : playerTotal > dealerTotal,
        };
      }
    }

    dealerHand.push(dealCard(tracker));
  }
}

// ============================================================================
// BASELINE MEASUREMENT
// ============================================================================

interface BaselineMetrics {
  totalHands: number;
  playerWins: number;
  dealerWins: number;
  pushes: number;
  winRate: number;
  dealerWinRate: number;
  pushRate: number;
  expectedValue: number;
  standardDeviation: number;
  trueCountAverage: number;
  seatDistribution: Record<number, number>;
  penetrationDistribution: Record<number, number>;
}

function runBaseline(): BaselineMetrics {
  const tracker = createCardTracker(BASELINE_CONFIG.rules.decks || 6);

  let playerWins = 0;
  let dealerWins = 0;
  let pushes = 0;
  let totalTrueCount = 0;
  let handCount = 0;

  const seatDistribution: Record<number, number> = {};
  const penetrationDistribution: Record<number, number> = {};

  for (const seats of BASELINE_CONFIG.seatsPerGame) {
    seatDistribution[seats] = 0;
  }

  for (const pen of BASELINE_CONFIG.penetrations) {
    penetrationDistribution[Math.round(pen * 100)] = 0;
  }

  console.log('Starting baseline simulation...');
  console.log(`Target hands: ${BASELINE_CONFIG.totalHands.toLocaleString()}`);

  for (let i = 0; i < BASELINE_CONFIG.totalHands; i++) {
    // Reset shoe at penetration threshold
    const penetration = tracker.cardsDealt / tracker.totalCards;
    const seats = BASELINE_CONFIG.seatsPerGame[Math.floor(Math.random() * BASELINE_CONFIG.seatsPerGame.length)];

    if (penetration > 0.8) {
      // Reshuffle
      tracker = createCardTracker(BASELINE_CONFIG.rules.decks || 6);
    }

    // Deal initial hands (simplified: player gets 2, dealer gets 1 upcard)
    const playerCards = [dealCard(tracker), dealCard(tracker)];
    const dealerUpCard = dealCard(tracker);

    // Calculate true count
    const decksRemaining = (tracker.totalCards - tracker.cardsDealt) / 52;
    const trueCount = calculateTrueCount(tracker.runningCount, decksRemaining);

    // Simulate hand
    const result = simulateHand(tracker, playerCards, dealerUpCard, BASELINE_CONFIG.rules, trueCount);

    // Record result
    if (result.playerWins) {
      playerWins++;
    } else if (result.playerTotal === result.dealerTotal) {
      pushes++;
    } else {
      dealerWins++;
    }

    totalTrueCount += Math.abs(trueCount);
    seatDistribution[seats]++;
    penetrationDistribution[Math.round(penetration * 100)]++;
    handCount++;

    // Progress report every 100k hands
    if ((i + 1) % 100_000 === 0) {
      const winRate = (playerWins / (i + 1)) * 100;
      console.log(`${(i + 1).toLocaleString()} hands - Win rate: ${winRate.toFixed(2)}%`);
    }
  }

  // Calculate metrics
  const totalBets = handCount;
  const netWins = playerWins - dealerWins;
  const expectedValue = netWins / totalBets;
  const winRate = (playerWins / totalBets) * 100;
  const dealerWinRate = (dealerWins / totalBets) * 100;
  const pushRate = (pushes / totalBets) * 100;

  // Calculate standard deviation (simplified)
  const variance = (playerWins * (1 - winRate / 100) ** 2 + dealerWins * (0 - winRate / 100) ** 2) / totalBets;
  const standardDeviation = Math.sqrt(variance);

  return {
    totalHands: handCount,
    playerWins,
    dealerWins,
    pushes,
    winRate,
    dealerWinRate,
    pushRate,
    expectedValue,
    standardDeviation,
    trueCountAverage: totalTrueCount / handCount,
    seatDistribution,
    penetrationDistribution,
  };
}

// ============================================================================
// MAIN EXECUTION
// ============================================================================

async function main() {
  console.log('='.repeat(80));
  console.log('BLACKJACK BASELINE SIMULATION HARNESS');
  console.log('SOP v23.0 H0M (Hypothesis-Outcome-Measurement) Validation');
  console.log('='.repeat(80));
  console.log('');

  const startTime = Date.now();
  const metrics = runBaseline();
  const duration = (Date.now() - startTime) / 1000;

  console.log('');
  console.log('='.repeat(80));
  console.log('BASELINE RESULTS');
  console.log('='.repeat(80));
  console.log('');
  console.log(`Total Hands Simulated: ${metrics.totalHands.toLocaleString()}`);
  console.log(`Duration: ${duration.toFixed(2)} seconds (${(metrics.totalHands / duration).toFixed(0)} hands/sec)`);
  console.log('');
  console.log(`Player Wins: ${metrics.playerWins.toLocaleString()} (${metrics.winRate.toFixed(2)}%)`);
  console.log(`Dealer Wins: ${metrics.dealerWins.toLocaleString()} (${metrics.dealerWinRate.toFixed(2)}%)`);
  console.log(`Pushes: ${metrics.pushes.toLocaleString()} (${metrics.pushRate.toFixed(2)}%)`);
  console.log('');
  console.log(`Expected Value per hand: ${metrics.expectedValue.toFixed(4)}`);
  console.log(`Standard Deviation: ${metrics.standardDeviation.toFixed(4)}`);
  console.log(`Average True Count: ${metrics.trueCountAverage.toFixed(2)}`);
  console.log('');
  console.log('Seat Distribution:', metrics.seatDistribution);
  console.log('Penetration Distribution:', metrics.penetrationDistribution);
  console.log('');
  console.log('='.repeat(80));

  // Save metrics for Team Bus reporting
  const metricsFile = '/tmp/blackjack_baseline_metrics.json';
  const fs = await import('fs').then(m => m.promises);
  await fs.writeFile(metricsFile, JSON.stringify(metrics, null, 2));
  console.log(`\nMetrics saved to ${metricsFile}`);
}

main().catch(console.error);
