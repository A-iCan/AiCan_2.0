/**
 * Composite Reward Function
 * Normalizes metrics vs rolling baselines and weights for pLTV optimization
 * 
 * Weights are calibrated for YouTube monetization:
 * - Watch time (45%): Primary driver of ad revenue
 * - Retention (25%): Indicates content quality and repeat viewing
 * - CTR (15%): Thumbnail/title effectiveness
 * - Sentiment (15%): Long-term brand health
 * - Demonetization risk: Hard penalty
 */

/**
 * Calculate composite reward score
 * @param {Object} metrics - Normalized metrics (0-1 scale)
 * @param {number} metrics.watch_norm - Watch time normalized vs baseline
 * @param {number} metrics.retention_norm - Retention rate normalized vs baseline
 * @param {number} metrics.ctr_norm - Click-through rate normalized vs baseline
 * @param {number} metrics.sentiment_norm - Sentiment score normalized vs baseline
 * @param {boolean} metrics.demonetization_risk - Whether content has demonetization risk
 * @returns {number} Composite reward score (0-1, or negative with penalty)
 */
export function rewardComposite({
  watch_norm,
  retention_norm,
  ctr_norm,
  sentiment_norm,
  demonetization_risk = false
}) {
  // Weights calibrated for pLTV orientation
  const w1 = 0.45; // watch time
  const w2 = 0.25; // retention
  const w3 = 0.15; // CTR
  const w4 = 0.15; // sentiment
  const w5 = 1.0;  // demonetization penalty weight

  // Calculate weighted score
  const baseScore = 
    (w1 * watch_norm) +
    (w2 * retention_norm) +
    (w3 * ctr_norm) +
    (w4 * sentiment_norm);

  // Apply demonetization penalty
  const penalty = demonetization_risk ? w5 : 0;

  // Ensure non-negative reward
  return Math.max(0, baseScore - penalty);
}

/**
 * Normalize a metric value against a rolling baseline
 * @param {number} value - Current metric value
 * @param {number} baseline - Baseline value for comparison
 * @param {number} max - Maximum expected value (for capping)
 * @returns {number} Normalized value (0-1)
 */
export function normalize(value, baseline, max = null) {
  if (baseline === 0) return 0;
  
  const ratio = value / baseline;
  
  if (max !== null) {
    // Cap at max to prevent outliers from skewing
    return Math.min(ratio, max);
  }
  
  return ratio;
}

/**
 * Calculate rolling baseline from historical data
 * @param {Array<number>} values - Historical metric values
 * @param {number} window - Number of recent values to consider
 * @returns {number} Baseline value (mean of window)
 */
export function calculateBaseline(values, window = 30) {
  if (!values || values.length === 0) return 0;
  
  const recentValues = values.slice(-window);
  const sum = recentValues.reduce((acc, val) => acc + val, 0);
  
  return sum / recentValues.length;
}

/**
 * Detect demonetization risk based on content analysis
 * @param {Object} content - Content metadata
 * @returns {boolean} Whether content has demonetization risk
 */
export function assessDemonetizationRisk(content) {
  // Placeholder implementation - would integrate with YouTube API
  // or content moderation service in production
  
  const riskIndicators = [
    content.hasExplicitLanguage,
    content.hasCopyrightIssues,
    content.violatesGuidelines,
    content.flaggedByReviewers
  ];
  
  return riskIndicators.some(indicator => indicator === true);
}

/**
 * Example usage and testing
 */
if (import.meta.url === `file://${process.argv[1]}`) {
  // Test case: Good performing variant
  const rewardGood = rewardComposite({
    watch_norm: 1.2,    // 20% above baseline
    retention_norm: 1.1, // 10% above baseline
    ctr_norm: 1.15,     // 15% above baseline
    sentiment_norm: 1.0, // At baseline
    demonetization_risk: false
  });
  
  console.log('Good variant reward:', rewardGood.toFixed(3));
  
  // Test case: Poor performing variant
  const rewardPoor = rewardComposite({
    watch_norm: 0.8,
    retention_norm: 0.9,
    ctr_norm: 0.85,
    sentiment_norm: 0.9,
    demonetization_risk: false
  });
  
  console.log('Poor variant reward:', rewardPoor.toFixed(3));
  
  // Test case: With demonetization risk
  const rewardRisk = rewardComposite({
    watch_norm: 1.3,
    retention_norm: 1.2,
    ctr_norm: 1.25,
    sentiment_norm: 1.1,
    demonetization_risk: true
  });
  
  console.log('High risk variant reward:', rewardRisk.toFixed(3));
}
