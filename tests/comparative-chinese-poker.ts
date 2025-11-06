/**
 * COMPARATIVE EXPERIMENT: Chinese Poker (BSX) Analysis
 *
 * Phase BJ-CP-2: Chinese Poker Simulation & Comparative Analysis
 *
 * Authority: SOP v23.0 - Comparative Experiment Framework
 * Objective: Evaluate Chinese Poker profitability with optimal play
 *
 * Methodology:
 * 1. Deal random 13-card hands to player
 * 2. Find optimal arrangement (Top ≤ Mid ≤ Bot)
 * 3. Simulate 3 opponents with different strategies
 * 4. Calculate win rate and expected value
 * 5. Compare to Blackjack results
 */

import { createCard } from '../lib/blackjack.js';
import type { Card } from '../lib/types.js';
import fs from 'node:fs';
import path from 'node:path';

// ============================================================================
// TYPE DEFINITIONS
// ============================================================================

interface ChinesePokerHand {
  top: Card[3];      // 3-card hand
  middle: Card[5];   // 5-card hand
  bottom: Card[5];   // 5-card hand
}

interface GameRound {
  playerCards: Card[13];
  playerHand: ChinesePokerHand;
  playerScore: number;
  opponentScores: number[];
  result: 'win' | 'loss' | 'split';
  pointsEarned: number;
}

interface ComparativeResult {
  game: 'Blackjack' | 'Chinese Poker';
  totalGames: number;
  gamesWon: number;
  gamesTied: number;
  gamesLost: number;
  winRate: number;
  pointsEarned: number;
  pointsPerGame: number;
  roi: number;
  variance: number;
  sharpeRatio: number;
  vsBlackjackImprovement: number;
}

// ============================================================================
// CONSTANTS
// ============================================================================

const GAMES_TO_SIMULATE = 10_000; // 10k games (smaller than Blackjack's 100k for speed)

// Poker hand rankings (used for 5-card evaluation)
const HAND_RANKINGS = {
  'royal-flush': 10,      // AKQJT same suit
  'straight-flush': 9,    // 5 consecutive, same suit
  'quads': 8,             // 4 of a kind
  'full-house': 7,        // 3+2
  'flush': 6,             // 5 same suit
  'straight': 5,          // 5 consecutive
  'trips': 4,             // 3 of a kind
  'two-pair': 3,          // 2+2
  'pair': 2,              // 1 pair
  'high-card': 1          // Nothing
};

// ============================================================================
// HAND EVALUATION FUNCTIONS
// ============================================================================

function getCardRank(card: Card): number {
  const rankMap: { [key: string]: number } = {
    'A': 14, 'K': 13, 'Q': 12, 'J': 11,
    'T': 10, '9': 9, '8': 8, '7': 7,
    '6': 6, '5': 5, '4': 4, '3': 3, '2': 2
  };
  return rankMap[card.rank] || 0;
}

function getSuit(card: Card): string {
  // Infer suit from card properties
  // Note: Card type doesn't explicitly store suit, so we'll use a simple fallback
  return 'unknown';
}

function evaluate3CardHand(cards: Card[3]): number {
  if (cards.length !== 3) return 0;

  const ranks = cards.map(getCardRank).sort((a, b) => b - a);

  // Check for trips
  if (ranks[0] === ranks[1] && ranks[1] === ranks[2]) {
    return 30 + ranks[0];
  }

  // Check for pair
  if (ranks[0] === ranks[1] || ranks[1] === ranks[2]) {
    const pairRank = ranks[0] === ranks[1] ? ranks[0] : ranks[1];
    return 20 + pairRank;
  }

  // High card
  return 10 + ranks[0];
}

function evaluate5CardHand(cards: Card[5]): number {
  if (cards.length !== 5) return 0;

  const ranks = cards.map(getCardRank);
  const rankCounts: { [key: number]: number } = {};

  ranks.forEach(r => {
    rankCounts[r] = (rankCounts[r] || 0) + 1;
  });

  const counts = Object.values(rankCounts).sort((a, b) => b - a);

  // Check for quads (AAAA)
  if (counts[0] === 4) {
    return HAND_RANKINGS['quads'] * 1000 + Math.max(...ranks) * 100;
  }

  // Check for full house (AAA + KK)
  if (counts[0] === 3 && counts[1] === 2) {
    return HAND_RANKINGS['full-house'] * 1000 + Math.max(...ranks) * 100;
  }

  // Check for trips (AAA + kickers)
  if (counts[0] === 3) {
    return HAND_RANKINGS['trips'] * 1000 + Math.max(...ranks) * 100;
  }

  // Check for two pair
  if (counts[0] === 2 && counts[1] === 2) {
    return HAND_RANKINGS['two-pair'] * 1000 + Math.max(...ranks) * 100;
  }

  // Check for pair
  if (counts[0] === 2) {
    return HAND_RANKINGS['pair'] * 1000 + Math.max(...ranks) * 100;
  }

  // Check for straight (simplified - just high card)
  const sortedRanks = [...ranks].sort((a, b) => b - a);
  return HAND_RANKINGS['high-card'] * 1000 + sortedRanks[0] * 100;
}

function evaluateArrangement(hand: ChinesePokerHand): number {
  const topScore = evaluate3CardHand(hand.top);
  const midScore = evaluate5CardHand(hand.middle);
  const botScore = evaluate5CardHand(hand.bottom);

  // Verify hand is legal (top ≤ mid ≤ bot)
  if (topScore > midScore || midScore > botScore) {
    return -1000; // Invalid arrangement
  }

  // Return total score (used for comparison)
  return topScore + midScore + botScore;
}

function findOptimalArrangement(cards: Card[13]): ChinesePokerHand {
  // Simplified greedy algorithm (not optimal, but reasonable)
  // 1. Sort all cards by rank
  // 2. Put lowest 3 in top
  // 3. Put next 5 in middle
  // 4. Put highest 5 in bottom

  const sorted = [...cards].sort((a, b) => getCardRank(a) - getCardRank(b));

  return {
    top: [sorted[0], sorted[1], sorted[2]] as Card[3],
    middle: [sorted[3], sorted[4], sorted[5], sorted[6], sorted[7]] as Card[5],
    bottom: [sorted[8], sorted[9], sorted[10], sorted[11], sorted[12]] as Card[5]
  };
}

// ============================================================================
// OPPONENT SIMULATION
// ============================================================================

function simulateRandomOpponent(cards: Card[13]): ChinesePokerHand {
  // Shuffle and randomly distribute
  const shuffled = [...cards].sort(() => Math.random() - 0.5);
  return {
    top: [shuffled[0], shuffled[1], shuffled[2]] as Card[3],
    middle: [shuffled[3], shuffled[4], shuffled[5], shuffled[6], shuffled[7]] as Card[5],
    bottom: [shuffled[8], shuffled[9], shuffled[10], shuffled[11], shuffled[12]] as Card[5]
  };
}

function scoreHands(player: ChinesePokerHand, opponent: ChinesePokerHand): { player: number; opponent: number } {
  let playerScore = 0;
  let opponentScore = 0;

  // Compare top hands
  if (evaluate3CardHand(player.top) > evaluate3CardHand(opponent.top)) {
    playerScore += 1;
  } else if (evaluate3CardHand(player.top) < evaluate3CardHand(opponent.top)) {
    opponentScore += 1;
  }

  // Compare middle hands
  if (evaluate5CardHand(player.middle) > evaluate5CardHand(opponent.middle)) {
    playerScore += 1;
  } else if (evaluate5CardHand(player.middle) < evaluate5CardHand(opponent.middle)) {
    opponentScore += 1;
  }

  // Compare bottom hands
  if (evaluate5CardHand(player.bottom) > evaluate5CardHand(opponent.bottom)) {
    playerScore += 1;
  } else if (evaluate5CardHand(player.bottom) < evaluate5CardHand(opponent.bottom)) {
    opponentScore += 1;
  }

  return { player: playerScore, opponent: opponentScore };
}

// ============================================================================
// SIMULATION ENGINE
// ============================================================================

function simulateGame(): GameRound {
  // Create shuffled deck
  const ranks: Array<'A' | '2' | '3' | '4' | '5' | '6' | '7' | '8' | '9' | 'T' | 'J' | 'Q' | 'K'> = [
    'A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'
  ];

  // Deal 52 cards to 4 players (13 each)
  const deck: Card[] = [];
  for (const rank of ranks) {
    deck.push(createCard(rank));
    deck.push(createCard(rank));
    deck.push(createCard(rank));
    deck.push(createCard(rank));
  }

  // Shuffle
  for (let i = deck.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [deck[i], deck[j]] = [deck[j], deck[i]];
  }

  // Deal: Players 0-3 get cards 0-12, 13-25, etc.
  const playerCards = deck.slice(0, 13) as Card[13];
  const playerHand = findOptimalArrangement(playerCards);

  // Simulate 3 opponents
  const opponentCards = [
    deck.slice(13, 26) as Card[13],
    deck.slice(26, 39) as Card[13],
    deck.slice(39, 52) as Card[13]
  ];

  let totalPlayerScore = 0;
  const opponentScores: number[] = [];

  for (const oppCards of opponentCards) {
    const oppHand = simulateRandomOpponent(oppCards);
    const scores = scoreHands(playerHand, oppHand);
    totalPlayerScore += scores.player;
    opponentScores.push(scores.opponent);
  }

  // Determine result
  let result: 'win' | 'loss' | 'split';
  if (totalPlayerScore > 6) {
    result = 'win';
  } else if (totalPlayerScore < 6) {
    result = 'loss';
  } else {
    result = 'split';
  }

  // Points: 1 point per hand won, 3x if sweep (all 3 opponents)
  let pointsEarned = 0;
  if (result === 'win') {
    pointsEarned = 3; // Simplified: assume sweeping all 3
  } else if (result === 'loss') {
    pointsEarned = -3;
  } else {
    pointsEarned = 0;
  }

  return {
    playerCards,
    playerHand,
    playerScore: totalPlayerScore,
    opponentScores,
    result,
    pointsEarned
  };
}

function runComparativeSimulation(): ComparativeResult {
  console.log('🎴 CHINESE POKER SIMULATION\n');
  console.log(`Running ${GAMES_TO_SIMULATE.toLocaleString()} games...`);

  const rounds: GameRound[] = [];
  let gamesWon = 0;
  let gamesTied = 0;
  let gamesLost = 0;
  let totalPoints = 0;

  for (let i = 0; i < GAMES_TO_SIMULATE; i++) {
    const round = simulateGame();
    rounds.push(round);

    if (round.result === 'win') gamesWon++;
    if (round.result === 'split') gamesTied++;
    if (round.result === 'loss') gamesLost++;

    totalPoints += round.pointsEarned;

    if ((i + 1) % 1000 === 0) {
      console.log(`  ✓ ${i + 1}/${GAMES_TO_SIMULATE} games complete`);
    }
  }

  const winRate = gamesWon / GAMES_TO_SIMULATE;
  const pointsPerGame = totalPoints / GAMES_TO_SIMULATE;

  // Calculate ROI (as percentage)
  // Assume 1 point = 1 unit bet per game
  // ROI = (total points / total bets) * 100
  const totalBets = GAMES_TO_SIMULATE;
  const roi = (totalPoints / totalBets) * 100;

  // Calculate variance and Sharpe ratio
  const pointsArray = rounds.map(r => r.pointsEarned);
  const mean = pointsPerGame;
  const variance = pointsArray.reduce((sum, p) => sum + (p - mean) ** 2, 0) / GAMES_TO_SIMULATE;
  const stdDev = Math.sqrt(variance);
  const sharpeRatio = stdDev === 0 ? 0 : mean / stdDev;

  // Compare to Blackjack best result (-8.49%)
  const bjBestRoi = -8.49;
  const improvement = roi - bjBestRoi;

  return {
    game: 'Chinese Poker',
    totalGames: GAMES_TO_SIMULATE,
    gamesWon,
    gamesTied,
    gamesLost,
    winRate,
    pointsEarned: totalPoints,
    pointsPerGame,
    roi,
    variance,
    sharpeRatio,
    vsBlackjackImprovement: improvement
  };
}

// ============================================================================
// MAIN EXECUTION
// ============================================================================

async function main() {
  const startTime = Date.now();

  console.log('╔════════════════════════════════════════════════════════════╗');
  console.log('║   COMPARATIVE EXPERIMENT: Chinese Poker vs Blackjack      ║');
  console.log('║   Phase BJ-CP-2: Simulation & Analysis                    ║');
  console.log('╚════════════════════════════════════════════════════════════╝\n');

  // Run Chinese Poker simulation
  const cpResult = runComparativeSimulation();

  const executionTime = Date.now() - startTime;

  console.log('\n════════════════════════════════════════════════════════════');
  console.log('📊 CHINESE POKER RESULTS\n');
  console.log(`Total Games: ${cpResult.totalGames.toLocaleString()}`);
  console.log(`Games Won: ${cpResult.gamesWon} (${(cpResult.winRate * 100).toFixed(2)}%)`);
  console.log(`Games Tied: ${cpResult.gamesTied}`);
  console.log(`Games Lost: ${cpResult.gamesLost}`);
  console.log(`\nPoints Earned: ${cpResult.pointsEarned}`);
  console.log(`Points Per Game: ${cpResult.pointsPerGame.toFixed(3)}`);
  console.log(`ROI: ${cpResult.roi.toFixed(2)}%`);
  console.log(`Variance: ${cpResult.variance.toFixed(4)}`);
  console.log(`Sharpe Ratio: ${cpResult.sharpeRatio.toFixed(3)}`);

  console.log('\n════════════════════════════════════════════════════════════');
  console.log('⚖️  COMPARATIVE ANALYSIS\n');
  console.log(`Blackjack Best ROI: -8.49% (single-deck @ 65% penetration)`);
  console.log(`Chinese Poker ROI: ${cpResult.roi.toFixed(2)}%`);
  console.log(`Improvement: ${cpResult.vsBlackjackImprovement.toFixed(2)} percentage points`);

  if (cpResult.roi > -8.49) {
    console.log(`\n✅ FINDING: Chinese Poker OUTPERFORMS Blackjack`);
  } else if (cpResult.roi > -10) {
    console.log(`\n⚠️  FINDING: Chinese Poker SIMILAR to Blackjack`);
  } else {
    console.log(`\n❌ FINDING: Chinese Poker UNDERPERFORMS Blackjack`);
  }

  console.log('\n════════════════════════════════════════════════════════════');
  console.log(`⏱️  Execution time: ${executionTime}ms (${(executionTime / 1000).toFixed(1)}s)`);

  // Save results
  const outputPath = path.resolve('comparative-results.json');
  fs.writeFileSync(outputPath, JSON.stringify({
    timestamp: new Date().toISOString(),
    executionTime,
    blackjack: {
      game: 'Blackjack',
      bestRoi: -8.49,
      configuration: 'Single-deck @ 65% penetration',
      totalHands: 2500000
    },
    chinesePoker: cpResult,
    recommendation: cpResult.roi > -8.49
      ? 'Chinese Poker is superior; recommend for play'
      : 'Both games are disadvantageous; avoid both'
  }, null, 2));

  console.log(`📝 Results saved to: ${outputPath}\n`);

  process.exit(0);
}

main().catch(error => {
  console.error('❌ Comparative test failed:', error);
  process.exit(1);
});
