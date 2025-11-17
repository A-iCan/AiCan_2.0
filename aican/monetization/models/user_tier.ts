// feat(DevApp/P1): User model for monetization tiers
export type UserTier = 'FREE' | 'CREATOR' | 'PRO' | 'ENTERPRISE';

export interface MonetizationUser {
  id: string;
  email: string;
  tier: UserTier;
  premium_event_quota: number; // For metered services
  is_active: boolean;
}

export const FREE_USER: MonetizationUser = {
  id: 'guest',
  email: 'guest@aican.dev',
  tier: 'FREE',
  premium_event_quota: 5,
  is_active: false
};
