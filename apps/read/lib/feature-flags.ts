/**
 * H21: Feature Flag System for MAB Rollout Control
 * Extended with H1/H2/H3 monetization experiment flags
 *
 * NOTE: Deterministic evaluator only. For production consider a remote flag service.
 */

export interface FeatureFlags {
  // YouTube MVP Features
  enable_youtube_upload: boolean;
  enable_mab_titles: boolean;
  enable_mab_thumbnails: boolean;
  enable_auto_publish: boolean;

  // Render Service Features
  enable_cloud_run_render: boolean;
  enable_two_pass_ffmpeg: boolean;
  enable_parallel_segment_render: boolean;

  // Monitoring & Telemetry
  enable_detailed_logging: boolean;
  enable_bandit_decision_logging: boolean;
  enable_performance_tracking: boolean;

  // Safety & Rollback
  enable_sentiment_guardrails: boolean;
  enable_p0_gates: boolean;
  enable_enhanced_canary: boolean;

  // --- Monetization experiments (H1, H2, H3) ---
  // H1: Pricing Compare Table
  enable_pricing_compare_table: boolean; // global toggle
  pricing_compare_table_variant: 'control' | 'three_column' | string; // variant key
  pricing_compare_table_rollout_pct: number; // 0-100

  // H2: First-session Annual Discount
  enable_first_session_annual_discount: boolean; // toggle
  first_session_annual_discount_pct: number; // e.g. 40
  first_session_annual_discount_rollout_pct: number; // 0-100

  // H3: Pause-at-Cancel
  enable_pause_at_cancel: boolean; // toggle
  pause_at_cancel_rollout_pct: number; // 0-100
}

export interface FeatureFlagConfig {
  flags: FeatureFlags;
  environment?: 'development' | 'staging' | 'production';
  lastUpdated?: string;
  version?: string;
  name?: string;
}

// Default flags (conservative - safety first)
const DEFAULT_FLAGS: FeatureFlags = {
  enable_youtube_upload: false,
  enable_mab_titles: false,
  enable_mab_thumbnails: false,
  enable_auto_publish: false,

  enable_cloud_run_render: true,
  enable_two_pass_ffmpeg: true,
  enable_parallel_segment_render: true,

  enable_detailed_logging: true,
  enable_bandit_decision_logging: true,
  enable_performance_tracking: true,

  enable_sentiment_guardrails: true,
  enable_p0_gates: true,
  enable_enhanced_canary: true,

  // Monetization experiments defaults: off, 0% rollout
  enable_pricing_compare_table: false,
  pricing_compare_table_variant: 'control',
  pricing_compare_table_rollout_pct: 0,

  enable_first_session_annual_discount: false,
  first_session_annual_discount_pct: 40,
  first_session_annual_discount_rollout_pct: 0,

  enable_pause_at_cancel: false,
  pause_at_cancel_rollout_pct: 0,
};

// Example alpha flags
const ALPHA_FLAGS: FeatureFlags = {
  ...DEFAULT_FLAGS,
  // For staging you can set:
  // enable_mab_titles: true,
  // enable_pricing_compare_table: true,
  // pricing_compare_table_rollout_pct: 10,
};

export { DEFAULT_FLAGS, ALPHA_FLAGS };

/**
 * Deterministic rollout helpers
 * - deterministicBucket can be exported for unit testing.
 */
export function deterministicBucket(id: string | number): number {
  const s = String(id);
  let h = 2166136261 >>> 0;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h % 100; // 0-99
}

export function isInRollout(rolloutPct: number, identifier?: string | number): boolean {
  if (!rolloutPct || rolloutPct <= 0) return false;
  if (rolloutPct >= 100) return true;

  const bucket = identifier !== undefined && identifier !== null
    ? deterministicBucket(identifier)
    : Math.floor(Math.random() * 100);

  return bucket < rolloutPct;
}

/**
 * Evaluate monetization-related flags for a user/session.
 * Returns stable booleans and variant keys where applicable.
 */
export function evaluateMonetizationFlags(flags: FeatureFlags, userId?: string | number) {
  return {
    pricingCompareEnabled: flags.enable_pricing_compare_table && isInRollout(flags.pricing_compare_table_rollout_pct, userId),
    pricingCompareVariant: flags.pricing_compare_table_variant,
    firstSessionDiscountEnabled: flags.enable_first_session_annual_discount && isInRollout(flags.first_session_annual_discount_rollout_pct, userId),
    firstSessionDiscountPct: flags.first_session_annual_discount_pct,
    pauseAtCancelEnabled: flags.enable_pause_at_cancel && isInRollout(flags.pause_at_cancel_rollout_pct, userId),
  };
}
