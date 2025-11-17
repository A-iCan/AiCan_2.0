'use client';

/**
 * Auth Context Provider for AiCan Studio (H1/E1 Integration)
 *
 * Provides authentication state and monetization tier management using Clerk.
 * 
 * Related: Issue #216 (Team Bus), H1/E1 Experiment
 * Priority: P1 (Auth/Billing Scaffold)
 */

import React, { createContext, useContext } from 'react';
import { useUser, useAuth as useClerkAuth } from '@clerk/nextjs';
import type { User, AuthContextValue, UserTier } from '../../types/auth';

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

/**
 * Auth Provider Component
 * 
 * Integrates with Clerk for authentication and maps Clerk user to internal User type.
 */
export function AuthProvider({ children }: { children: React.ReactNode }) {
  const { user: clerkUser, isLoaded: userLoaded } = useUser();
  const { signOut: clerkSignOut } = useClerkAuth();

  // Map Clerk user to internal User type
  const user: User | null = clerkUser ? {
    id: clerkUser.id,
    email: clerkUser.primaryEmailAddress?.emailAddress || '',
    name: clerkUser.fullName || undefined,
    tier: (clerkUser.publicMetadata?.tier as UserTier) || 'free',
    eventQuota: (clerkUser.publicMetadata?.eventQuota as number) || 10,
    eventsUsed: (clerkUser.publicMetadata?.eventsUsed as number) || 0,
    subscriptionStatus: (clerkUser.publicMetadata?.subscriptionStatus as 'active' | 'trialing' | 'past_due' | 'canceled') || undefined,
    trialEndsAt: clerkUser.publicMetadata?.trialEndsAt ? new Date(clerkUser.publicMetadata.trialEndsAt as string) : undefined,
  } : null;

  const signIn = async () => {
    // Clerk handles sign-in via their UI components
    // Redirect to sign-in page or use Clerk's SignIn component
    window.location.href = '/sign-in';
  };

  const signOut = async () => {
    await clerkSignOut();
  };

  const hasAccess = (feature: string): boolean => {
    if (!user) return false;

    // Feature gating based on tier
    // Reference: monetization/PRICING_TIERS.yaml for feature mappings
    const tierFeatures: Record<UserTier, string[]> = {
      free: ['basic_story_generation'],
      creator: ['basic_story_generation', 'video_optimization', 'thumbnail_generation'],
      pro: ['basic_story_generation', 'video_optimization', 'thumbnail_generation', 'team_collaboration', 'analytics'],
    };

    return tierFeatures[user.tier]?.includes(feature) || false;
  };

  const hasQuota = (): boolean => {
    if (!user) return false;
    return user.eventsUsed < user.eventQuota;
  };

  const value: AuthContextValue = {
    user,
    isLoading: !userLoaded,
    signIn,
    signOut,
    hasAccess,
    hasQuota,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

/**
 * Hook to access auth context
 */
export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
