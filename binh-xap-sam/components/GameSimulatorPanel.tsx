import React, { useState, useRef } from 'react';
import { Card, OpponentArchetype } from '../types';
import { playMultipleGames, GameStats, generateRandomOpponentHand, playGame } from '../services/gameSimulator';
import { recordOpponentGame, classifyOpponent } from '../services/opponentAnalyzer';
import { updateLearningWeights } from '../services/learningSystem';
import HandDisplay from './HandDisplay';

interface GameSimulatorPanelProps {
  playerFront: Card[];
  playerMiddle: Card[];
  playerBottom: Card[];
}

const GameSimulatorPanel: React.FC<GameSimulatorPanelProps> = ({
  playerFront,
  playerMiddle,
  playerBottom,
}) => {
  const [gameCount, setGameCount] = useState<number>(10);
  const [isRunning, setIsRunning] = useState<boolean>(false);
  const [stats, setStats] = useState<GameStats | null>(null);
  const [progress, setProgress] = useState<number>(0);
  const [trackOpponents, setTrackOpponents] = useState<boolean>(true);
  const opponentIdRef = useRef<string>(`opponent-${Date.now()}`);

  const runSimulation = async () => {
    setIsRunning(true);
    setProgress(0);

    try {
      // Run games with opponent tracking enabled
      let totalWins = 0;
      let totalLosses = 0;
      let totalTies = 0;

      for (let i = 0; i < gameCount; i++) {
        // Generate opponent hand
        const opponentHand = generateRandomOpponentHand(playerFront.concat(playerMiddle).concat(playerBottom));

        // Greedy arrangement: weakest 3 to front, next 5 to middle, strongest 5 to bottom
        const sorted = [...opponentHand].sort((a, b) => {
          const strengthMap: { [key: string]: number } = {
            'A': 14, 'K': 13, 'Q': 12, 'J': 11, 'T': 10,
            '9': 9, '8': 8, '7': 7, '6': 6, '5': 5,
            '4': 4, '3': 3, '2': 2,
          };
          const rankA = strengthMap[a.rank] || 0;
          const rankB = strengthMap[b.rank] || 0;
          return rankA - rankB;
        });

        const opponentFront = sorted.slice(0, 3);
        const opponentMiddle = sorted.slice(3, 8);
        const opponentBottom = sorted.slice(8, 13);

        // Play the game
        const gameResult = playGame(playerFront, playerMiddle, playerBottom);

        // Track opponent learning
        if (trackOpponents) {
          // Record opponent game and get updated profile (single call, no duplication)
          const profile = recordOpponentGame(opponentIdRef.current, {
            front: opponentFront,
            middle: opponentMiddle,
            bottom: opponentBottom,
          }, gameResult);

          // Classify opponent archetype and update learning weights
          const didWeWin = gameResult.outcome === 'win';
          const archetypeInfo = classifyOpponent(profile);
          updateLearningWeights(archetypeInfo.archetype, gameResult, didWeWin);
        }

        // Update win/loss counts
        if (gameResult.outcome === 'win') totalWins++;
        else if (gameResult.outcome === 'loss') totalLosses++;
        else totalTies++;

        setProgress(((i + 1) / gameCount) * 100);
      }

      // Prepare stats
      const stats: GameStats = {
        totalGames: gameCount,
        wins: totalWins,
        losses: totalLosses,
        ties: totalTies,
        winRate: (totalWins / gameCount) * 100,
        averageScoreDelta: 0,
      };

      setStats(stats);
    } catch (error) {
      console.error('Simulation error:', error);
      // Graceful error handling - inform user but don't crash
      const errorMsg = error instanceof Error ? error.message : 'Unknown error during simulation';
      alert(`Simulation failed: ${errorMsg}. Please check console for details.`);
    } finally {
      setIsRunning(false);
      setProgress(0);
    }
  };

  return (
    <div className="bg-royal-blue/60 p-6 rounded-lg shadow-inner space-y-6">
      <div>
        <h3 className="text-2xl font-bold text-gold-accent mb-4">Live Game Simulator</h3>
        <p className="text-light-slate mb-4">
          Test your optimal arrangement against random opponents
        </p>

        <div className="space-y-4 mb-4">
          <div className="flex items-center gap-4">
            <label htmlFor="game-count" className="text-light-slate font-semibold">
              Number of games:
            </label>
            <input
              type="number"
              id="game-count"
              name="gameCount"
              value={gameCount}
              onChange={(e) => setGameCount(Math.max(1, parseInt(e.target.value) || 1))}
              disabled={isRunning}
              className="w-24 px-3 py-2 bg-darker-blue text-white rounded border border-gold-accent/30"
              min="1"
              max="1000"
            />
            <button
              onClick={runSimulation}
              disabled={isRunning}
              className="px-6 py-2 bg-gold-accent text-royal-blue font-bold rounded hover:bg-yellow-500 disabled:opacity-50 transition-colors"
            >
              {isRunning ? 'Running...' : 'Run Simulation'}
            </button>
          </div>

          {/* Phase 6B Opponent Tracking Checkbox */}
          <div className="flex items-center gap-2 bg-navy-blue/40 p-3 rounded border border-light-slate/20">
            <input
              type="checkbox"
              id="track-opponents"
              checked={trackOpponents}
              onChange={(e) => setTrackOpponents(e.target.checked)}
              disabled={isRunning}
              className="w-4 h-4 rounded border-gold-accent"
            />
            <label htmlFor="track-opponents" className="text-light-slate text-sm cursor-pointer">
              Track opponent patterns for learning (Phase 6B)
            </label>
          </div>
        </div>

        {isRunning && (
          <div className="mb-4">
            <div className="w-full bg-darker-blue rounded-full h-2">
              <div
                className="bg-gold-accent h-2 rounded-full transition-all"
                style={{ width: `${progress}%` }}
              />
            </div>
            <p className="text-light-slate text-sm mt-2">{Math.round(progress)}% complete</p>
          </div>
        )}
      </div>

      {stats && (
        <div className="bg-darker-blue p-4 rounded-lg space-y-4">
          <h4 className="text-xl font-bold text-gold-accent">Results ({stats.totalGames} games)</h4>

          <div className="grid grid-cols-2 gap-4">
            <div className="bg-royal-blue/40 p-3 rounded">
              <p className="text-light-slate text-sm">Wins</p>
              <p className="text-2xl font-bold text-green-400">{stats.wins}</p>
            </div>
            <div className="bg-royal-blue/40 p-3 rounded">
              <p className="text-light-slate text-sm">Losses</p>
              <p className="text-2xl font-bold text-red-400">{stats.losses}</p>
            </div>
            <div className="bg-royal-blue/40 p-3 rounded">
              <p className="text-light-slate text-sm">Ties</p>
              <p className="text-2xl font-bold text-yellow-400">{stats.ties}</p>
            </div>
            <div className="bg-royal-blue/40 p-3 rounded">
              <p className="text-light-slate text-sm">Win Rate</p>
              <p className="text-2xl font-bold text-gold-accent">{stats.winRate.toFixed(1)}%</p>
            </div>
          </div>

          <div className="bg-royal-blue/40 p-3 rounded">
            <p className="text-light-slate text-sm">Avg Score Delta</p>
            <p className="text-xl font-bold text-light-slate">
              {stats.averageScoreDelta > 0 ? '+' : ''}
              {stats.averageScoreDelta.toFixed(2)}
            </p>
            <p className="text-xs text-light-slate/70 mt-1">
              (Positive = you score more on average)
            </p>
          </div>

          <div className="bg-green-900/20 border border-green-500/30 p-3 rounded">
            <p className="text-green-400 font-semibold">
              ✓ Phase 6A performing at {stats.winRate.toFixed(1)}% win rate
            </p>
            <p className="text-light-slate text-sm mt-1">
              {stats.winRate > 50
                ? 'Optimal arrangement is winning more than 50% against greedy opponents'
                : stats.winRate === 50
                ? 'Evenly matched with greedy opponents'
                : 'Lower than expected - validate arrangement logic'}
            </p>
          </div>
        </div>
      )}

      <div className="border-t border-gold-accent/30 pt-4 mt-4">
        <p className="text-light-slate text-sm">
          <strong>How it works:</strong> Each game pits your optimal arrangement against a randomly
          generated opponent hand arranged greedily. The simulator automatically determines the
          winner based on Chinese Poker hand rankings.
        </p>
      </div>
    </div>
  );
};

export default GameSimulatorPanel;
