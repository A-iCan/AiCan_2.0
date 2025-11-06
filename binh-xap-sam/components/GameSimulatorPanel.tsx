import React, { useState } from 'react';
import { Card } from '../types';
import { playMultipleGames, GameStats } from '../services/gameSimulator';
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

  const runSimulation = async () => {
    setIsRunning(true);
    setProgress(0);

    try {
      // Run games in batches to show progress
      const batchSize = 10;
      const batches = Math.ceil(gameCount / batchSize);
      let allStats: GameStats | null = null;

      for (let i = 0; i < batches; i++) {
        const size = Math.min(batchSize, gameCount - i * batchSize);
        const { stats: batchStats } = playMultipleGames(
          playerFront,
          playerMiddle,
          playerBottom,
          size
        );

        // Accumulate stats
        if (allStats) {
          allStats = {
            totalGames: allStats.totalGames + batchStats.totalGames,
            wins: allStats.wins + batchStats.wins,
            losses: allStats.losses + batchStats.losses,
            ties: allStats.ties + batchStats.ties,
            winRate: 0, // Calculate below
            averageScoreDelta: 0, // Calculate below
          };
        } else {
          allStats = batchStats;
        }

        setProgress(((i + 1) / batches) * 100);
      }

      if (allStats) {
        allStats.winRate = (allStats.wins / allStats.totalGames) * 100;
        setStats(allStats);
      }
    } catch (error) {
      console.error('Simulation error:', error);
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

        <div className="flex items-center gap-4 mb-4">
          <label className="text-light-slate font-semibold">Number of games:</label>
          <input
            type="number"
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
