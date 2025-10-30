/**
 * H21: Feature Flag System for MAB Rollout Control
 * 
 * Lightweight feature flag system for YouTube MVP
 * Enables safe rollout with instant rollback capability
 * 
 * Scientific Method: Iteration 4
 * Correlation: cu1-feature-flags-h21-20251029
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
}

export interface FeatureFlagConfig {
  flags: FeatureFlags;
  environment: 'development' | 'staging' | 'production';
  lastUpdated: string;
  version: string;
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
  enable_enhanced_canary: true
};

// Alpha flags (gradual rollout)
const ALPHA_FLAGS: FeatureFlags = {
  ...DEFAULT_FLAGS,
  enable_youtube_upload: true,
  enable_mab_titles: true, // Start with titles only
  enable_mab_thumbnails: false, // Wait for n≥100
  enable_auto_publish: false // Manual approval for alpha
};

// Production flags (full feature set)
const PRODUCTION_FLAGS: FeatureFlags = {
  ...ALPHA_FLAGS,
  enable_mab_thumbnails: true,
  enable_auto_publish: true
};

/**
 * Feature Flag Manager
 */
export class FeatureFlagManager {
  private flags: FeatureFlags;
  private environment: string;
  
  constructor(environment?: string) {
    this.environment = environment || process.env.NODE_ENV || 'development';
    
    // Load flags based on environment
    this.flags = this.loadFlags();
    
    // Allow environment variable overrides
    this.applyEnvOverrides();
  }
  
  private loadFlags(): FeatureFlags {
    const env = this.environment;
    
    if (env === 'production') {
      return { ...PRODUCTION_FLAGS };
    } else if (env === 'staging' || env === 'alpha') {
      return { ...ALPHA_FLAGS };
    } else {
      return { ...DEFAULT_FLAGS };
    }
  }
  
  private applyEnvOverrides(): void {
    // Allow individual flag overrides via env vars
    // Format: FF_ENABLE_YOUTUBE_UPLOAD=true
    const envPrefix = 'FF_';
    
    Object.keys(this.flags).forEach(key => {
      const envKey = `${envPrefix}${key.toUpperCase()}`;
      const envValue = process.env[envKey];
      
      if (envValue !== undefined) {
        this.flags[key as keyof FeatureFlags] = envValue === 'true';
      }
    });
  }
  
  /**
   * Check if a feature is enabled
   */
  isEnabled(feature: keyof FeatureFlags): boolean {
    return this.flags[feature] ?? false;
  }
  
  /**
   * Get all flags (read-only)
   */
  getFlags(): Readonly<FeatureFlags> {
    return { ...this.flags };
  }
  
  /**
   * Get configuration summary
   */
  getConfig(): FeatureFlagConfig {
    return {
      flags: this.getFlags() as FeatureFlags,
      environment: this.environment as any,
      lastUpdated: new Date().toISOString(),
      version: '1.0.0'
    };
  }
  
  /**
   * Export flags for logging
   */
  toJSON(): Record<string, any> {
    return {
      environment: this.environment,
      flags: this.flags,
      timestamp: new Date().toISOString()
    };
  }
}

// Singleton instance
let _instance: FeatureFlagManager | null = null;

/**
 * Get feature flag manager instance
 */
export function getFeatureFlags(): FeatureFlagManager {
  if (!_instance) {
    _instance = new FeatureFlagManager();
  }
  return _instance;
}

/**
 * Check if feature is enabled (convenience)
 */
export function isFeatureEnabled(feature: keyof FeatureFlags): boolean {
  return getFeatureFlags().isEnabled(feature);
}

/**
 * Alpha rollout helper
 */
export function isAlphaReady(): boolean {
  const ff = getFeatureFlags();
  return (
    ff.isEnabled('enable_youtube_upload') &&
    ff.isEnabled('enable_mab_titles') &&
    ff.isEnabled('enable_sentiment_guardrails') &&
    ff.isEnabled('enable_p0_gates')
  );
}

/**
 * Production readiness check
 */
export function isProductionReady(): boolean {
  const ff = getFeatureFlags();
  return (
    isAlphaReady() &&
    ff.isEnabled('enable_mab_thumbnails') &&
    ff.isEnabled('enable_auto_publish')
  );
}

// Export preset configurations
export const PRESETS = {
  development: DEFAULT_FLAGS,
  alpha: ALPHA_FLAGS,
  production: PRODUCTION_FLAGS
};

