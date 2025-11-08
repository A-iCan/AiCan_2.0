/**
 * StrategyExplainer Component Tests
 * Coverage: 15 unit tests
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import StrategyExplainer from '../StrategyExplainer';
import { OpponentArchetype } from '../../types';
import * as counterStrategyService from '../../services/counterStrategyAdapter';

// Mock service
jest.mock('../../services/counterStrategyAdapter');

describe('StrategyExplainer Component', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  // Test 1: Renders without crashing
  it('should render without crashing', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test explanation');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 70, middle: 65, bottom: 60 },
    });

    const { container } = render(
      <StrategyExplainer archetype={OpponentArchetype.Aggressive} />
    );
    expect(container).toBeInTheDocument();
  });

  // Test 2: Displays strategy recommendations
  it('should display strategy recommendations', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Counter aggressive opponents');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 75, middle: 65, bottom: 55 },
    });

    render(<StrategyExplainer archetype={OpponentArchetype.Aggressive} />);
    expect(screen.getByText(/Counter aggressive opponents/)).toBeInTheDocument();
  });

  // Test 3: Shows opponent archetype classification
  it('should display opponent archetype classification', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 70, middle: 65, bottom: 60 },
    });

    render(<StrategyExplainer archetype={OpponentArchetype.Conservative} />);
    expect(screen.getByText(/Counter-Strategy Analysis/)).toBeInTheDocument();
  });

  // Test 4: Displays learning progress
  it('should display learning progress when games played > 0', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 70, middle: 65, bottom: 60 },
    });

    render(
      <StrategyExplainer
        archetype={OpponentArchetype.Aggressive}
        gamesPlayed={10}
        winRate={60}
      />
    );
    expect(screen.getByText(/Performance Against This Archetype/)).toBeInTheDocument();
    expect(screen.getByText('10')).toBeInTheDocument(); // Games analyzed
  });

  // Test 5: Shows confidence scores correctly
  it('should display correct priority scores', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 80, middle: 70, bottom: 50 },
    });

    render(<StrategyExplainer archetype={OpponentArchetype.Aggressive} />);
    // Use regex to match numbers even if split by other elements
    expect(screen.getByText(/^80$/)).toBeInTheDocument(); // Front priority
    expect(screen.getByText(/^70$/)).toBeInTheDocument(); // Middle priority
    expect(screen.getByText(/^50$/)).toBeInTheDocument(); // Bottom priority
  });

  // Test 6: Handles missing data gracefully
  it('should handle missing gamesPlayed gracefully', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 70, middle: 65, bottom: 60 },
    });

    const { container } = render(
      <StrategyExplainer archetype={OpponentArchetype.Aggressive} />
    );
    expect(container).toBeInTheDocument();
    expect(screen.queryByText(/Performance Against This Archetype/)).not.toBeInTheDocument();
  });

  // Test 7: Updates when props change
  it('should update when archetype prop changes', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 70, middle: 65, bottom: 60 },
    });

    const { rerender } = render(
      <StrategyExplainer archetype={OpponentArchetype.Aggressive} />
    );

    rerender(<StrategyExplainer archetype={OpponentArchetype.Conservative} />);
    expect(counterStrategyService.explainCounterStrategy).toHaveBeenCalledWith(
      OpponentArchetype.Conservative
    );
  });

  // Test 8: Displays weight recommendations
  it('should display weight recommendations for each position', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 75, middle: 65, bottom: 55 },
    });

    render(<StrategyExplainer archetype={OpponentArchetype.Aggressive} />);
    expect(screen.getByText(/Front Hand/)).toBeInTheDocument();
    expect(screen.getByText(/Middle Hand/)).toBeInTheDocument();
    expect(screen.getByText(/Bottom Hand/)).toBeInTheDocument();
  });

  // Test 9: Shows convergence status
  it('should display performance feedback when games played > 0', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 70, middle: 65, bottom: 60 },
    });

    render(
      <StrategyExplainer
        archetype={OpponentArchetype.Aggressive}
        gamesPlayed={25}
        winRate={55}
      />
    );
    expect(screen.getByText(/Current Win Rate/)).toBeInTheDocument();
    expect(screen.getByText('55.0%')).toBeInTheDocument();
  });

  // Test 10: Displays win rate improvement
  it('should display win rate with correct color for high win rate', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 70, middle: 65, bottom: 60 },
    });

    render(
      <StrategyExplainer
        archetype={OpponentArchetype.Aggressive}
        gamesPlayed={20}
        winRate={65}
      />
    );
    const winRateElement = screen.getByText('65.0%');
    expect(winRateElement).toHaveClass('text-green-400');
  });

  // Test 11: Updates on archetype change
  it('should call explainCounterStrategy with correct archetype', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 70, middle: 65, bottom: 60 },
    });

    render(<StrategyExplainer archetype={OpponentArchetype.Balanced} />);
    expect(counterStrategyService.explainCounterStrategy).toHaveBeenCalledWith(
      OpponentArchetype.Balanced
    );
  });

  // Test 12: Handles invalid archetype
  it('should handle Unknown archetype gracefully', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 70, middle: 65, bottom: 60 },
    });

    const { container } = render(
      <StrategyExplainer archetype={OpponentArchetype.Unknown} />
    );
    expect(container).toBeInTheDocument();
  });

  // Test 13: Displays learning curve
  it('should display strategic insights for each archetype', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 70, middle: 65, bottom: 60 },
    });

    render(<StrategyExplainer archetype={OpponentArchetype.Aggressive} />);
    expect(screen.getByText(/Strategic Insights/)).toBeInTheDocument();
    expect(screen.getByText(/Aggressive opponents sacrifice front strength/)).toBeInTheDocument();
  });

  // Test 14: Shows recommendation accuracy
  it('should display performance recommendations based on win rate', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 70, middle: 65, bottom: 60 },
    });

    render(
      <StrategyExplainer
        archetype={OpponentArchetype.Aggressive}
        gamesPlayed={15}
        winRate={35}
      />
    );
    expect(screen.getByText(/Win rate below 40%/)).toBeInTheDocument();
  });

  // Test 15: Cleanup on unmount
  it('should cleanup on unmount without errors', () => {
    (counterStrategyService.explainCounterStrategy as jest.Mock).mockReturnValue('Test');
    (counterStrategyService.getCounterStrategy as jest.Mock).mockReturnValue({
      priority: { front: 70, middle: 65, bottom: 60 },
    });

    const { unmount } = render(
      <StrategyExplainer archetype={OpponentArchetype.Aggressive} />
    );
    expect(() => unmount()).not.toThrow();
  });
});

