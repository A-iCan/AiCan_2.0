/**
 * Phase 6C: Kelly Criterion Bet Sizing
 * 
 * Optimal bankroll management for BSX games
 * Mathematical bet sizing based on edge and bankroll
 */

import { OptimizationResult } from './arrangementOptimizer';

export interface KellyBetSize {
  fraction: number;        // Fraction of bankroll to bet (0-1)
  absoluteBet: number;    // Absolute bet amount
  edge: number;           // Expected edge (EV)
  variance: number;       // Variance of outcome
  kellyFraction: number;  // Pure Kelly fraction
  halfKellyFraction: number; // Half-Kelly (more conservative)
}

export interface BankrollConfig {
  totalBankroll: number;
  riskTolerance: 'conservative' | 'moderate' | 'aggressive';
  minBet: number;
  maxBet: number;
}

export class KellyCriterionBetSizing {
  /**
   * Calculate optimal bet size using Kelly Criterion
   * 
   * Formula: f* = (bp - q) / b
   * where:
   *   f* = fraction of bankroll to bet
   *   b = odds received (net odds)
   *   p = probability of winning
   *   q = probability of losing (1 - p)
   */
  calculateBetSize(
    optimizationResult: OptimizationResult,
    bankrollConfig: BankrollConfig
  ): KellyBetSize {
    // Calculate expected edge (EV)
    const edge = optimizationResult.ev;
    
    // Calculate win probability (simplified: based on EV)
    // In BSX, we win if EV > 0
    const winProbability = this.estimateWinProbability(optimizationResult);
    const loseProbability = 1 - winProbability;
    
    // Calculate net odds (b)
    // In BSX 1-6 scoring: if we win, we get +EV; if we lose, we get -EV
    const netOdds = this.calculateNetOdds(optimizationResult);
    
    // Calculate pure Kelly fraction
    const kellyFraction = this.calculatePureKelly(winProbability, loseProbability, netOdds);
    
    // Apply risk tolerance
    const adjustedFraction = this.applyRiskTolerance(kellyFraction, bankrollConfig.riskTolerance);
    
    // Calculate absolute bet amount
    const absoluteBet = Math.max(
      bankrollConfig.minBet,
      Math.min(
        bankrollConfig.maxBet,
        bankrollConfig.totalBankroll * adjustedFraction
      )
    );
    
    // Calculate variance
    const variance = this.calculateVariance(optimizationResult);
    
    return {
      fraction: adjustedFraction,
      absoluteBet,
      edge,
      variance,
      kellyFraction,
      halfKellyFraction: kellyFraction / 2,
    };
  }

  /**
   * Estimate win probability from optimization result
   */
  private estimateWinProbability(result: OptimizationResult): number {
    // Use scoop probability and EV to estimate win probability
    // If EV > 0, we're more likely to win than lose
    if (result.ev > 0) {
      return Math.min(0.9, 0.5 + (result.ev / 6)); // Normalize EV to probability
    } else {
      return Math.max(0.1, 0.5 + (result.ev / 6));
    }
  }

  /**
   * Calculate net odds (b)
   */
  private calculateNetOdds(result: OptimizationResult): number {
    // In BSX 1-6 scoring system:
    // Win: +1 to +6 units (scoop = +6)
    // Lose: -1 to -6 units (scooped = -6)
    // Net odds = average win / average loss
    
    if (result.ev > 0) {
      // Positive EV: average win is higher
      const avgWin = result.ev + 1; // Conservative estimate
      const avgLoss = Math.abs(result.ev - 1); // Conservative estimate
      return avgWin / Math.max(avgLoss, 0.1); // Avoid division by zero
    } else {
      // Negative EV: don't bet (or bet minimum)
      return 0.1; // Very low odds
    }
  }

  /**
   * Calculate pure Kelly fraction
   */
  private calculatePureKelly(
    winProb: number,
    loseProb: number,
    netOdds: number
  ): number {
    // Kelly formula: f* = (bp - q) / b
    // where b = net odds, p = win probability, q = lose probability
    
    const numerator = (netOdds * winProb) - loseProb;
    const denominator = netOdds;
    
    if (denominator <= 0 || numerator <= 0) {
      return 0; // Don't bet if negative edge or invalid odds
    }
    
    const kellyFraction = numerator / denominator;
    
    // Clamp to reasonable range (0 to 0.25 = 25% of bankroll max)
    return Math.max(0, Math.min(0.25, kellyFraction));
  }

  /**
   * Apply risk tolerance to Kelly fraction
   */
  private applyRiskTolerance(
    kellyFraction: number,
    riskTolerance: 'conservative' | 'moderate' | 'aggressive'
  ): number {
    switch (riskTolerance) {
      case 'conservative':
        return kellyFraction * 0.25; // Quarter-Kelly (very conservative)
      case 'moderate':
        return kellyFraction * 0.5;  // Half-Kelly (moderate)
      case 'aggressive':
        return kellyFraction * 0.75; // Three-quarter Kelly (aggressive)
      default:
        return kellyFraction * 0.5;  // Default to half-Kelly
    }
  }

  /**
   * Calculate variance of outcome
   */
  private calculateVariance(result: OptimizationResult): number {
    // Variance = E[X^2] - (E[X])^2
    // Simplified: variance increases with scoop probability and foul probability
    
    const ev = result.ev;
    const scoopProb = result.scoopProbability;
    const foulProb = result.foulProbability;
    
    // Estimate variance based on outcome probabilities
    // Scoop = +6, normal win = +1 to +3, loss = -1 to -3, foul = -18
    const expectedSquared = 
      (scoopProb * 36) +           // Scoop: +6^2 = 36
      ((1 - scoopProb - foulProb) * 4) + // Normal: ±2^2 = 4 (average)
      (foulProb * 324);           // Foul: -18^2 = 324
    
    const variance = expectedSquared - (ev * ev);
    
    return Math.max(0, variance); // Variance can't be negative
  }

  /**
   * Check if bet should be made (based on Kelly Criterion)
   */
  shouldBet(optimizationResult: OptimizationResult): boolean {
    // Don't bet if:
    // 1. EV is negative
    // 2. Should surrender
    // 3. Foul probability is too high
    
    if (optimizationResult.ev <= 0) {
      return false;
    }
    
    if (optimizationResult.shouldSurrender) {
      return false;
    }
    
    if (optimizationResult.foulProbability > 0.1) {
      return false; // Too risky if foul probability > 10%
    }
    
    return true;
  }
}

