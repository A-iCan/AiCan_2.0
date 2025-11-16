'use client';

/**
 * Auth Context Provider for AiCan Studio
 *
 * Provides authentication state and monetization tier management.
 * This is a scaffold for P1 - actual auth provider (Clerk/Supabase) integration pending.
 *
 * Related: Issue #216 (Team Bus), H1/E1 Experiment
 * Priority: P1 (Auth/Billing Scaffold)
 */

import React, { createContext, useContext, useState, useEffect } from 'react';
import type { User, AuthContextValue, UserTier } from '../../types/auth';

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

/**
 * Auth Provider Component
 *
 * TODO (P1): Integrate with chosen auth provider (Clerk recommended)
 * TODO (P1): Connect to backend API for user tier verification
 * TODO (P1): Implement actual sign-in/sign-out flows
 */
export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // TODO (P1): Replace with actual auth provider initialization
    // For now, simulate loading user state from localStorage/session
    const initAuth = async () => {
      try {
        // Stub: Check for existing session
        const storedUser = localStorage.getItem('aican_user');
        if (storedUser) {
          setUser(JSON.parse(storedUser));
        }
      } catch (error) {
        console.error('Auth initialization failed:', error);
      } finally {
        setIsLoading(false);
      }
    };

    initAuth();
  }, []);

  const signIn = async () => {
    // TODO (P1): Implement actual sign-in flow
    // Options: Clerk.signIn(), Supabase.auth.signIn(), etc.
    console.log('Sign in triggered - auth provider integration pending');

    // Stub: Create mock user for development
    const mockUser: User = {
      id: 'dev-user-' + Date.now(),
      email: 'dev@aican.studio',
      name: 'Development User',
      tier: 'free',
      eventQuota: 10,
      eventsUsed: 0,
      subscriptionStatus: 'trialing',
    };

    setUser(mockUser);
    localStorage.setItem('aican_user', JSON.stringify(mockUser));
  };

  const signOut = async () => {
    // TODO (P1): Implement actual sign-out flow
    setUser(null);
    localStorage.removeItem('aican_user');
  };

  const hasAccess = (feature: string): boolean => {
    if (!user) return false;

    // TODO (P1): Implement feature gating based on tier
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
    isLoading,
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
