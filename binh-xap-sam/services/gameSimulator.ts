/**
 * Chinese Poker Game Simulator
 * Automatically plays games: user's optimal arrangement vs random opponents
 * Tracks win/loss/tie outcomes for Phase 6A validation
 */

import { Card, Rank, Suit } from '../types';
import { evaluateHandStrength } from './arrangementOptimizer';
import { validateArrangement } from './chinesePokerRules';

export interface GameResult {
  playerFront: Card[];
  playerMiddle: Card[];
  playerBottom: Card[];
  opponentFront: Card[];
  opponentMiddle: Card[];
  opponentBottom: Card[];
  playerScore: number;
  opponentScore: number;
  scoreDelta: number;  // Player score - Opponent score
  outcome: 'win' | 'loss' | 'tie';
  timestamp: Date;
}

export interface GameStats {
  totalGames: number;
  wins: number;
  losses: number;
  ties: number;
  winRate: number;
  averageScoreDelta: number;
}

/**
 * Generate a random 13-card hand (deck without player's cards)
 */
export function generateRandomOpponentHand(playerCards: Card[]): Card[] {
  const allRanks: Rank[] = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'];
  const allSuits: Suit[] = ['H', 'D', 'C', 'S'];

  // Create full deck
  const fullDeck: Card[] = [];
  for (const rank of allRanks) {
    for (const suit of allSuits) {
      fullDeck.push({ rank, suit });
    }
  }

  // Remove player's cards
  const playerCardStrings = playerCards.map(c => `${c.rank}${c.suit}`);
  const availableCards = fullDeck.filter(
    c => !playerCardStrings.includes(`${c.rank}${c.suit}`)
  );

  // Randomly select 13 cards for opponent
  const opponentHand: Card[] = [];
  for (let i = 0; i < 13; i++) {
    const randomIndex = Math.floor(Math.random() * availableCards.length);
    opponentHand.push(availableCards[randomIndex]);
    availableCards.splice(randomIndex, 1);
  }

  return opponentHand;
}

/**
 * Simple greedy arrangement for opponent (not optimal, just baseline)
 */
export function greedyArrange(cards: Card[]): {
  front: Card[];
  middle: Card[];
  bottom: Card[];
} {
  // Sort by card strength (A=14, K=13, ... 2=2)
  const rankValues: Record<Rank, number> = {
    'A': 14, 'K': 13, 'Q': 12, 'J': 11, 'T': 10,
    '9': 9, '8': 8, '7': 7, '6': 6, '5': 5, '4': 4, '3': 3, '2': 2,
  };

  const sorted = [...cards].sort((a, b) => rankValues[b.rank] - rankValues[a.rank]);

  // Greedy: put weakest 3 in front, next 5 in middle, strongest 5 in bottom
  const front = sorted.slice(10, 13); // Weakest 3
  const middle = sorted.slice(5, 10); // Middle 5
  const bottom = sorted.slice(0, 5); // Strongest 5

  return { front, middle, bottom };
}

/**
 * Calculate score for a hand (simple scoring)
 */
function calculateHandScore(front: Card[], middle: Card[], bottom: Card[]): number {
  const frontStrength = evaluateHandStrength(front);
  const middleStrength = evaluateHandStrength(middle);
  const bottomStrength = evaluateHandStrength(bottom);

  return frontStrength.score + middleStrength.score + bottomStrength.score;
}

/**
 * Determine game outcome: compare player vs opponent arrangements
 * Now includes validation to detect foul hands
 */
export function determineWinner(
  playerFront: Card[],
  playerMiddle: Card[],
  playerBottom: Card[],
  opponentFront: Card[],
  opponentMiddle: Card[],
  opponentBottom: Card[]
): { outcome: 'win' | 'loss' | 'tie'; playerScore: number; opponentScore: number } {
  // Validate arrangements (foul hands are penalized)
  const playerValidation = validateArrangement(playerFront, playerMiddle, playerBottom);
  const opponentValidation = validateArrangement(opponentFront, opponentMiddle, opponentBottom);

  // Handle foul hands: penalize with -999 score
  const playerScore = playerValidation.isValid 
    ? calculateHandScore(playerFront, playerMiddle, playerBottom)
    : -999; // Foul penalty
  
  const opponentScore = opponentValidation.isValid
    ? calculateHandScore(opponentFront, opponentMiddle, opponentBottom)
    : -999; // Foul penalty

  if (playerScore > opponentScore) {
    return { outcome: 'win', playerScore, opponentScore };
  } else if (playerScore < opponentScore) {
    return { outcome: 'loss', playerScore, opponentScore };
  } else {
    return { outcome: 'tie', playerScore, opponentScore };
  }
}

/**
 * Play a single game: player arrangement vs random opponent
 */
export function playGame(
  playerFront: Card[],
  playerMiddle: Card[],
  playerBottom: Card[]
): GameResult {
  const allPlayerCards = [...playerFront, ...playerMiddle, ...playerBottom];
  const opponentCards = generateRandomOpponentHand(allPlayerCards);
  const opponentArrangement = greedyArrange(opponentCards);

  const { outcome, playerScore, opponentScore } = determineWinner(
    playerFront,
    playerMiddle,
    playerBottom,
    opponentArrangement.front,
    opponentArrangement.middle,
    opponentArrangement.bottom
  );

  return {
    playerFront,
    playerMiddle,
    playerBottom,
    opponentFront: opponentArrangement.front,
    opponentMiddle: opponentArrangement.middle,
    opponentBottom: opponentArrangement.bottom,
    playerScore,
    opponentScore,
    scoreDelta: playerScore - opponentScore,
    outcome,
    timestamp: new Date(),
  };
}

/**
 * Play multiple games and collect statistics
 */
export function playMultipleGames(
  playerFront: Card[],
  playerMiddle: Card[],
  playerBottom: Card[],
  numGames: number
): { games: GameResult[]; stats: GameStats } {
  const games: GameResult[] = [];
  let wins = 0;
  let losses = 0;
  let ties = 0;
  let totalScoreDelta = 0;

  for (let i = 0; i < numGames; i++) {
    const gameResult = playGame(playerFront, playerMiddle, playerBottom);
    games.push(gameResult);

    if (gameResult.outcome === 'win') wins++;
    else if (gameResult.outcome === 'loss') losses++;
    else ties++;

    totalScoreDelta += gameResult.playerScore - gameResult.opponentScore;
  }

  const stats: GameStats = {
    totalGames: numGames,
    wins,
    losses,
    ties,
    winRate: (wins / numGames) * 100,
    averageScoreDelta: totalScoreDelta / numGames,
  };

  return { games, stats };
}
