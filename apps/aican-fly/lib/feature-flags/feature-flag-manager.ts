/**
 * Microsoft-Style Feature Flag Manager
 * Following Azure App Configuration and Microsoft DevOps patterns
 */

// // import luxon temporarily disabled

export interface FeatureFlagRule {
  id: string;
  name: string;
  operator: 'equals' | 'contains' | 'greater_than' | 'less_than' | 'in' | 'not_in';
  attribute: string;
  value: string | number | string[];
}

export interface FeatureFlagFilter {
  name: 'percentage' | 'time_window' | 'targeting' | 'custom';
  parameters: {
    percentage?: number;
    start_time?: string;
    end_time?: string;
    users?: string[];
    groups?: string[];
    [key: string]: any;
  };
}

export interface FeatureFlagCondition {
  client_filters: FeatureFlagFilter[];
}

export interface FeatureFlag {
  id: string;
  key: string;
  name: string;
  description: string;
  enabled: boolean;
  conditions: FeatureFlagCondition[];
  variants?: {
    [key: string]: {
      name: string;
      configuration_value: any;
      status_override?: 'enabled' | 'disabled';
    };
  };
  created_at: string;
  updated_at: string;
  created_by: string;
  tags: string[];
  environment: 'development' | 'staging' | 'production';
}

export interface UserContext {
  id: string;
  email?: string;
  groups?: string[];
  custom_attributes?: Record<string, any>;
  session_id?: string;
  ip_address?: string;
  country?: string;
  browser?: string;
  device_type?: 'mobile' | 'tablet' | 'desktop';
}

export interface FeatureFlagEvaluation {
  flag_key: string;
  enabled: boolean;
  variant?: string;
  configuration_value?: any;
  reason: 'disabled' | 'enabled' | 'targeting' | 'percentage' | 'time_window' | 'fallback';
  timestamp: string;
  user_context: UserContext;
}

export class FeatureFlagManager {
  private static instance: FeatureFlagManager;
  private flags: Map<string, FeatureFlag> = new Map();
  private evaluationHistory: FeatureFlagEvaluation[] = [];
  private fallbackValues: Map<string, any> = new Map();

  private constructor() {
    this.initializeDefaultFlags();
  }

  public static getInstance(): FeatureFlagManager {
    if (!FeatureFlagManager.instance) {
      FeatureFlagManager.instance = new FeatureFlagManager();
    }
    return FeatureFlagManager.instance;
  }

  /**
   * Initialize with Microsoft-style default flags
   */
  private initializeDefaultFlags(): void {
    const defaultFlags: FeatureFlag[] = [
      {
        id: 'advanced_monitoring',
        key: 'advanced_monitoring',
        name: 'Advanced Monitoring Dashboard',
        description: 'Enable advanced monitoring features with real-time analytics',
        enabled: true,
        conditions: [
          {
            client_filters: [
              {
                name: 'percentage',
                parameters: { percentage: 100 }
              }
            ]
          }
        ],
        created_at: DateTime.now().toISO(),
        updated_at: DateTime.now().toISO(),
        created_by: 'system',
        tags: ['monitoring', 'dashboard', 'analytics'],
        environment: 'development'
      },
      {
        id: 'automated_rollback',
        key: 'automated_rollback',
        name: 'Automated Rollback System',
        description: 'Enable automated rollback capabilities for deployments',
        enabled: true,
        conditions: [
          {
            client_filters: [
              {
                name: 'percentage',
                parameters: { percentage: 90 }
              }
            ]
          }
        ],
        created_at: DateTime.now().toISO(),
        updated_at: DateTime.now().toISO(),
        created_by: 'system',
        tags: ['deployment', 'rollback', 'automation'],
        environment: 'development'
      },
      {
        id: 'ai_code_generation',
        key: 'ai_code_generation',
        name: 'AI Code Generation',
        description: 'Enable AI-powered code generation features',
        enabled: false,
        conditions: [
          {
            client_filters: [
              {
                name: 'targeting',
                parameters: {
                  users: ['admin@aican.com', 'dev@aican.com'],
                  groups: ['developers', 'beta_testers']
                }
              }
            ]
          }
        ],
        variants: {
          basic: {
            name: 'Basic Generation',
            configuration_value: { max_tokens: 1000, complexity: 'simple' }
          },
          advanced: {
            name: 'Advanced Generation',
            configuration_value: { max_tokens: 5000, complexity: 'complex' }
          }
        },
        created_at: DateTime.now().toISO(),
        updated_at: DateTime.now().toISO(),
        created_by: 'system',
        tags: ['ai', 'generation', 'beta'],
        environment: 'development'
      },
      {
        id: 'enhanced_security',
        key: 'enhanced_security',
        name: 'Enhanced Security Features',
        description: 'Advanced security monitoring and threat detection',
        enabled: true,
        conditions: [
          {
            client_filters: [
              {
                name: 'time_window',
                parameters: {
                  start_time: DateTime.now().toISO(),
                  end_time: DateTime.now().plus({ months: 1 }).toISO()
                }
              }
            ]
          }
        ],
        created_at: DateTime.now().toISO(),
        updated_at: DateTime.now().toISO(),
        created_by: 'system',
        tags: ['security', 'monitoring', 'protection'],
        environment: 'development'
      }
    ];

    defaultFlags.forEach(flag => {
      this.flags.set(flag.key, flag);
    });
  }

  /**
   * Evaluate feature flag for a user context (Microsoft-style evaluation)
   */
  public async evaluateFlag(
    flagKey: string,
    userContext: UserContext,
    defaultValue: any = false
  ): Promise<FeatureFlagEvaluation> {
    const flag = this.flags.get(flagKey);
    
    if (!flag) {
      const evaluation: FeatureFlagEvaluation = {
        flag_key: flagKey,
        enabled: defaultValue,
        reason: 'fallback',
        timestamp: DateTime.now().toISO(),
        user_context: userContext
      };
      this.evaluationHistory.push(evaluation);
      return evaluation;
    }

    // Start with flag's base enabled state
    let enabled = flag.enabled;
    let reason: FeatureFlagEvaluation['reason'] = flag.enabled ? 'enabled' : 'disabled';
    let variant: string | undefined;
    let configurationValue: any;

    // If flag is disabled globally, return immediately
    if (!flag.enabled) {
      const evaluation: FeatureFlagEvaluation = {
        flag_key: flagKey,
        enabled: false,
        reason: 'disabled',
        timestamp: DateTime.now().toISO(),
        user_context: userContext
      };
      this.evaluationHistory.push(evaluation);
      return evaluation;
    }

    // Evaluate conditions and filters
    for (const condition of flag.conditions) {
      let conditionMet = true;

      for (const filter of condition.client_filters) {
        const filterResult = await this.evaluateFilter(filter, userContext, flag);
        
        if (!filterResult.enabled) {
          conditionMet = false;
          break;
        }

        if (filterResult.variant) {
          variant = filterResult.variant;
        }
        
        if (filterResult.configuration_value !== undefined) {
          configurationValue = filterResult.configuration_value;
        }

        reason = filterResult.reason;
      }

      if (conditionMet) {
        enabled = true;
        break;
      } else {
        enabled = false;
        reason = 'targeting';
      }
    }

    // Handle variants if no specific variant was selected
    if (enabled && flag.variants && !variant) {
      const variantKeys = Object.keys(flag.variants);
      if (variantKeys.length > 0) {
        // Use consistent hashing for variant assignment
        const hash = this.hashUserForVariant(userContext.id, flagKey);
        const variantIndex = hash % variantKeys.length;
        variant = variantKeys[variantIndex];
        configurationValue = flag.variants[variant].configuration_value;
      }
    }

    const evaluation: FeatureFlagEvaluation = {
      flag_key: flagKey,
      enabled,
      variant,
      configuration_value: configurationValue,
      reason,
      timestamp: DateTime.now().toISO(),
      user_context: userContext
    };

    this.evaluationHistory.push(evaluation);
    return evaluation;
  }

  /**
   * Evaluate individual filter (Microsoft Azure App Configuration pattern)
   */
  private async evaluateFilter(
    filter: FeatureFlagFilter,
    userContext: UserContext,
    flag: FeatureFlag
  ): Promise<{
    enabled: boolean;
    reason: FeatureFlagEvaluation['reason'];
    variant?: string;
    configuration_value?: any;
  }> {
    switch (filter.name) {
      case 'percentage':
        return this.evaluatePercentageFilter(filter, userContext);
        
      case 'time_window':
        return this.evaluateTimeWindowFilter(filter);
        
      case 'targeting':
        return this.evaluateTargetingFilter(filter, userContext);
        
      case 'custom':
        return this.evaluateCustomFilter(filter, userContext);
        
      default:
        return { enabled: true, reason: 'enabled' };
    }
  }

  /**
   * Percentage-based rollout (Microsoft-style)
   */
  private evaluatePercentageFilter(
    filter: FeatureFlagFilter,
    userContext: UserContext
  ): { enabled: boolean; reason: FeatureFlagEvaluation['reason'] } {
    const percentage = filter.parameters.percentage || 0;
    
    if (percentage >= 100) {
      return { enabled: true, reason: 'percentage' };
    }
    
    if (percentage <= 0) {
      return { enabled: false, reason: 'percentage' };
    }

    // Consistent hashing for percentage rollout
    const hash = this.hashUser(userContext.id);
    const userPercentile = hash % 100;
    
    return {
      enabled: userPercentile < percentage,
      reason: 'percentage'
    };
  }

  /**
   * Time window evaluation
   */
  private evaluateTimeWindowFilter(
    filter: FeatureFlagFilter
  ): { enabled: boolean; reason: FeatureFlagEvaluation['reason'] } {
    const now = DateTime.now();
    const startTime = filter.parameters.start_time 
      ? DateTime.fromISO(filter.parameters.start_time)
      : null;
    const endTime = filter.parameters.end_time 
      ? DateTime.fromISO(filter.parameters.end_time)
      : null;

    if (startTime && now < startTime) {
      return { enabled: false, reason: 'time_window' };
    }

    if (endTime && now > endTime) {
      return { enabled: false, reason: 'time_window' };
    }

    return { enabled: true, reason: 'time_window' };
  }

  /**
   * User/group targeting
   */
  private evaluateTargetingFilter(
    filter: FeatureFlagFilter,
    userContext: UserContext
  ): { enabled: boolean; reason: FeatureFlagEvaluation['reason'] } {
    const targetedUsers = filter.parameters.users || [];
    const targetedGroups = filter.parameters.groups || [];
    const userGroups = userContext.groups || [];

    // Check if user is directly targeted
    if (targetedUsers.includes(userContext.id) || 
        (userContext.email && targetedUsers.includes(userContext.email))) {
      return { enabled: true, reason: 'targeting' };
    }

    // Check if user is in a targeted group
    const hasTargetedGroup = targetedGroups.some(group => userGroups.includes(group));
    if (hasTargetedGroup) {
      return { enabled: true, reason: 'targeting' };
    }

    return { enabled: false, reason: 'targeting' };
  }

  /**
   * Custom filter evaluation
   */
  private evaluateCustomFilter(
    filter: FeatureFlagFilter,
    userContext: UserContext
  ): { enabled: boolean; reason: FeatureFlagEvaluation['reason'] } {
    // Custom logic can be implemented here
    // For now, return based on custom attributes
    const customAttributes = userContext.custom_attributes || {};
    
    for (const [key, value] of Object.entries(filter.parameters)) {
      if (key in customAttributes && customAttributes[key] === value) {
        return { enabled: true, reason: 'targeting' };
      }
    }

    return { enabled: false, reason: 'targeting' };
  }

  /**
   * Consistent hash function for user ID
   */
  private hashUser(userId: string): number {
    let hash = 0;
    for (let i = 0; i < userId.length; i++) {
      const char = userId.charCodeAt(i);
      hash = ((hash << 5) - hash) + char;
      hash = hash & hash; // Convert to 32-bit integer
    }
    return Math.abs(hash);
  }

  /**
   * Hash user for variant assignment
   */
  private hashUserForVariant(userId: string, flagKey: string): number {
    const combined = `${userId}_${flagKey}`;
    return this.hashUser(combined);
  }

  /**
   * Create or update feature flag
   */
  public createFlag(flag: Omit<FeatureFlag, 'id' | 'created_at' | 'updated_at'>): FeatureFlag {
    const newFlag: FeatureFlag = {
      ...flag,
      id: `flag_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      created_at: DateTime.now().toISO(),
      updated_at: DateTime.now().toISO()
    };

    this.flags.set(newFlag.key, newFlag);
    return newFlag;
  }

  /**
   * Update existing feature flag
   */
  public updateFlag(flagKey: string, updates: Partial<FeatureFlag>): FeatureFlag | null {
    const flag = this.flags.get(flagKey);
    if (!flag) return null;

    const updatedFlag: FeatureFlag = {
      ...flag,
      ...updates,
      updated_at: DateTime.now().toISO()
    };

    this.flags.set(flagKey, updatedFlag);
    return updatedFlag;
  }

  /**
   * Delete feature flag
   */
  public deleteFlag(flagKey: string): boolean {
    return this.flags.delete(flagKey);
  }

  /**
   * Get all feature flags
   */
  public getAllFlags(): FeatureFlag[] {
    return Array.from(this.flags.values());
  }

  /**
   * Get feature flag by key
   */
  public getFlag(flagKey: string): FeatureFlag | null {
    return this.flags.get(flagKey) || null;
  }

  /**
   * Get evaluation history (for analytics)
   */
  public getEvaluationHistory(limit: number = 100): FeatureFlagEvaluation[] {
    return this.evaluationHistory.slice(-limit);
  }

  /**
   * Get flag usage analytics
   */
  public getFlagAnalytics(flagKey: string): {
    total_evaluations: number;
    enabled_count: number;
    disabled_count: number;
    enabled_percentage: number;
    variants: Record<string, number>;
    reasons: Record<string, number>;
  } {
    const evaluations = this.evaluationHistory.filter(e => e.flag_key === flagKey);
    const total = evaluations.length;
    const enabled = evaluations.filter(e => e.enabled).length;
    const disabled = total - enabled;

    const variants: Record<string, number> = {};
    const reasons: Record<string, number> = {};

    evaluations.forEach(evaluation => {
      if (evaluation.variant) {
        variants[evaluation.variant] = (variants[evaluation.variant] || 0) + 1;
      }
      reasons[evaluation.reason] = (reasons[evaluation.reason] || 0) + 1;
    });

    return {
      total_evaluations: total,
      enabled_count: enabled,
      disabled_count: disabled,
      enabled_percentage: total > 0 ? (enabled / total) * 100 : 0,
      variants,
      reasons
    };
  }

  /**
   * Set fallback value for a flag
   */
  public setFallback(flagKey: string, value: any): void {
    this.fallbackValues.set(flagKey, value);
  }

  /**
   * Export configuration (Microsoft Azure format)
   */
  public exportConfiguration(): {
    flags: FeatureFlag[];
    metadata: {
      export_timestamp: string;
      total_flags: number;
      environment: string;
    };
  } {
    return {
      flags: this.getAllFlags(),
      metadata: {
        export_timestamp: DateTime.now().toISO(),
        total_flags: this.flags.size,
        environment: 'development'
      }
    };
  }
}