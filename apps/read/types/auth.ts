/**
 * Auth & Monetization Types for AiCan Studio (H1/E1 Experiment)
 *
 * Defines user authentication state and monetization tier structure
 * for the MVPP (Minimum Viable Paid Product) experiment.
 *
 * Related: Issue #216 (Team Bus), monetization/PRICING_TIERS.yaml
 * Priority: P1 (Auth/Billing Scaffold)
 */

/**
 * Monetization tiers aligned with PRICING_TIERS.yaml
 */
export type UserTier = 'free' | 'creator' | 'pro';

/**
 * User monetization state
 * Tracks authentication status and subscription tier
 */
export interface User {
  /** Unique user identifier */
  id: string;

  /** Email address */
  email: string;

  /** Display name */
  name?: string;

  /** Current subscription tier */
  tier: UserTier;

  /** Event quota for current billing period */
  eventQuota: number;

  /** Events used in current period */
  eventsUsed: number;

  /** Subscription status */
  subscriptionStatus?: 'active' | 'trialing' | 'past_due' | 'canceled';

  /** Trial end date (if applicable) */
  trialEndsAt?: Date;
}

/**
 * Tier configuration from PRICING_TIERS.yaml
 */
export interface TierConfig {
  sku: string;
  name: string;
  monthly_price_usd: number;
  annual_price_usd: number;
  features: {
    agents_count?: number;
    videos_per_month_quota?: number;
    api_calls_limit?: number;
    priority?: string;
  };
}

/**
 * Auth context value
 */
export interface AuthContextValue {
  /** Current authenticated user */
  user: User | null;

  /** Loading state */
  isLoading: boolean;

  /** Sign in handler */
  signIn: () => Promise<void>;

  /** Sign out handler */
  signOut: () => Promise<void>;

  /** Check if user has access to feature */
  hasAccess: (feature: string) => boolean;

  /** Check if quota is available */
  hasQuota: () => boolean;
}
