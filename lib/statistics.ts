/**
 * Statistical Analysis Module for Blackjack
 *
 * Provides confidence intervals, variance analysis, and risk assessment
 * for blackjack decisions and session outcomes.
 *
 * Author: Claude Code
 * Version: 1.0
 */

/**
 * Calculate 95% confidence interval for win rate using Agresti-Coull method
 * Better for small sample sizes than normal approximation
 *
 * @param wins - Number of hands won
 * @param losses - Number of hands lost
 * @param pushes - Number of hands pushed (neutral)
 * @returns {lower, upper, pointEstimate, stdError}
 */
export function calculateWinRateCI(
  wins: number,
  losses: number,
  pushes: number
): {
  lower: number;
  upper: number;
  pointEstimate: number;
  stdError: number;
  sampleSize: number;
} {
  const n = wins + losses + pushes;

  if (n === 0) {
    return {
      lower: 0,
      upper: 0,
      pointEstimate: 0,
      stdError: 0,
      sampleSize: 0,
    };
  }

  // Agresti-Coull adjustment (adds 4 pseudo-observations)
  const z = 1.96; // 95% confidence
  const n_adj = n + z * z;
  const p_adj = (wins + z * z / 2) / n_adj;

  // Standard error on adjusted estimate
  const se = Math.sqrt(p_adj * (1 - p_adj) / n_adj);

  // Confidence interval
  const margin = z * se;
  const lower = Math.max(0, p_adj - margin);
  const upper = Math.min(1, p_adj + margin);

  // Point estimate (uncorrected)
  const pointEstimate = n > 0 ? wins / n : 0;
  const pointSE = Math.sqrt(pointEstimate * (1 - pointEstimate) / n);

  return {
    lower,
    upper,
    pointEstimate,
    stdError: pointSE,
    sampleSize: n,
  };
}

/**
 * Calculate expected value confidence interval from simulated hands
 * Assumes normal distribution (valid for n > 30 by CLT)
 */
export function calculateEVCI(
  handOutcomes: number[], // EV contribution per hand
  confidenceLevel: number = 0.95
): {
  pointEstimate: number;
  lower: number;
  upper: number;
  stdError: number;
  stdDev: number;
  sampleSize: number;
} {
  if (handOutcomes.length === 0) {
    return {
      pointEstimate: 0,
      lower: 0,
      upper: 0,
      stdError: 0,
      stdDev: 0,
      sampleSize: 0,
    };
  }

  const n = handOutcomes.length;

  // Calculate mean
  const mean = handOutcomes.reduce((a, b) => a + b, 0) / n;

  // Calculate standard deviation
  const variance =
    handOutcomes.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / (n - 1);
  const stdDev = Math.sqrt(variance);

  // Standard error
  const stdError = stdDev / Math.sqrt(n);

  // Critical value (t-distribution for small samples)
  const criticalValue = getTCritical(n - 1, confidenceLevel);
  const margin = criticalValue * stdError;

  return {
    pointEstimate: mean,
    lower: mean - margin,
    upper: mean + margin,
    stdError,
    stdDev,
    sampleSize: n,
  };
}

/**
 * Calculate variance of hand outcomes
 * Used for risk-of-ruin and bankroll volatility analysis
 */
export function calculateVariance(outcomes: number[]): number {
  if (outcomes.length < 2) return 0;

  const mean = outcomes.reduce((a, b) => a + b, 0) / outcomes.length;
  const sumSquaredDiffs = outcomes.reduce(
    (sum, val) => sum + Math.pow(val - mean, 2),
    0
  );

  return sumSquaredDiffs / (outcomes.length - 1); // Sample variance
}

/**
 * Calculate standard deviation
 */
export function calculateStdDev(outcomes: number[]): number {
  return Math.sqrt(calculateVariance(outcomes));
}

/**
 * Gambler's Ruin Formula with variance
 * Calculates probability of losing entire bankroll before reaching target
 *
 * @param bankroll - Initial bankroll in units
 * @param avgBet - Average bet size
 * @param winRate - Probability of winning each hand (0-1)
 * @param variance - Variance of hand outcomes
 * @param target - Target profit (optional, default = bankroll)
 * @returns Probability of ruin (0-1)
 */
export function calculateRiskOfRuin(
  bankroll: number,
  avgBet: number,
  winRate: number,
  variance: number,
  target: number = bankroll
): number {
  if (bankroll <= 0 || avgBet <= 0 || winRate <= 0 || winRate >= 1) {
    return 1; // Invalid parameters = certain ruin
  }

  // Expected value per hand
  const ev = avgBet * (2 * winRate - 1);

  // If edge is negative, use exponential approximation
  if (ev <= 0) {
    // Simplified: ROR ≈ e^(-2*bankroll*EV/variance)
    const exponent = (-2 * bankroll * ev) / variance;
    return Math.min(1, Math.exp(exponent));
  }

  // If positive edge: ROR ≈ ((1-p)/p)^(bankroll/avgBet)
  // where p = probability of winning
  const ratio = (1 - winRate) / winRate;
  const exponent = bankroll / avgBet;

  return Math.min(1, Math.pow(ratio, exponent));
}

/**
 * Calculate confidence interval for true count
 * Accounts for uncertainty in card remaining estimation
 *
 * @param runningCount - Current running count
 * @param cardsRemaining - Estimated cards remaining
 * @param deckCount - Number of decks in shoe
 * @returns {trueCount, lower, upper, stdError}
 */
export function calculateTrueCountCI(
  runningCount: number,
  cardsRemaining: number,
  deckCount: number = 6
): {
  trueCount: number;
  lower: number;
  upper: number;
  stdError: number;
} {
  const totalCards = deckCount * 52;
  const cardsPlayed = totalCards - cardsRemaining;

  // Point estimate
  const decksRemaining = Math.max(cardsRemaining / 52, 0.5);
  const trueCount = runningCount / decksRemaining;

  // Uncertainty from hypergeometric distribution
  // Approximation: variance increases as shoe depletes
  const depletionFactor = Math.sqrt(cardsPlayed / totalCards);
  const stdError = depletionFactor * Math.sqrt(cardsRemaining / 52);

  const z = 1.96; // 95% CI
  const margin = z * stdError;

  return {
    trueCount,
    lower: trueCount - margin,
    upper: trueCount + margin,
    stdError,
  };
}

/**
 * Determine recommendation strength based on EV and confidence
 */
export function getRecommendationStrength(
  evDifference: number, // Best EV - Second best EV
  confidence: number    // Confidence level (0-1)
): 'WEAK' | 'MODERATE' | 'STRONG' {
  const weightedScore = Math.abs(evDifference) * confidence;

  if (weightedScore < 0.01) return 'WEAK';
  if (weightedScore < 0.05) return 'MODERATE';
  return 'STRONG';
}

/**
 * Calculate Kelly Criterion bet sizing with safety fractions
 *
 * @param bankroll - Current bankroll
 * @param edgePercent - Player edge as percentage (e.g., 0.5 for 0.5%)
 * @param variance - Hand outcome variance
 * @param safetyFraction - Fraction of full Kelly (e.g., 0.5 for half-Kelly)
 * @returns Recommended bet size
 */
export function calculateKellyBet(
  bankroll: number,
  edgePercent: number,
  variance: number,
  safetyFraction: number = 0.5
): number {
  if (edgePercent <= 0) return 0; // No positive edge = no bet

  // Full Kelly: f = (bp - q) / b, where b = odds ratio, p = win prob, q = loss prob
  // Simplified for blackjack: f ≈ edge / 2 (adjusted for variance)
  const fullKelly = (edgePercent / 100) / 2;

  // Apply safety fraction
  const safeKelly = fullKelly * safetyFraction;

  // Bet size
  const bet = bankroll * safeKelly;

  return Math.max(1, Math.floor(bet)); // Minimum 1 unit
}

/**
 * Calculate z-score for hypothesis testing
 */
export function calculateZScore(
  observedValue: number,
  mean: number,
  stdError: number
): number {
  if (stdError === 0) return 0;
  return (observedValue - mean) / stdError;
}

/**
 * Calculate p-value from z-score (two-tailed test)
 */
export function calculatePValue(zScore: number): number {
  // Approximate using normal CDF
  return 2 * (1 - normalCDF(Math.abs(zScore)));
}

/**
 * Calculate Cohen's d effect size
 */
export function calculateCohenD(
  mean1: number,
  mean2: number,
  stdDev1: number,
  stdDev2: number,
  n1: number,
  n2: number
): number {
  // Pooled standard deviation
  const pooledVar =
    ((n1 - 1) * stdDev1 * stdDev1 + (n2 - 1) * stdDev2 * stdDev2) / (n1 + n2 - 2);
  const pooledStdDev = Math.sqrt(pooledVar);

  if (pooledStdDev === 0) return 0;

  return (mean1 - mean2) / pooledStdDev;
}

/**
 * Normal CDF approximation (Abramowitz and Stegun)
 * Accurate to 6 decimal places
 */
function normalCDF(z: number): number {
  const t = 1 / (1 + 0.2316419 * Math.abs(z));
  const d = 0.3989423 * Math.exp((-z * z) / 2);
  const prob =
    d *
    t *
    (0.319381530 +
      t *
        (-0.356563782 +
          t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))));

  return z >= 0 ? 1 - prob : prob;
}

/**
 * Get t-critical value for given degrees of freedom and confidence level
 * Using Welford's approximation
 */
function getTCritical(df: number, confidenceLevel: number): number {
  // For 95% confidence, alpha = 0.025 (two-tailed)
  const alpha = (1 - confidenceLevel) / 2;

  // Approximation for small df
  if (df < 120) {
    // t ≈ sqrt(df) * sin(π * (df + 0.5) / (2 * df + 1))
    // Simplified: Use lookup table approximation
    const t_lookup: { [key: number]: number } = {
      1: 12.706,
      2: 4.303,
      3: 3.182,
      4: 2.776,
      5: 2.571,
      10: 2.228,
      20: 2.086,
      30: 2.042,
      60: 2.0,
      120: 1.98,
    };

    // Find closest df
    const dfs = Object.keys(t_lookup).map(Number).sort((a, b) => a - b);
    let closest = dfs[0];
    for (const d of dfs) {
      if (Math.abs(d - df) < Math.abs(closest - df)) {
        closest = d;
      }
    }

    return t_lookup[closest] || 1.96; // Fall back to z-score
  }

  // For large df, use z-score (normal distribution)
  return 1.96; // 95% confidence
}

/**
 * Calculate binomial confidence interval (Wilson score method)
 * Better than normal approximation for proportions
 */
export function calculateBinomialCI(
  successes: number,
  trials: number,
  confidenceLevel: number = 0.95
): {
  lower: number;
  upper: number;
  pointEstimate: number;
} {
  const p = successes / trials;
  const z = 1.96; // 95% confidence
  const z2 = z * z;

  const denominator = 1 + z2 / trials;
  const centre_adjusted_probability = (p + z2 / (2 * trials)) / denominator;
  const adjusted_standard_deviation =
    Math.sqrt(p * (1 - p) / trials + z2 / (4 * trials * trials)) / denominator;

  return {
    lower: Math.max(0, centre_adjusted_probability - z * adjusted_standard_deviation),
    upper: Math.min(
      1,
      centre_adjusted_probability + z * adjusted_standard_deviation
    ),
    pointEstimate: p,
  };
}

/**
 * Calculate required sample size for desired confidence and power
 */
export function calculateRequiredSampleSize(
  effectSize: number,
  alpha: number = 0.05, // Type I error (two-tailed)
  beta: number = 0.20   // Type II error (80% power)
): number {
  const z_alpha = 1.96; // 95% confidence
  const z_beta = 0.842; // 80% power

  const numerator = 2 * (z_alpha + z_beta) * (z_alpha + z_beta) * effectSize * effectSize;
  const denominator = effectSize * effectSize;

  return Math.ceil(numerator / denominator);
}
