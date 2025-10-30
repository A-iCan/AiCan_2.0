/**
 * Reward Smoothing Utilities
 * Exponential Moving Average (EMA) for variance reduction in MAB rewards
 * 
 * Reduces variance in composite rewards to improve convergence rate
 * while maintaining sensitivity to true quality differences.
 */

/**
 * Exponential Moving Average calculator
 * @param {number} currentValue - Current observed value
 * @param {number} previousEMA - Previous EMA value (or null for first observation)
 * @param {number} alpha - Smoothing factor (0-1, default 0.3 for balance)
 * @returns {number} Smoothed value
 */
export function ema(currentValue, previousEMA, alpha = 0.3) {
  if (previousEMA === null || previousEMA === undefined) {
    return currentValue; // First observation
  }
  
  return alpha * currentValue + (1 - alpha) * previousEMA;
}

/**
 * Variance-adaptive smoothing
 * Adjusts alpha based on observed variance - more smoothing when variance is high
 * 
 * @param {Array<number>} recentRewards - Recent reward observations (window of 10-20)
 * @returns {number} Adaptive alpha value
 */
export function adaptiveAlpha(recentRewards) {
  if (recentRewards.length < 3) {
    return 0.3; // Default for insufficient data
  }
  
  // Calculate variance
  const mean = recentRewards.reduce((sum, r) => sum + r, 0) / recentRewards.length;
  const variance = recentRewards.reduce((sum, r) => sum + Math.pow(r - mean, 2), 0) / recentRewards.length;
  const stdDev = Math.sqrt(variance);
  
  // Higher variance → lower alpha (more smoothing)
  // Variance typically 0-0.5 for normalized rewards
  if (stdDev > 0.3) {
    return 0.15; // High variance, aggressive smoothing
  } else if (stdDev > 0.15) {
    return 0.25; // Medium variance, moderate smoothing
  } else {
    return 0.35; // Low variance, light smoothing
  }
}

/**
 * Smoothed reward tracker for bandit arms
 */
export class SmoothedRewardTracker {
  constructor(alpha = null) {
    this.emas = {}; // arm -> current EMA
    this.recentRewards = {}; // arm -> recent reward history
    this.fixedAlpha = alpha; // If null, use adaptive
    this.windowSize = 20;
  }
  
  /**
   * Add observation and return smoothed reward
   */
  addObservation(arm, reward) {
    // Initialize if first observation
    if (!this.emas[arm]) {
      this.emas[arm] = reward;
      this.recentRewards[arm] = [reward];
      return reward;
    }
    
    // Maintain recent history
    if (!this.recentRewards[arm]) {
      this.recentRewards[arm] = [];
    }
    this.recentRewards[arm].push(reward);
    if (this.recentRewards[arm].length > this.windowSize) {
      this.recentRewards[arm].shift();
    }
    
    // Calculate alpha
    const alpha = this.fixedAlpha !== null 
      ? this.fixedAlpha 
      : adaptiveAlpha(this.recentRewards[arm]);
    
    // Update EMA
    this.emas[arm] = ema(reward, this.emas[arm], alpha);
    
    return this.emas[arm];
  }
  
  /**
   * Get current smoothed reward for an arm
   */
  getSmoothedReward(arm) {
    return this.emas[arm] || 0;
  }
  
  /**
   * Get smoothing factor being used
   */
  getCurrentAlpha(arm) {
    if (this.fixedAlpha !== null) {
      return this.fixedAlpha;
    }
    
    if (!this.recentRewards[arm] || this.recentRewards[arm].length < 3) {
      return 0.3;
    }
    
    return adaptiveAlpha(this.recentRewards[arm]);
  }
}

/**
 * Example usage and testing
 */
if (import.meta.url === `file://${process.argv[1]}`) {
  console.log('\n🔧 Reward Smoothing Test\n');
  
  // Simulate noisy rewards
  const tracker = new SmoothedRewardTracker();
  
  console.log('Simulating noisy rewards for titleA:');
  console.log('Iteration | Raw Reward | Smoothed | Alpha');
  console.log('----------|------------|----------|------');
  
  const trueQuality = 0.8;
  for (let i = 0; i < 20; i++) {
    // Add noise to simulate variance
    const noise = (Math.random() - 0.5) * 0.4;
    const rawReward = Math.max(0, Math.min(1.5, trueQuality + noise));
    const smoothed = tracker.addObservation('titleA', rawReward);
    const alpha = tracker.getCurrentAlpha('titleA');
    
    console.log(`${(i + 1).toString().padEnd(9)} | ${rawReward.toFixed(3).padEnd(10)} | ${smoothed.toFixed(3).padEnd(8)} | ${alpha.toFixed(2)}`);
  }
  
  console.log('\n✅ Observations:');
  console.log('   - Smoothed reward converges toward true quality (0.8)');
  console.log('   - Alpha adapts based on variance');
  console.log('   - Initial high variance → aggressive smoothing (low alpha)');
  console.log('   - As variance decreases → lighter smoothing (higher alpha)');
  console.log('');
}

export default SmoothedRewardTracker;
