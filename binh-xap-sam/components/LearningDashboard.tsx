/**
 * Phase 6C: Learning Dashboard Component
 *
 * Displays opponent learning metrics and strategy performance
 * Shows archetype classification, win rates, and convergence status
 */

import React, { useEffect, useState } from 'react';
import { OpponentArchetype } from '../types';
import { getDashboardMetrics, LearningMetrics } from '../services/learningSystem';
import { getAllProfiles } from '../services/opponentAnalyzer';

interface LearningDashboardProps {
  selectedOpponentId?: string;
}

interface DisplayMetrics extends LearningMetrics {
  opponentName: string;
}

const LearningDashboard: React.FC<LearningDashboardProps> = ({ selectedOpponentId }) => {
  const [metrics, setMetrics] = useState<DisplayMetrics[]>([]);
  const [selectedArchetype, setSelectedArchetype] = useState<OpponentArchetype | null>(null);

  // Refresh metrics from backend
  useEffect(() => {
    const refreshMetrics = () => {
      const dashboardMetrics = getDashboardMetrics();
      const profiles = getAllProfiles();

      const displayData: DisplayMetrics[] = [];

      dashboardMetrics.AGGRESSIVE && displayData.push({
        ...dashboardMetrics.AGGRESSIVE,
        opponentName: 'Aggressive Opponents',
      });
      dashboardMetrics.CONSERVATIVE && displayData.push({
        ...dashboardMetrics.CONSERVATIVE,
        opponentName: 'Conservative Opponents',
      });
      dashboardMetrics.BALANCED && displayData.push({
        ...dashboardMetrics.BALANCED,
        opponentName: 'Balanced Opponents',
      });
      dashboardMetrics.ADAPTIVE && displayData.push({
        ...dashboardMetrics.ADAPTIVE,
        opponentName: 'Adaptive Opponents',
      });

      setMetrics(displayData);

      if (displayData.length > 0) {
        setSelectedArchetype(displayData[0].archetype);
      }
    };

    refreshMetrics();
    // Refresh every 5 seconds when games are being played
    const interval = setInterval(refreshMetrics, 5000);
    return () => clearInterval(interval);
  }, []);

  const getArchetypeColor = (archetype: OpponentArchetype): string => {
    switch (archetype) {
      case OpponentArchetype.Aggressive:
        return 'from-red-600 to-red-800';
      case OpponentArchetype.Conservative:
        return 'from-blue-600 to-blue-800';
      case OpponentArchetype.Balanced:
        return 'from-purple-600 to-purple-800';
      case OpponentArchetype.Adaptive:
        return 'from-yellow-600 to-yellow-800';
      default:
        return 'from-gray-600 to-gray-800';
    }
  };

  const getArchetypeDescription = (archetype: OpponentArchetype): string => {
    switch (archetype) {
      case OpponentArchetype.Aggressive:
        return 'Places strong cards in bottom, risks early positions';
      case OpponentArchetype.Conservative:
        return 'Protects early position, weak bottom strategy';
      case OpponentArchetype.Balanced:
        return 'Distributes strength evenly across positions';
      case OpponentArchetype.Adaptive:
        return 'Changes strategy based on cards, hard to predict';
      default:
        return 'Insufficient data for classification';
    }
  };

  const getConvergenceStatus = (metrics: LearningMetrics): string => {
    if (metrics.gamesPlayed < 10) {
      return `Learning... (${metrics.gamesPlayed}/10 games)`;
    }
    if (metrics.convergenceGames === -1) {
      return `Training (${metrics.gamesPlayed} games, ${metrics.winRate.toFixed(1)}% win rate)`;
    }
    return `Converged at ${metrics.convergenceGames} games`;
  };

  if (metrics.length === 0) {
    return (
      <div className="bg-navy-blue/40 p-6 rounded-lg text-center text-light-slate">
        <p>No opponent learning data yet. Play games to start learning opponent patterns.</p>
      </div>
    );
  }

  const currentMetrics = metrics.find(m => m.archetype === selectedArchetype) || metrics[0];

  return (
    <div className="space-y-6">
      {/* Archetype Tabs */}
      <div className="flex flex-wrap gap-2">
        {metrics.map((m) => (
          <button
            key={m.archetype}
            onClick={() => setSelectedArchetype(m.archetype)}
            className={`px-4 py-2 rounded-lg font-semibold transition-all ${
              selectedArchetype === m.archetype
                ? 'bg-gold-accent text-royal-blue shadow-lg'
                : 'bg-navy-blue/60 text-light-slate hover:bg-navy-blue/80'
            }`}
          >
            {m.opponentName}
          </button>
        ))}
      </div>

      {/* Selected Archetype Details */}
      <div className={`bg-gradient-to-br ${getArchetypeColor(currentMetrics.archetype)} p-6 rounded-lg shadow-lg`}>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Left Column: Archetype Info */}
          <div className="text-white">
            <h3 className="text-2xl font-bold mb-2">{currentMetrics.opponentName}</h3>
            <p className="text-sm opacity-90 mb-4">{getArchetypeDescription(currentMetrics.archetype)}</p>

            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span>Total Games:</span>
                <span className="font-bold">{currentMetrics.gamesPlayed}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span>Wins:</span>
                <span className="font-bold">{currentMetrics.wins}</span>
              </div>
              <div className="flex justify-between text-sm">
                <span>Win Rate:</span>
                <span className="font-bold">{currentMetrics.winRate.toFixed(1)}%</span>
              </div>
            </div>
          </div>

          {/* Right Column: Strategy Weights */}
          <div className="text-white">
            <h4 className="text-lg font-bold mb-4">Learned Strategy Weights</h4>
            <div className="space-y-3">
              {/* Front Priority */}
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span>Front Position</span>
                  <span>{currentMetrics.strategyWeights.frontPriority.toFixed(0)}</span>
                </div>
                <div className="w-full bg-white/20 rounded-full h-2">
                  <div
                    className="bg-white h-2 rounded-full transition-all"
                    style={{
                      width: `${Math.min(100, (currentMetrics.strategyWeights.frontPriority / 100) * 100)}%`,
                    }}
                  />
                </div>
              </div>

              {/* Middle Priority */}
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span>Middle Position</span>
                  <span>{currentMetrics.strategyWeights.middlePriority.toFixed(0)}</span>
                </div>
                <div className="w-full bg-white/20 rounded-full h-2">
                  <div
                    className="bg-white h-2 rounded-full transition-all"
                    style={{
                      width: `${Math.min(100, (currentMetrics.strategyWeights.middlePriority / 100) * 100)}%`,
                    }}
                  />
                </div>
              </div>

              {/* Bottom Priority */}
              <div>
                <div className="flex justify-between text-sm mb-1">
                  <span>Bottom Position</span>
                  <span>{currentMetrics.strategyWeights.bottomPriority.toFixed(0)}</span>
                </div>
                <div className="w-full bg-white/20 rounded-full h-2">
                  <div
                    className="bg-white h-2 rounded-full transition-all"
                    style={{
                      width: `${Math.min(100, (currentMetrics.strategyWeights.bottomPriority / 100) * 100)}%`,
                    }}
                  />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Convergence Status */}
      <div className="bg-navy-blue/40 p-4 rounded-lg border border-light-slate/20">
        <p className="text-sm text-light-slate">
          <span className="font-semibold">Learning Status:</span> {getConvergenceStatus(currentMetrics)}
        </p>
        {currentMetrics.gamesPlayed < 50 && (
          <p className="text-xs text-yellow-400 mt-2">
            ℹ️ More data needed for reliable strategy (target: 50+ games)
          </p>
        )}
      </div>

      {/* Performance Insights */}
      <div className="bg-navy-blue/40 p-4 rounded-lg border border-light-slate/20">
        <h4 className="font-bold text-light-slate mb-2">Performance Insights</h4>
        <ul className="text-sm text-light-slate space-y-1">
          {currentMetrics.winRate < 40 && (
            <li>⚠️ Win rate below 40%. Consider adjusting strategy or gathering more opponent data.</li>
          )}
          {currentMetrics.winRate >= 40 && currentMetrics.winRate <= 60 && (
            <li>✓ Win rate in healthy range. Strategy is performing well.</li>
          )}
          {currentMetrics.winRate > 60 && (
            <li>✓ Excellent performance! Strategy is highly effective against this archetype.</li>
          )}
          {currentMetrics.gamesPlayed >= 50 && currentMetrics.convergenceGames === -1 && (
            <li>✓ Strategy has stabilized with 50+ games of data.</li>
          )}
        </ul>
      </div>
    </div>
  );
};

export default LearningDashboard;
