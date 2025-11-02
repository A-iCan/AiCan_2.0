/**
 * React Hooks for Feature Flags
 * Following Microsoft DevOps patterns for client-side feature flag consumption
 */

'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { FeatureFlagManager, FeatureFlagEvaluation, UserContext, FeatureFlag } from './feature-flag-manager';

// Feature flag context hook
export const useFeatureFlag = (
  flagKey: string,
  userContext: UserContext,
  defaultValue: any = false
) => {
  const [evaluation, setEvaluation] = useState<FeatureFlagEvaluation | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const evaluateFlag = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      
      const manager = FeatureFlagManager.getInstance();
      const result = await manager.evaluateFlag(flagKey, userContext, defaultValue);
      
      setEvaluation(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to evaluate feature flag');
      setEvaluation({
        flag_key: flagKey,
        enabled: defaultValue,
        reason: 'fallback',
        timestamp: new Date().toISOString(),
        user_context: userContext
      });
    } finally {
      setLoading(false);
    }
  }, [flagKey, userContext, defaultValue]);

  useEffect(() => {
    evaluateFlag();
  }, [evaluateFlag]);

  return {
    enabled: evaluation?.enabled ?? defaultValue,
    variant: evaluation?.variant,
    configurationValue: evaluation?.configuration_value,
    reason: evaluation?.reason,
    loading,
    error,
    refetch: evaluateFlag
  };
};

// Multiple feature flags hook
export const useFeatureFlags = (
  flagKeys: string[],
  userContext: UserContext,
  defaultValues: Record<string, any> = {}
) => {
  const [evaluations, setEvaluations] = useState<Record<string, FeatureFlagEvaluation>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const evaluateFlags = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      
      const manager = FeatureFlagManager.getInstance();
      const results: Record<string, FeatureFlagEvaluation> = {};
      
      await Promise.all(
        flagKeys.map(async (flagKey) => {
          const defaultValue = defaultValues[flagKey] ?? false;
          results[flagKey] = await manager.evaluateFlag(flagKey, userContext, defaultValue);
        })
      );
      
      setEvaluations(results);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to evaluate feature flags');
      
      // Create fallback evaluations
      const fallbackEvaluations: Record<string, FeatureFlagEvaluation> = {};
      flagKeys.forEach(flagKey => {
        fallbackEvaluations[flagKey] = {
          flag_key: flagKey,
          enabled: defaultValues[flagKey] ?? false,
          reason: 'fallback',
          timestamp: new Date().toISOString(),
          user_context: userContext
        };
      });
      setEvaluations(fallbackEvaluations);
    } finally {
      setLoading(false);
    }
  }, [flagKeys, userContext, defaultValues]);

  useEffect(() => {
    evaluateFlags();
  }, [evaluateFlags]);

  const getFlag = (flagKey: string) => {
    const evaluation = evaluations[flagKey];
    return {
      enabled: evaluation?.enabled ?? (defaultValues[flagKey] ?? false),
      variant: evaluation?.variant,
      configurationValue: evaluation?.configuration_value,
      reason: evaluation?.reason
    };
  };

  return {
    flags: evaluations,
    getFlag,
    loading,
    error,
    refetch: evaluateFlags
  };
};

// Feature flag management hook (for admin interfaces)
export const useFeatureFlagManagement = () => {
  const [flags, setFlags] = useState<FeatureFlag[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadFlags = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      
      const manager = FeatureFlagManager.getInstance();
      const allFlags = manager.getAllFlags();
      
      setFlags(allFlags);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load feature flags');
    } finally {
      setLoading(false);
    }
  }, []);

  const createFlag = useCallback(async (flagData: Omit<FeatureFlag, 'id' | 'created_at' | 'updated_at'>) => {
    try {
      setError(null);
      
      const manager = FeatureFlagManager.getInstance();
      const newFlag = manager.createFlag(flagData);
      
      setFlags(current => [...current, newFlag]);
      return newFlag;
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to create feature flag';
      setError(errorMessage);
      throw new Error(errorMessage);
    }
  }, []);

  const updateFlag = useCallback(async (flagKey: string, updates: Partial<FeatureFlag>) => {
    try {
      setError(null);
      
      const manager = FeatureFlagManager.getInstance();
      const updatedFlag = manager.updateFlag(flagKey, updates);
      
      if (updatedFlag) {
        setFlags(current => 
          current.map(flag => flag.key === flagKey ? updatedFlag : flag)
        );
      }
      
      return updatedFlag;
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to update feature flag';
      setError(errorMessage);
      throw new Error(errorMessage);
    }
  }, []);

  const deleteFlag = useCallback(async (flagKey: string) => {
    try {
      setError(null);
      
      const manager = FeatureFlagManager.getInstance();
      const success = manager.deleteFlag(flagKey);
      
      if (success) {
        setFlags(current => current.filter(flag => flag.key !== flagKey));
      }
      
      return success;
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to delete feature flag';
      setError(errorMessage);
      throw new Error(errorMessage);
    }
  }, []);

  const toggleFlag = useCallback(async (flagKey: string) => {
    const flag = flags.find(f => f.key === flagKey);
    if (flag) {
      return await updateFlag(flagKey, { enabled: !flag.enabled });
    }
    return null;
  }, [flags, updateFlag]);

  useEffect(() => {
    loadFlags();
  }, [loadFlags]);

  return {
    flags,
    loading,
    error,
    refetch: loadFlags,
    createFlag,
    updateFlag,
    deleteFlag,
    toggleFlag
  };
};

// Feature flag analytics hook
export const useFeatureFlagAnalytics = (flagKey?: string) => {
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      
      const manager = FeatureFlagManager.getInstance();
      
      if (flagKey) {
        const flagAnalytics = manager.getFlagAnalytics(flagKey);
        setAnalytics(flagAnalytics);
      } else {
        // Get analytics for all flags
        const allFlags = manager.getAllFlags();
        const allAnalytics = allFlags.map(flag => ({
          flagKey: flag.key,
          flagName: flag.name,
          ...manager.getFlagAnalytics(flag.key)
        }));
        setAnalytics(allAnalytics);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load analytics');
    } finally {
      setLoading(false);
    }
  }, [flagKey]);

  useEffect(() => {
    loadAnalytics();
    
    // Auto-refresh analytics every 30 seconds
    const interval = setInterval(loadAnalytics, 30000);
    return () => clearInterval(interval);
  }, [loadAnalytics]);

  return {
    analytics,
    loading,
    error,
    refetch: loadAnalytics
  };
};

// Conditional rendering component
export const FeatureGate: React.FC<{
  flagKey: string;
  userContext: UserContext;
  fallback?: React.ReactNode;
  children: React.ReactNode;
  variant?: string;
}> = ({ flagKey, userContext, fallback = null, children, variant }) => {
  const { enabled, variant: currentVariant, loading } = useFeatureFlag(flagKey, userContext);

  if (loading) {
    return <React.Fragment>{fallback}</React.Fragment>;
  }

  if (!enabled) {
    return <React.Fragment>{fallback}</React.Fragment>;
  }

  if (variant && currentVariant !== variant) {
    return <React.Fragment>{fallback}</React.Fragment>;
  }

  return <React.Fragment>{children}</React.Fragment>;
};

// Feature flag debugging component (development only)
export const FeatureFlagDebugger: React.FC<{
  userContext: UserContext;
  flagKeys?: string[];
}> = ({ userContext, flagKeys }) => {
  const allFlags = FeatureFlagManager.getInstance().getAllFlags();
  const relevantFlags = flagKeys ? allFlags.filter(f => flagKeys.includes(f.key)) : allFlags;
  
  const { flags } = useFeatureFlags(
    relevantFlags.map(f => f.key),
    userContext
  );

  if (process.env.NODE_ENV === 'production') {
    return null;
  }

  return (
    <div className="fixed bottom-4 right-4 bg-black bg-opacity-90 text-white p-4 rounded-lg max-w-sm">
      <h3 className="text-sm font-bold mb-2">Feature Flags Debug</h3>
      <div className="space-y-1 text-xs">
        {Object.entries(flags).map(([key, evaluation]) => (
          <div key={key} className="flex justify-between">
            <span className="truncate mr-2">{key}:</span>
            <span className={evaluation.enabled ? 'text-green-400' : 'text-red-400'}>
              {evaluation.enabled ? 'ON' : 'OFF'}
              {evaluation.variant && ` (${evaluation.variant})`}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default {
  useFeatureFlag,
  useFeatureFlags,
  useFeatureFlagManagement,
  useFeatureFlagAnalytics,
  FeatureGate,
  FeatureFlagDebugger
};