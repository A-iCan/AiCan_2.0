/**
 * AuthWrapper component for Clerk authentication
 * Part of H1/E1 Auth/Billing scaffolding
 */

"use client";

import { useUser as useClerkUser } from "@clerk/nextjs";
import { useEffect, useState } from "react";
import type { User as AppUser } from "../lib/user";

interface AuthWrapperProps {
  children: React.ReactNode;
  requireAuth?: boolean;
  requiredTier?: "creator" | "pro" | "enterprise";
}

export function AuthWrapper({
  children,
  requireAuth = false,
  requiredTier,
}: AuthWrapperProps) {
  const { user: clerkUser, isLoaded, isSignedIn } = useClerkUser();
  const [appUser, setAppUser] = useState<AppUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isLoaded) return;

    if (!isSignedIn) {
      if (requireAuth) {
        // Redirect to sign-in (implement redirect logic)
        setLoading(false);
        return;
      }
      setAppUser(null);
      setLoading(false);
      return;
    }

    // Fetch user tier from backend API
    // TODO: Replace with actual API call once backend is ready
    const fetchUserTier = async () => {
      try {
        // Stub: Will be replaced with actual API call
        const mockUser: AppUser = {
          id: clerkUser?.id || "",
          email: clerkUser?.primaryEmailAddress?.emailAddress || "",
          name: clerkUser?.fullName || undefined,
          tier: "free", // Default, will be fetched from backend
          premium_event_quota: 0,
          premium_events_used: 0,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        };
        setAppUser(mockUser);
      } catch (error) {
        console.error("Failed to fetch user tier:", error);
        setAppUser(null);
      } finally {
        setLoading(false);
      }
    };

    fetchUserTier();
  }, [isLoaded, isSignedIn, clerkUser, requireAuth]);

  if (loading) {
    return <div>Loading...</div>;
  }

  if (requireAuth && !isSignedIn) {
    return <div>Please sign in to continue.</div>;
  }

  if (requiredTier && appUser && appUser.tier !== requiredTier && appUser.tier !== "enterprise") {
    return (
      <div>
        <p>This feature requires {requiredTier} tier or higher.</p>
        <a href="/pricing">Upgrade your plan</a>
      </div>
    );
  }

  return <>{children}</>;
}

