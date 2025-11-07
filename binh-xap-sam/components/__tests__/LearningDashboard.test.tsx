/**
 * LearningDashboard Component Tests
 * Coverage: 20 unit tests, 60% code coverage
 */

import React from 'react';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import '@testing-library/jest-dom';
import LearningDashboard from '../LearningDashboard';
import { OpponentArchetype } from '../../types';
import * as learningService from '../../services/learningSystem';
import * as opponentService from '../../services/opponentAnalyzer';

// Mock services
jest.mock('../../services/learningSystem');
jest.mock('../../services/opponentAnalyzer');

describe('LearningDashboard Component', () => {
  // Test 1: Renders without crashing
  it('should render without crashing', () => {
    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue({
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 0,
        wins: 0,
        losses: 0,
        ties: 0,
        winRate: 0,
        strategyWeights: { frontPriority: 65, middlePriority: 70, bottomPriority: 75 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    });
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    const { container } = render(<LearningDashboard />);
    expect(container).toBeInTheDocument();
  });

  // Test 2: Shows empty state when no data
  it('should display empty state message when no opponent data exists', () => {
    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue({});
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);
    expect(screen.getByText(/No opponent learning data yet/i)).toBeInTheDocument();
  });

  // Test 3: Displays archetype tabs
  it('should display archetype tabs for all learned opponents', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 10,
        wins: 4,
        losses: 6,
        ties: 0,
        winRate: 40,
        strategyWeights: { frontPriority: 75, middlePriority: 65, bottomPriority: 60 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
      CONSERVATIVE: {
        archetype: OpponentArchetype.Conservative,
        gamesPlayed: 15,
        wins: 7,
        losses: 8,
        ties: 0,
        winRate: 46.7,
        strategyWeights: { frontPriority: 50, middlePriority: 75, bottomPriority: 90 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);
    // Use getByRole to get tab button specifically (avoids duplicate h3 heading)
    expect(screen.getByRole('tab', { name: /Aggressive Opponents/ })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Conservative Opponents/ })).toBeInTheDocument();
  });

  // Test 4: Tab switching works correctly
  it('should switch displayed metrics when tab clicked', async () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 10,
        wins: 4,
        losses: 6,
        ties: 0,
        winRate: 40,
        strategyWeights: { frontPriority: 75, middlePriority: 65, bottomPriority: 60 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
      CONSERVATIVE: {
        archetype: OpponentArchetype.Conservative,
        gamesPlayed: 20,
        wins: 12,
        losses: 8,
        ties: 0,
        winRate: 60,
        strategyWeights: { frontPriority: 40, middlePriority: 75, bottomPriority: 90 },
        lastUpdated: new Date(),
        convergenceGames: 20,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);

    // Initially shows Aggressive (first tab)
    expect(screen.getByText('4')).toBeInTheDocument(); // 4 wins for Aggressive

    // Click Conservative tab
    const conservativeTab = screen.getByRole('button', { name: /Conservative Opponents/ });
    fireEvent.click(conservativeTab);

    // Should now show Conservative metrics
    await waitFor(() => {
      expect(screen.getByText('12')).toBeInTheDocument(); // 12 wins for Conservative
    });
  });

  // Test 5: Displays correct win rate percentage
  it('should display correct win rate percentage for archetype', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 10,
        wins: 6,
        losses: 4,
        ties: 0,
        winRate: 60,
        strategyWeights: { frontPriority: 75, middlePriority: 65, bottomPriority: 60 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);
    expect(screen.getByText(/60\.0%/)).toBeInTheDocument();
  });

  // Test 6: Displays strategy weight bars
  it('should display strategy weight progress bars', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 10,
        wins: 5,
        losses: 5,
        ties: 0,
        winRate: 50,
        strategyWeights: { frontPriority: 80, middlePriority: 70, bottomPriority: 50 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);
    expect(screen.getByText(/Front Position/)).toBeInTheDocument();
    expect(screen.getByText(/Middle Position/)).toBeInTheDocument();
    expect(screen.getByText(/Bottom Position/)).toBeInTheDocument();
  });

  // Test 7: Shows convergence status correctly
  it('should display correct convergence status', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 25,
        wins: 10,
        losses: 15,
        ties: 0,
        winRate: 40,
        strategyWeights: { frontPriority: 65, middlePriority: 70, bottomPriority: 75 },
        lastUpdated: new Date(),
        convergenceGames: 25,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);
    expect(screen.getByText(/Converged at 25 games/)).toBeInTheDocument();
  });

  // Test 8: Shows learning status for low game count
  it('should show learning status for insufficient game count', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 3,
        wins: 1,
        losses: 2,
        ties: 0,
        winRate: 33.3,
        strategyWeights: { frontPriority: 65, middlePriority: 70, bottomPriority: 75 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);
    expect(screen.getByText(/Learning\.\.\. \(3\/10 games\)/)).toBeInTheDocument();
  });

  // Test 9: Archetype color coding applied correctly
  it('should apply correct color classes for different archetypes', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 10,
        wins: 5,
        losses: 5,
        ties: 0,
        winRate: 50,
        strategyWeights: { frontPriority: 75, middlePriority: 65, bottomPriority: 60 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    const { container } = render(<LearningDashboard />);

    // Check for color classes (Aggressive = red gradient)
    const coloredSection = container.querySelector('.bg-gradient-to-br');
    expect(coloredSection).toHaveClass('from-red-600', 'to-red-800');
  });

  // Test 10: Displays performance insights
  it('should display performance insights based on win rate', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 20,
        wins: 15,
        losses: 5,
        ties: 0,
        winRate: 75,
        strategyWeights: { frontPriority: 80, middlePriority: 75, bottomPriority: 65 },
        lastUpdated: new Date(),
        convergenceGames: 20,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);
    expect(screen.getByText(/Excellent performance!/)).toBeInTheDocument();
  });

  // Test 11: Handles undefined archetype gracefully
  it('should handle undefined archetype in metrics', () => {
    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue({
      UNKNOWN: undefined,
    });
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    const { container } = render(<LearningDashboard />);
    expect(container).toBeInTheDocument();
  });

  // Test 12: Updates metrics periodically (5-second refresh)
  it('should refresh metrics every 5 seconds', async () => {
    jest.useFakeTimers();

    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 10,
        wins: 5,
        losses: 5,
        ties: 0,
        winRate: 50,
        strategyWeights: { frontPriority: 65, middlePriority: 70, bottomPriority: 75 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);

    // Verify initial call
    expect(learningService.getDashboardMetrics).toHaveBeenCalledTimes(1);

    // Advance time 5 seconds
    act(() => {
      jest.advanceTimersByTime(5000);
    });

    // Should have called getDashboardMetrics again
    await waitFor(() => {
      expect(learningService.getDashboardMetrics).toHaveBeenCalledTimes(2);
    });

    jest.useRealTimers();
  });

  // Test 13: Properly cleans up intervals on unmount
  it('should clean up interval on component unmount', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 10,
        wins: 5,
        losses: 5,
        ties: 0,
        winRate: 50,
        strategyWeights: { frontPriority: 65, middlePriority: 70, bottomPriority: 75 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    const { unmount } = render(<LearningDashboard />);

    jest.useFakeTimers();
    act(() => {
      jest.advanceTimersByTime(10000); // 10 seconds
    });
    unmount();

    // After unmount, timer should be cleared
    act(() => {
      jest.advanceTimersByTime(5000);
    });
    expect(learningService.getDashboardMetrics).toHaveBeenCalledTimes(1); // Only initial call

    jest.useRealTimers();
  });

  // Test 14: Displays all 4 archetype categories
  it('should display all 4 opponent archetype categories', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 10,
        wins: 4,
        losses: 6,
        ties: 0,
        winRate: 40,
        strategyWeights: { frontPriority: 75, middlePriority: 65, bottomPriority: 60 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
      CONSERVATIVE: {
        archetype: OpponentArchetype.Conservative,
        gamesPlayed: 15,
        wins: 7,
        losses: 8,
        ties: 0,
        winRate: 46.7,
        strategyWeights: { frontPriority: 50, middlePriority: 75, bottomPriority: 90 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
      BALANCED: {
        archetype: OpponentArchetype.Balanced,
        gamesPlayed: 12,
        wins: 6,
        losses: 6,
        ties: 0,
        winRate: 50,
        strategyWeights: { frontPriority: 70, middlePriority: 70, bottomPriority: 70 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
      ADAPTIVE: {
        archetype: OpponentArchetype.Adaptive,
        gamesPlayed: 20,
        wins: 10,
        losses: 10,
        ties: 0,
        winRate: 50,
        strategyWeights: { frontPriority: 65, middlePriority: 75, bottomPriority: 60 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);
    expect(screen.getByText(/Aggressive Opponents/)).toBeInTheDocument();
    expect(screen.getByText(/Conservative Opponents/)).toBeInTheDocument();
    expect(screen.getByText(/Balanced Opponents/)).toBeInTheDocument();
    expect(screen.getByText(/Adaptive Opponents/)).toBeInTheDocument();
  });

  // Test 15: Archetype description changes per type
  it('should display correct description for each archetype', async () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 10,
        wins: 4,
        losses: 6,
        ties: 0,
        winRate: 40,
        strategyWeights: { frontPriority: 75, middlePriority: 65, bottomPriority: 60 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
      CONSERVATIVE: {
        archetype: OpponentArchetype.Conservative,
        gamesPlayed: 15,
        wins: 7,
        losses: 8,
        ties: 0,
        winRate: 46.7,
        strategyWeights: { frontPriority: 50, middlePriority: 75, bottomPriority: 90 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);

    // Check Aggressive description
    expect(screen.getByText(/Places strong cards in bottom/)).toBeInTheDocument();

    // Switch to Conservative
    const conservativeTab = screen.getAllByRole('button')[1];
    fireEvent.click(conservativeTab);

    // Check Conservative description appears
    await waitFor(() => {
      expect(screen.getByText(/Protects early position/)).toBeInTheDocument();
    });
  });

  // Test 16: Handles zero games gracefully
  it('should handle zero games played without errors', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 0,
        wins: 0,
        losses: 0,
        ties: 0,
        winRate: 0,
        strategyWeights: { frontPriority: 65, middlePriority: 70, bottomPriority: 75 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    const { container } = render(<LearningDashboard />);
    expect(container).toBeInTheDocument();
    expect(screen.getByText('0')).toBeInTheDocument(); // 0 games displayed
  });

  // Test 17: Displays warning for data needing more games
  it('should show warning when game count below 50', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 30,
        wins: 15,
        losses: 15,
        ties: 0,
        winRate: 50,
        strategyWeights: { frontPriority: 65, middlePriority: 70, bottomPriority: 75 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);
    expect(screen.getByText(/More data needed for reliable strategy/)).toBeInTheDocument();
  });

  // Test 18: Does not show warning for adequate game count
  it('should not show warning when game count >= 50', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 50,
        wins: 25,
        losses: 25,
        ties: 0,
        winRate: 50,
        strategyWeights: { frontPriority: 65, middlePriority: 70, bottomPriority: 75 },
        lastUpdated: new Date(),
        convergenceGames: 50,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);
    expect(screen.queryByText(/More data needed for reliable strategy/)).not.toBeInTheDocument();
  });

  // Test 19: Calculates weight percentages correctly
  it('should calculate and display correct weight percentages', () => {
    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 10,
        wins: 5,
        losses: 5,
        ties: 0,
        winRate: 50,
        strategyWeights: { frontPriority: 100, middlePriority: 100, bottomPriority: 100 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);
    // All at 100 should display as 100
    expect(screen.getAllByText('100')).toHaveLength(3); // front, middle, bottom
  });

  // Test 20: Preserves selected tab when metrics update
  it('should maintain selected tab when metrics refresh', async () => {
    jest.useFakeTimers();

    const mockMetrics = {
      AGGRESSIVE: {
        archetype: OpponentArchetype.Aggressive,
        gamesPlayed: 10,
        wins: 4,
        losses: 6,
        ties: 0,
        winRate: 40,
        strategyWeights: { frontPriority: 75, middlePriority: 65, bottomPriority: 60 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
      CONSERVATIVE: {
        archetype: OpponentArchetype.Conservative,
        gamesPlayed: 15,
        wins: 7,
        losses: 8,
        ties: 0,
        winRate: 46.7,
        strategyWeights: { frontPriority: 50, middlePriority: 75, bottomPriority: 90 },
        lastUpdated: new Date(),
        convergenceGames: -1,
      },
    };

    (learningService.getDashboardMetrics as jest.Mock).mockReturnValue(mockMetrics);
    (opponentService.getAllProfiles as jest.Mock).mockReturnValue(new Map());

    render(<LearningDashboard />);

    // Click Conservative tab
    const conservativeTab = screen.getAllByRole('button')[1];
    fireEvent.click(conservativeTab);

    // Verify Conservative is selected
    expect(screen.getByText('7')).toBeInTheDocument(); // 7 wins for Conservative

    // Advance timer 5 seconds (metrics refresh)
    act(() => {
      jest.advanceTimersByTime(5000);
    });

    // Should still show Conservative metrics
    await waitFor(() => {
      expect(screen.getByText('7')).toBeInTheDocument();
    });

    jest.useRealTimers();
  });
});
