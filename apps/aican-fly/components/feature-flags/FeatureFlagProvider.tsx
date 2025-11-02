'use client';

import React, { createContext, useContext, useEffect, useState } from 'react';
import { FeatureFlagManager, UserContext, FeatureFlagEvaluation } from '../../lib/feature-flags/feature-flag-manager';

interface FeatureFlagContextType {
  evaluateFlag: (flagKey: string, defaultValue?: any) => Promise<FeatureFlagEvaluation>;
  isEnabled: (flagKey: string, defaultValue?: boolean) => boolean;
  getVariant: (flagKey: string) => string | undefined;
  getConfigValue: (flagKey: string) => any;
  userContext: UserContext | null;
  setUserContext: (context: UserContext) => void;
  refresh: () => void;
  evaluations: Record<string, FeatureFlagEvaluation>;
}

const FeatureFlagContext = createContext<FeatureFlagContextType | undefined>(undefined);

interface FeatureFlagProviderProps {
  children: React.ReactNode;
  initialUserContext?: UserContext;
  preloadFlags?: string[];
}

export const FeatureFlagProvider: React.FC<FeatureFlagProviderProps> = ({
  children,
  initialUserContext,
  preloadFlags = []
}) => {
  const [userContext, setUserContext] = useState<UserContext | null>(
    initialUserContext || {
      id: 'anonymous',
      custom_attributes: {}
    }
  );
  
  const [evaluations, setEvaluations] = useState<Record<string, FeatureFlagEvaluation>>({});
  const [flagManager] = useState(() => FeatureFlagManager.getInstance());

  // Preload specified flags
  useEffect(() => {
    if (userContext && preloadFlags.length > 0) {
      preloadFlags.forEach(async (flagKey) => {
        try {
          const evaluation = await flagManager.evaluateFlag(flagKey, userContext);
          setEvaluations(prev => ({
            ...prev,
            [flagKey]: evaluation
          }));
        } catch (error) {
          console.warn(`Failed to preload flag ${flagKey}:`, error);
        }
      });
    }
  }, [userContext, preloadFlags, flagManager]);

  const evaluateFlag = async (flagKey: string, defaultValue: any = false): Promise<FeatureFlagEvaluation> => {
    if (!userContext) {
      return {
        flag_key: flagKey,
        enabled: defaultValue,
        reason: 'fallback',
        timestamp: new Date().toISOString(),
        user_context: { id: 'anonymous' }
      };
    }

    try {
      const evaluation = await flagManager.evaluateFlag(flagKey, userContext, defaultValue);
      
      // Cache the evaluation
      setEvaluations(prev => ({
        ...prev,
        [flagKey]: evaluation
      }));
      
      return evaluation;
    } catch (error) {
      console.error(`Failed to evaluate flag ${flagKey}:`, error);
      return {
        flag_key: flagKey,
        enabled: defaultValue,
        reason: 'fallback',
        timestamp: new Date().toISOString(),
        user_context: userContext
      };
    }
  };

  const isEnabled = (flagKey: string, defaultValue: boolean = false): boolean => {
    const cached = evaluations[flagKey];
    if (cached) {
      return cached.enabled;
    }

    // If not cached, trigger async evaluation but return default for now
    if (userContext) {
      evaluateFlag(flagKey, defaultValue);
    }
    
    return defaultValue;
  };

  const getVariant = (flagKey: string): string | undefined => {
    const cached = evaluations[flagKey];
    return cached?.variant;
  };

  const getConfigValue = (flagKey: string): any => {
    const cached = evaluations[flagKey];
    return cached?.configuration_value;
  };

  const refresh = () => {
    // Clear cached evaluations to force re-evaluation
    setEvaluations({});
    
    // Re-evaluate preloaded flags
    if (userContext && preloadFlags.length > 0) {
      preloadFlags.forEach(async (flagKey) => {
        await evaluateFlag(flagKey);
      });
    }
  };

  const contextValue: FeatureFlagContextType = {
    evaluateFlag,
    isEnabled,
    getVariant,
    getConfigValue,
    userContext,
    setUserContext,
    refresh,
    evaluations
  };

  return (
    <FeatureFlagContext.Provider value={contextValue}>
      {children}
    </FeatureFlagContext.Provider>
  );
};

export const useFeatureFlagContext = (): FeatureFlagContextType => {
  const context = useContext(FeatureFlagContext);
  if (context === undefined) {
    throw new Error('useFeatureFlagContext must be used within a FeatureFlagProvider');
  }
  return context;
};

// HOC for wrapping components with feature flag logic
export const withFeatureFlag = <P extends object>(
  flagKey: string,
  fallbackComponent?: React.ComponentType<P>
) => {
  return (WrappedComponent: React.ComponentType<P>) => {
    const FeatureFlaggedComponent: React.FC<P> = (props) => {
      const { isEnabled } = useFeatureFlagContext();
      
      if (!isEnabled(flagKey)) {
        const FallbackComponent = fallbackComponent;
        return FallbackComponent ? <FallbackComponent {...props} /> : null;
      }
      
      return <WrappedComponent {...props} />;
    };
    
    FeatureFlaggedComponent.displayName = `withFeatureFlag(${WrappedComponent.displayName || WrappedComponent.name})`;
    
    return FeatureFlaggedComponent;
  };
};

// Hook for simplified feature flag usage
export const useFeatureFlag = (flagKey: string, defaultValue?: any) => {
  const { evaluateFlag, isEnabled, getVariant, getConfigValue, evaluations } = useFeatureFlagContext();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const evaluation = evaluations[flagKey];

  useEffect(() => {
    if (!evaluation) {
      setLoading(true);
      setError(null);
      
      evaluateFlag(flagKey, defaultValue)
        .catch((err) => {
          setError(err instanceof Error ? err.message : 'Failed to evaluate flag');
        })
        .finally(() => {
          setLoading(false);
        });
    }
  }, [flagKey, defaultValue, evaluation, evaluateFlag]);

  return {
    enabled: isEnabled(flagKey, defaultValue),
    variant: getVariant(flagKey),
    configValue: getConfigValue(flagKey),
    loading,
    error,
    evaluation
  };
};

// Component for conditional rendering based on feature flags
export const FeatureFlag: React.FC<{
  flag: string;
  fallback?: React.ReactNode;
  variant?: string;
  children: React.ReactNode;
}> = ({ flag, fallback = null, variant, children }) => {
  const { enabled, variant: currentVariant } = useFeatureFlag(flag);

  if (!enabled) {
    return <>{fallback}</>;
  }

  if (variant && currentVariant !== variant) {
    return <>{fallback}</>;
  }

  return <>{children}</>;
};

// Debug component for development
export const FeatureFlagDebugPanel: React.FC = () => {
  const { evaluations, userContext, refresh } = useFeatureFlagContext();

  if (process.env.NODE_ENV === 'production') {
    return null;
  }

  return (
    <div className="fixed top-4 right-4 bg-black bg-opacity-90 text-white p-4 rounded-lg max-w-sm z-50">
      <div className="flex justify-between items-center mb-2">
        <h3 className="text-sm font-bold">Feature Flags Debug</h3>
        <button
          onClick={refresh}
          className="text-xs bg-blue-600 px-2 py-1 rounded hover:bg-blue-700"
        >
          🔄 Refresh
        </button>
      </div>
      
      <div className="text-xs mb-2 text-gray-300">
        User: {userContext?.id || 'anonymous'}
      </div>
      
      <div className="space-y-1 text-xs max-h-40 overflow-y-auto">
        {Object.entries(evaluations).map(([key, evaluation]) => (
          <div key={key} className="flex justify-between items-center">
            <span className="truncate mr-2" title={key}>{key}:</span>
            <div className="flex items-center space-x-1">
              <span className={evaluation.enabled ? 'text-green-400' : 'text-red-400'}>
                {evaluation.enabled ? '✅' : '❌'}
              </span>
              {evaluation.variant && (
                <span className="text-yellow-400 text-xs">({evaluation.variant})</span>
              )}
              <span className="text-gray-400 text-xs" title={evaluation.reason}>
                {evaluation.reason[0].toUpperCase()}
              </span>
            </div>
          </div>
        ))}
      </div>
      
      {Object.keys(evaluations).length === 0 && (
        <div className="text-xs text-gray-400">No flags evaluated yet</div>
      )}
    </div>
  );
};

export default FeatureFlagProvider;