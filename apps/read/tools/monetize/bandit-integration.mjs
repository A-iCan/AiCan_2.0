/**
 * Bandit Integration Example
 * Shows how to integrate existing mb-bandit.mjs with telemetry and composite reward
 * 
 * This example demonstrates metadata-only MAB (titles/thumbnails) to avoid re-renders
 */

import { pick, reward } from './mb-bandit.mjs';
import { rewardComposite, normalize, calculateBaseline } from './reward.mjs';
import { getEmitter } from '../../packages/telemetry/emitter.mjs';

/**
 * Select a title variant using epsilon-greedy bandit
 * @param {Array<string>} titleCandidates - Array of title variants
 * @param {Object} context - Context for telemetry
 * @returns {string} Selected title
 */
export async function selectTitle(titleCandidates, context = {}) {
  const epsilon = 0.1; // 10% exploration rate
  const chosenTitle = pick(titleCandidates, epsilon);
  
  // Emit impression event
  const telemetry = getEmitter();
  await telemetry.impression({
    videoId: context.videoId,
    experiment_id: 'title-mab-001',
    variant_id: chosenTitle,
    context: {
      geo: context.geo || 'unknown',
      device: context.device || 'unknown',
      lang: context.lang || 'en'
    },
    correlation_id: context.correlation_id
  });
  
  return chosenTitle;
}

/**
 * Select a thumbnail variant using epsilon-greedy bandit
 * @param {Array<string>} thumbnailCandidates - Array of thumbnail variants
 * @param {Object} context - Context for telemetry
 * @returns {string} Selected thumbnail
 */
export async function selectThumbnail(thumbnailCandidates, context = {}) {
  const epsilon = 0.1; // 10% exploration rate
  const chosenThumbnail = pick(thumbnailCandidates, epsilon);
  
  // Emit impression event
  const telemetry = getEmitter();
  await telemetry.impression({
    videoId: context.videoId,
    experiment_id: 'thumbnail-mab-001',
    variant_id: chosenThumbnail,
    context: {
      geo: context.geo || 'unknown',
      device: context.device || 'unknown',
      lang: context.lang || 'en'
    },
    correlation_id: context.correlation_id
  });
  
  return chosenThumbnail;
}

/**
 * Update reward based on metrics snapshot
 * @param {string} variant - Variant ID that was selected
 * @param {Object} metrics - Raw metrics from YouTube Analytics
 * @param {Object} baselines - Historical baselines for normalization
 */
export async function updateReward(variant, metrics, baselines) {
  // Normalize metrics against baselines
  const watch_norm = normalize(
    metrics.watch_time_s,
    baselines.watch_time_s || metrics.watch_time_s,
    2.0 // Cap at 2x baseline
  );
  
  const retention_norm = normalize(
    metrics.retention_rate,
    baselines.retention_rate || metrics.retention_rate,
    2.0
  );
  
  const ctr_norm = normalize(
    metrics.ctr,
    baselines.ctr || metrics.ctr,
    2.0
  );
  
  const sentiment_norm = normalize(
    metrics.sentiment_score || 0.5,
    baselines.sentiment_score || 0.5,
    2.0
  );
  
  // Calculate composite reward
  const compositeReward = rewardComposite({
    watch_norm,
    retention_norm,
    ctr_norm,
    sentiment_norm,
    demonetization_risk: metrics.demonetization_risk || false
  });
  
  // Update bandit state
  reward(variant, compositeReward);
  
  // Emit engagement event for tracking
  const telemetry = getEmitter();
  await telemetry.engagement({
    videoId: metrics.videoId,
    event_type: 'watch_end',
    payload: {
      watch_time_s: metrics.watch_time_s,
      completion_rate: metrics.retention_rate,
      composite_reward: compositeReward
    },
    correlation_id: metrics.correlation_id
  });
  
  return compositeReward;
}

/**
 * Example: Complete workflow for YouTube uploader
 */
export async function uploadWithMab(videoData, analyticsHistory = []) {
  // 1. Generate title variants
  const titleCandidates = [
    `${videoData.baseTitle}`,
    `${videoData.baseTitle} - ${videoData.hook}`,
    `${videoData.hook}: ${videoData.baseTitle}`
  ];
  
  // 2. Select title using bandit
  const selectedTitle = await selectTitle(titleCandidates, {
    videoId: videoData.videoId,
    geo: 'US',
    device: 'web',
    lang: 'en',
    correlation_id: `upload-${Date.now()}`
  });
  
  // 3. Upload with selected title
  console.log(`[MAB] Selected title: "${selectedTitle}"`);
  
  // 4. After some time (hours/days), collect metrics and update reward
  // This would be called by a separate job that polls YouTube Analytics API
  
  return {
    videoId: videoData.videoId,
    title: selectedTitle,
    experiment_id: 'title-mab-001',
    variant_id: selectedTitle
  };
}

/**
 * Example: Metrics callback (called periodically)
 */
export async function metricsCallback(videoId, variant) {
  // Fetch metrics from YouTube Analytics API
  const metrics = await fetchYouTubeMetrics(videoId);
  
  // Fetch baselines from historical data
  const baselines = await fetchBaselines();
  
  // Update reward
  const reward = await updateReward(variant, metrics, baselines);
  
  console.log(`[MAB] Updated reward for ${variant}: ${reward.toFixed(3)}`);
  
  return reward;
}

/**
 * Placeholder: Fetch YouTube metrics
 */
async function fetchYouTubeMetrics(videoId) {
  // TODO: Integrate with YouTube Analytics API
  return {
    videoId,
    watch_time_s: 45.2,
    retention_rate: 0.72,
    ctr: 0.08,
    sentiment_score: 0.65,
    demonetization_risk: false
  };
}

/**
 * Placeholder: Fetch historical baselines
 */
async function fetchBaselines() {
  // TODO: Calculate from stored historical data
  return {
    watch_time_s: 42.0,
    retention_rate: 0.68,
    ctr: 0.075,
    sentiment_score: 0.6
  };
}

// CLI test
if (import.meta.url === `file://${process.argv[1]}`) {
  const testVideo = {
    videoId: 'test123',
    baseTitle: 'Amazing AI Storybook',
    hook: 'You Won\'t Believe This'
  };
  
  uploadWithMab(testVideo).then(result => {
    console.log('Upload result:', result);
  });
}
