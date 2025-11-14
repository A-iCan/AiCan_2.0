/**
 * Phase 6C: Strategy Explainer Component
 *
 * Displays counter-strategy reasoning and recommendations based on opponent archetype
 */

import React from 'react';
import { OpponentArchetype } from '../types';
import { explainCounterStrategy, getCounterStrategy } from '../services/counterStrategyAdapter';

interface StrategyExplainerProps {
  archetype: OpponentArchetype;
  winRate?: number;
  gamesPlayed?: number;
}

const StrategyExplainer: React.FC<StrategyExplainerProps> = ({
  archetype,
  winRate = 0,
  gamesPlayed = 0,
}) => {
  const explanation = explainCounterStrategy(archetype);
  const strategy = getCounterStrategy(archetype, []);

  const getPriorityColor = (priority: number): string => {
    if (priority >= 70) return 'text-red-400';
    if (priority >= 60) return 'text-yellow-400';
    return 'text-green-400';
  };

  const getPriorityLabel = (priority: number): string => {
    if (priority >= 70) return 'High Priority';
    if (priority >= 50) return 'Medium Priority';
    return 'Low Priority';
  };

  const getArchetypeBgColor = (archetype: OpponentArchetype): string => {
    switch (archetype) {
      case OpponentArchetype.Aggressive:
        return 'from-red-700/20 to-red-900/20 border-red-600/50';
      case OpponentArchetype.Conservative:
        return 'from-blue-700/20 to-blue-900/20 border-blue-600/50';
      case OpponentArchetype.Balanced:
        return 'from-purple-700/20 to-purple-900/20 border-purple-600/50';
      case OpponentArchetype.Adaptive:
        return 'from-yellow-700/20 to-yellow-900/20 border-yellow-600/50';
      default:
        return 'from-gray-700/20 to-gray-900/20 border-gray-600/50';
    }
  };

  return (
    <div
      className={`bg-gradient-to-br ${getArchetypeBgColor(archetype)} border rounded-lg p-6 space-y-6`}
    >
      {/* Header */}
      <div>
        <h3 className="text-xl font-bold text-gold-accent mb-2">Counter-Strategy Analysis</h3>
        <p className="text-light-slate text-sm">{explanation}</p>
      </div>

      {/* Strategy Breakdown */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Front Hand Priority */}
        <div className="bg-navy-blue/40 p-4 rounded-lg border border-light-slate/20">
          <h4 className="font-semibold text-light-slate mb-2">Front Hand</h4>
          <div className={`text-lg font-bold ${getPriorityColor(strategy.priority.front)} mb-2`}>
            {strategy.priority.front} Priority
          </div>
          <p className="text-xs text-light-slate">
            {getPriorityLabel(strategy.priority.front)} - Focus on winning or defending early position
          </p>
          <div className="mt-3 bg-white/10 rounded-full h-2">
            <div
              className="bg-blue-400 h-2 rounded-full"
              style={{ width: `${strategy.priority.front}%` }}
            />
          </div>
        </div>

        {/* Middle Hand Priority */}
        <div className="bg-navy-blue/40 p-4 rounded-lg border border-light-slate/20">
          <h4 className="font-semibold text-light-slate mb-2">Middle Hand</h4>
          <div className={`text-lg font-bold ${getPriorityColor(strategy.priority.middle)} mb-2`}>
            {strategy.priority.middle} Priority
          </div>
          <p className="text-xs text-light-slate">
            {getPriorityLabel(strategy.priority.middle)} - Maintain competitive middle strength
          </p>
          <div className="mt-3 bg-white/10 rounded-full h-2">
            <div
              className="bg-purple-400 h-2 rounded-full"
              style={{ width: `${strategy.priority.middle}%` }}
            />
          </div>
        </div>

        {/* Bottom Hand Priority */}
        <div className="bg-navy-blue/40 p-4 rounded-lg border border-light-slate/20">
          <h4 className="font-semibold text-light-slate mb-2">Bottom Hand</h4>
          <div className={`text-lg font-bold ${getPriorityColor(strategy.priority.bottom)} mb-2`}>
            {strategy.priority.bottom} Priority
          </div>
          <p className="text-xs text-light-slate">
            {getPriorityLabel(strategy.priority.bottom)} - Optimize bottom hand strength accordingly
          </p>
          <div className="mt-3 bg-white/10 rounded-full h-2">
            <div
              className="bg-pink-400 h-2 rounded-full"
              style={{ width: `${strategy.priority.bottom}%` }}
            />
          </div>
        </div>
      </div>

      {/* Performance Feedback */}
      {gamesPlayed > 0 && (
        <div className="bg-navy-blue/40 p-4 rounded-lg border border-light-slate/20">
          <h4 className="font-semibold text-light-slate mb-3">Performance Against This Archetype</h4>
          <div className="flex items-end justify-between">
            <div>
              <p className="text-sm text-light-slate mb-1">Current Win Rate</p>
              <p className={`text-3xl font-bold ${winRate > 50 ? 'text-green-400' : 'text-yellow-400'}`}>
                {winRate.toFixed(1)}%
              </p>
            </div>
            <div className="text-right">
              <p className="text-sm text-light-slate mb-1">Games Analyzed</p>
              <p className="text-2xl font-bold text-light-slate">{gamesPlayed}</p>
            </div>
          </div>

          {/* Performance Recommendations */}
          <div className="mt-4 text-sm text-light-slate">
            {winRate < 40 && (
              <p className="text-red-400">
                ⚠️ Win rate below 40%. This strategy may need adjustment or more games to converge.
              </p>
            )}
            {winRate >= 40 && winRate <= 50 && (
              <p className="text-yellow-400">
                ℹ️ Close to 50%. Continue gathering data to refine the strategy.
              </p>
            )}
            {winRate > 50 && winRate <= 60 && (
              <p className="text-green-400">✓ Solid performance. Strategy is working well.</p>
            )}
            {winRate > 60 && (
              <p className="text-green-300">
                ✓✓ Excellent! This counter-strategy is highly effective against this archetype.
              </p>
            )}
          </div>
        </div>
      )}

      {/* Key Insights */}
      <div className="bg-navy-blue/40 p-4 rounded-lg border border-light-slate/20">
        <h4 className="font-semibold text-light-slate mb-3">Strategic Insights</h4>
        <ul className="text-sm text-light-slate space-y-2">
          {archetype === OpponentArchetype.Aggressive && (
            <>
              <li>• Aggressive opponents sacrifice front strength for powerful bottom hands</li>
              <li>• Counter by securing wins in front and middle positions</li>
              <li>• Accept losses in bottom to gain overall advantage</li>
            </>
          )}
          {archetype === OpponentArchetype.Conservative && (
            <>
              <li>• Conservative players protect their front position heavily</li>
              <li>• Their bottom hand is typically their weakest point</li>
              <li>• Exploit this weakness while maintaining competitive middle strength</li>
            </>
          )}
          {archetype === OpponentArchetype.Balanced && (
            <>
              <li>• Balanced players distribute strength evenly across all positions</li>
              <li>• No clear exploitable weakness in any position</li>
              <li>• Create strategic imbalance by favoring certain positions</li>
            </>
          )}
          {archetype === OpponentArchetype.Adaptive && (
            <>
              <li>• Adaptive opponents adjust their strategy based on available cards</li>
              <li>• They are difficult to predict with static strategies</li>
              <li>• Maintain slight middle emphasis to stay competitive across scenarios</li>
            </>
          )}
        </ul>
      </div>
    </div>
  );
};

export default StrategyExplainer;
