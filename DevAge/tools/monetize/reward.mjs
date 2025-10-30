/**
 * Composite pLTV Reward Function
 * Per CG directive: cg-reward-unify-20251029-B
 * 
 * Weights:
 * - watch_norm: 0.45 (watch-time normalized by video length)
 * - retention: 0.25 (avg view duration / video length)
 * - ctr: 0.15 (click-through rate)
 * - sentiment: 0.15 (positive/negative signals)
 * 
 * Demonetization penalty: -1.0 if flagged
 */

export function computeCompositeReward(metrics) {
  const {
    watchTime = 0,      // Total watch-time in seconds
    videoLength = 60,   // Video duration in seconds
    avgViewDuration = 0, // Average watch duration
    impressions = 1,    // Impressions (prevent div by 0)
    clicks = 0,         // Click count
    sentimentScore = 0.5, // 0-1 scale (0.5 = neutral)
    isDemonetized = false
  } = metrics;
  
  // Normalize watch-time by video length (0-1 scale)
  const watch_norm = Math.min(watchTime / (videoLength * impressions), 1.0);
  
  // Retention rate (how much of video was watched on average)
  const retention = Math.min(avgViewDuration / videoLength, 1.0);
  
  // CTR (already 0-1 scale)
  const ctr = clicks / impressions;
  
  // Sentiment (already 0-1 scale, centered at 0.5)
  const sentiment = sentimentScore;
  
  // Composite reward
  const baseReward = 
    watch_norm * 0.45 +
    retention * 0.25 +
    ctr * 0.15 +
    sentiment * 0.15;
  
  // Apply demonetization penalty
  const finalReward = isDemonetized ? -1.0 : baseReward;
  
  return {
    reward: finalReward,
    components: {
      watch_norm,
      retention,
      ctr,
      sentiment,
      isDemonetized
    },
    weights: {
      watch_norm: 0.45,
      retention: 0.25,
      ctr: 0.15,
      sentiment: 0.15
    }
  };
}

/**
 * Simple fallback reward (current SHIPPED version)
 * Use when insufficient data for composite calculation
 */
export function computeSimpleReward(metrics) {
  const { ctr = 0, watchTime = 0 } = metrics;
  return (ctr * 0.6) + ((watchTime / 100) * 0.4);
}

// Feature flag check
export function computeReward(metrics, useComposite = process.env.FF_ENABLE_COMPOSITE_REWARD === 'true') {
  return useComposite 
    ? computeCompositeReward(metrics)
    : { reward: computeSimpleReward(metrics), components: null, weights: null };
}
