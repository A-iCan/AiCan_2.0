/**
 * User model with Monetization Tier fields
 * Part of H1/E1 Auth/Billing scaffolding
 */

export type MonetizationTier = "free" | "creator" | "pro" | "enterprise";

export interface User {
  id: string;
  email: string;
  name?: string;
  tier: MonetizationTier;
  premium_event_quota: number;
  premium_events_used: number;
  created_at: string;
  updated_at: string;
}

export const TIER_LIMITS: Record<MonetizationTier, { premium_quota: number }> = {
  free: { premium_quota: 0 },
  creator: { premium_quota: 50 },
  pro: { premium_quota: 500 },
  enterprise: { premium_quota: -1 }, // unlimited
};

export function canUsePremiumFeature(user: User): boolean {
  if (user.tier === "enterprise") return true;
  if (user.tier === "free") return false;
  return user.premium_events_used < user.premium_event_quota;
}

export function getRemainingQuota(user: User): number {
  if (user.tier === "enterprise") return -1; // unlimited
  return Math.max(0, user.premium_event_quota - user.premium_events_used);
}

