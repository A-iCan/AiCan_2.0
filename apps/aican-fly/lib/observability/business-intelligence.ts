/**
 * Salesforce-Style Business Intelligence & KPI Tracking
 * Following Salesforce Einstein Analytics and CRM Intelligence patterns
 */

// // import luxon temporarily disabled
import { TraceManager, TraceContext } from './trace-manager';

export interface BusinessEvent {
  id: string;
  timestamp: string;
  event_type: string;
  user_id?: string;
  session_id?: string;
  correlation_id: string;
  properties: Record<string, any>;
  value?: number;
  currency?: string;
  category: 'user_action' | 'system_event' | 'business_metric' | 'performance' | 'error';
  source: string;
  tags: string[];
}

export interface KPIMetric {
  name: string;
  value: number;
  unit: string;
  timestamp: string;
  dimensions: Record<string, string>;
  target?: number;
  trend: 'up' | 'down' | 'stable';
  change_percent: number;
  previous_value?: number;
}

export interface BusinessInsight {
  id: string;
  title: string;
  description: string;
  type: 'opportunity' | 'risk' | 'trend' | 'anomaly';
  priority: 'low' | 'medium' | 'high' | 'critical';
  confidence: number; // 0-1
  created_at: string;
  data_points: any[];
  recommendations: string[];
  impact_score: number;
}

export interface UserJourney {
  user_id: string;
  session_id: string;
  started_at: string;
  ended_at?: string;
  total_duration_ms?: number;
  steps: UserJourneyStep[];
  conversion_funnel: string[];
  drop_off_point?: string;
  completed: boolean;
  business_value: number;
}

export interface UserJourneyStep {
  step_name: string;
  timestamp: string;
  duration_ms: number;
  success: boolean;
  data: Record<string, any>;
  page_url?: string;
  action_type: string;
}

export interface BusinessDashboard {
  period: 'hour' | 'day' | 'week' | 'month';
  generated_at: string;
  kpis: KPIMetric[];
  insights: BusinessInsight[];
  user_metrics: {
    total_active_users: number;
    new_users: number;
    returning_users: number;
    user_retention_rate: number;
    avg_session_duration_ms: number;
  };
  performance_metrics: {
    avg_response_time_ms: number;
    error_rate_percent: number;
    throughput_rpm: number;
    availability_percent: number;
  };
  business_metrics: {
    total_conversions: number;
    conversion_rate_percent: number;
    revenue: number;
    cost_per_acquisition: number;
  };
  top_features: Array<{
    feature_name: string;
    usage_count: number;
    user_count: number;
    avg_engagement_score: number;
  }>;
}

export class BusinessIntelligenceManager {
  private static instance: BusinessIntelligenceManager;
  private events: BusinessEvent[] = [];
  private kpis: Map<string, KPIMetric> = new Map();
  private insights: BusinessInsight[] = [];
  private userJourneys: Map<string, UserJourney> = new Map();
  private traceManager: TraceManager;
  private maxEventHistory: number = 50000;
  private insightGenerationInterval: NodeJS.Timeout | null = null;

  private constructor() {
    this.traceManager = TraceManager.getInstance();
    this.initializeKPIs();
    this.startInsightGeneration();
  }

  public static getInstance(): BusinessIntelligenceManager {
    if (!BusinessIntelligenceManager.instance) {
      BusinessIntelligenceManager.instance = new BusinessIntelligenceManager();
    }
    return BusinessIntelligenceManager.instance;
  }

  /**
   * Initialize default KPIs (Salesforce CRM patterns)
   */
  private initializeKPIs(): void {
    const now = DateTime.now().toISO();
    
    const defaultKPIs: KPIMetric[] = [
      {
        name: 'Active Users',
        value: 0,
        unit: 'users',
        timestamp: now,
        dimensions: { period: '24h' },
        trend: 'stable',
        change_percent: 0
      },
      {
        name: 'System Availability',
        value: 99.9,
        unit: 'percent',
        timestamp: now,
        dimensions: { service: 'all' },
        target: 99.5,
        trend: 'stable',
        change_percent: 0
      },
      {
        name: 'Average Response Time',
        value: 0,
        unit: 'ms',
        timestamp: now,
        dimensions: { endpoint: 'all' },
        target: 200,
        trend: 'stable',
        change_percent: 0
      },
      {
        name: 'Feature Adoption Rate',
        value: 0,
        unit: 'percent',
        timestamp: now,
        dimensions: { feature: 'monitoring' },
        trend: 'stable',
        change_percent: 0
      },
      {
        name: 'Error Rate',
        value: 0,
        unit: 'percent',
        timestamp: now,
        dimensions: { service: 'all' },
        target: 1.0,
        trend: 'stable',
        change_percent: 0
      }
    ];

    defaultKPIs.forEach(kpi => {
      this.kpis.set(kpi.name, kpi);
    });
  }

  /**
   * Track business event (Salesforce Event Monitoring pattern)
   */
  public trackEvent(
    eventType: string,
    properties: Record<string, any>,
    options?: {
      user_id?: string;
      session_id?: string;
      correlation_id?: string;
      value?: number;
      currency?: string;
      category?: BusinessEvent['category'];
      source?: string;
      tags?: string[];
    }
  ): BusinessEvent {
    const event: BusinessEvent = {
      id: `evt_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      timestamp: DateTime.now().toISO(),
      event_type: eventType,
      user_id: options?.user_id,
      session_id: options?.session_id,
      correlation_id: options?.correlation_id || `corr_${Date.now()}`,
      properties,
      value: options?.value,
      currency: options?.currency || 'USD',
      category: options?.category || 'user_action',
      source: options?.source || 'aican-fly',
      tags: options?.tags || []
    };

    this.events.push(event);

    // Maintain event history limit
    if (this.events.length > this.maxEventHistory) {
      this.events = this.events.slice(-this.maxEventHistory);
    }

    this.updateKPIsFromEvent(event);
    this.updateUserJourney(event);

    console.log('[BI_EVENT]', JSON.stringify({
      event_type: event.event_type,
      user_id: event.user_id,
      properties: event.properties,
      timestamp: event.timestamp
    }));

    return event;
  }

  /**
   * Update KPI metrics based on events
   */
  private updateKPIsFromEvent(event: BusinessEvent): void {
    const now = DateTime.now().toISO();

    // Update Active Users KPI
    if (event.user_id) {
      const activeUsersKpi = this.kpis.get('Active Users');
      if (activeUsersKpi) {
        const uniqueUsers = new Set(
          this.events
            .filter(e => e.user_id && DateTime.fromISO(e.timestamp) > DateTime.now().minus({ hours: 24 }))
            .map(e => e.user_id)
        ).size;
        
        const previousValue = activeUsersKpi.value;
        activeUsersKpi.value = uniqueUsers;
        activeUsersKpi.timestamp = now;
        activeUsersKpi.previous_value = previousValue;
        activeUsersKpi.change_percent = previousValue > 0 
          ? ((uniqueUsers - previousValue) / previousValue) * 100 
          : 0;
        activeUsersKpi.trend = uniqueUsers > previousValue ? 'up' : 
                              uniqueUsers < previousValue ? 'down' : 'stable';
      }
    }

    // Update Feature Adoption KPI
    if (event.category === 'user_action' && event.properties.feature) {
      const adoptionKpi = this.kpis.get('Feature Adoption Rate');
      if (adoptionKpi) {
        const totalUsers = new Set(this.events.filter(e => e.user_id).map(e => e.user_id)).size;
        const featureUsers = new Set(
          this.events
            .filter(e => e.properties.feature === event.properties.feature && e.user_id)
            .map(e => e.user_id)
        ).size;
        
        const adoptionRate = totalUsers > 0 ? (featureUsers / totalUsers) * 100 : 0;
        const previousValue = adoptionKpi.value;
        
        adoptionKpi.value = adoptionRate;
        adoptionKpi.timestamp = now;
        adoptionKpi.previous_value = previousValue;
        adoptionKpi.change_percent = previousValue > 0 
          ? ((adoptionRate - previousValue) / previousValue) * 100 
          : 0;
        adoptionKpi.trend = adoptionRate > previousValue ? 'up' : 
                           adoptionRate < previousValue ? 'down' : 'stable';
      }
    }
  }

  /**
   * Update user journey tracking
   */
  private updateUserJourney(event: BusinessEvent): void {
    if (!event.user_id || !event.session_id) return;

    const journeyKey = `${event.user_id}_${event.session_id}`;
    let journey = this.userJourneys.get(journeyKey);

    if (!journey) {
      journey = {
        user_id: event.user_id,
        session_id: event.session_id,
        started_at: event.timestamp,
        steps: [],
        conversion_funnel: [],
        completed: false,
        business_value: 0
      };
    }

    // Add step to journey
    const step: UserJourneyStep = {
      step_name: event.event_type,
      timestamp: event.timestamp,
      duration_ms: 0, // Will be calculated from previous step
      success: event.category !== 'error',
      data: event.properties,
      page_url: event.properties.page_url,
      action_type: event.category
    };

    if (journey.steps.length > 0) {
      const previousStep = journey.steps[journey.steps.length - 1];
      step.duration_ms = DateTime.fromISO(event.timestamp)
        .diff(DateTime.fromISO(previousStep.timestamp))
        .milliseconds;
    }

    journey.steps.push(step);
    journey.conversion_funnel.push(event.event_type);
    journey.ended_at = event.timestamp;

    // Calculate total duration
    journey.total_duration_ms = DateTime.fromISO(journey.ended_at)
      .diff(DateTime.fromISO(journey.started_at))
      .milliseconds;

    // Calculate business value based on actions
    if (event.value) {
      journey.business_value += event.value;
    }

    this.userJourneys.set(journeyKey, journey);
  }

  /**
   * Update KPI metric
   */
  public updateKPI(name: string, value: number, dimensions?: Record<string, string>): void {
    let kpi = this.kpis.get(name);
    
    if (!kpi) {
      kpi = {
        name,
        value: 0,
        unit: 'count',
        timestamp: DateTime.now().toISO(),
        dimensions: dimensions || {},
        trend: 'stable',
        change_percent: 0
      };
    }

    const previousValue = kpi.value;
    kpi.value = value;
    kpi.timestamp = DateTime.now().toISO();
    kpi.previous_value = previousValue;
    kpi.change_percent = previousValue > 0 
      ? ((value - previousValue) / previousValue) * 100 
      : 0;
    kpi.trend = value > previousValue ? 'up' : 
               value < previousValue ? 'down' : 'stable';

    if (dimensions) {
      kpi.dimensions = { ...kpi.dimensions, ...dimensions };
    }

    this.kpis.set(name, kpi);
  }

  /**
   * Generate business insights (Salesforce Einstein Analytics pattern)
   */
  private generateInsights(): void {
    const insights: BusinessInsight[] = [];
    const now = DateTime.now();

    // Analyze error rate trends
    const errorEvents = this.events.filter(e => e.category === 'error');
    if (errorEvents.length > 0) {
      const recentErrors = errorEvents.filter(e => 
        DateTime.fromISO(e.timestamp) > now.minus({ hours: 1 })
      );
      
      if (recentErrors.length > 10) {
        insights.push({
          id: `insight_${Date.now()}_errors`,
          title: 'High Error Rate Detected',
          description: `${recentErrors.length} errors detected in the last hour`,
          type: 'risk',
          priority: 'high',
          confidence: 0.9,
          created_at: now.toISO(),
          data_points: recentErrors,
          recommendations: [
            'Review error logs for common patterns',
            'Check system resource utilization',
            'Consider scaling infrastructure',
            'Enable automated rollback if available'
          ],
          impact_score: recentErrors.length * 0.1
        });
      }
    }

    // Analyze user engagement trends
    const userActions = this.events.filter(e => e.category === 'user_action');
    const uniqueUsers = new Set(userActions.map(e => e.user_id)).size;
    const avgActionsPerUser = uniqueUsers > 0 ? userActions.length / uniqueUsers : 0;

    if (avgActionsPerUser > 20) {
      insights.push({
        id: `insight_${Date.now()}_engagement`,
        title: 'High User Engagement',
        description: `Users are highly engaged with an average of ${avgActionsPerUser.toFixed(1)} actions per user`,
        type: 'opportunity',
        priority: 'medium',
        confidence: 0.8,
        created_at: now.toISO(),
        data_points: [{ avg_actions_per_user: avgActionsPerUser, unique_users: uniqueUsers }],
        recommendations: [
          'Consider introducing premium features',
          'Collect user feedback on most-used features',
          'Analyze conversion opportunities',
          'Optimize high-traffic workflows'
        ],
        impact_score: avgActionsPerUser * 0.05
      });
    }

    // Analyze performance trends
    const traces = this.traceManager.getRecentTraces(100);
    const avgLatency = traces.length > 0 
      ? traces.reduce((sum, t) => sum + (t.duration_ms || 0), 0) / traces.length
      : 0;

    if (avgLatency > 1000) {
      insights.push({
        id: `insight_${Date.now()}_performance`,
        title: 'Performance Degradation',
        description: `Average response time is ${avgLatency.toFixed(0)}ms, exceeding target`,
        type: 'risk',
        priority: 'high',
        confidence: 0.85,
        created_at: now.toISO(),
        data_points: traces.slice(0, 10),
        recommendations: [
          'Analyze slow database queries',
          'Review API response times',
          'Check system resource utilization',
          'Consider caching strategies'
        ],
        impact_score: Math.min(avgLatency / 100, 10)
      });
    }

    // Add insights to collection
    this.insights.push(...insights);

    // Maintain insights history (keep last 100)
    if (this.insights.length > 100) {
      this.insights = this.insights.slice(-100);
    }
  }

  /**
   * Start automated insight generation
   */
  private startInsightGeneration(): void {
    // Generate insights every 15 minutes
    this.insightGenerationInterval = setInterval(() => {
      this.generateInsights();
    }, 15 * 60 * 1000);

    // Also generate on startup
    setTimeout(() => this.generateInsights(), 5000);
  }

  /**
   * Get business dashboard (Salesforce Lightning Analytics pattern)
   */
  public getDashboard(period: BusinessDashboard['period'] = 'day'): BusinessDashboard {
    const now = DateTime.now();
    const periodStart = this.getPeriodStart(now, period);
    
    const periodEvents = this.events.filter(e => 
      DateTime.fromISO(e.timestamp) >= periodStart
    );

    const userActions = periodEvents.filter(e => e.category === 'user_action');
    const uniqueUsers = new Set(periodEvents.filter(e => e.user_id).map(e => e.user_id));
    const traces = this.traceManager.getRecentTraces(1000);
    const periodTraces = traces.filter(t => 
      DateTime.fromISO(t.started_at) >= periodStart
    );

    return {
      period,
      generated_at: now.toISO(),
      kpis: Array.from(this.kpis.values()),
      insights: this.insights.slice(-10), // Recent insights
      user_metrics: {
        total_active_users: uniqueUsers.size,
        new_users: this.calculateNewUsers(periodEvents),
        returning_users: this.calculateReturningUsers(periodEvents),
        user_retention_rate: this.calculateRetentionRate(period),
        avg_session_duration_ms: this.calculateAvgSessionDuration()
      },
      performance_metrics: {
        avg_response_time_ms: periodTraces.length > 0 
          ? periodTraces.reduce((sum, t) => sum + (t.duration_ms || 0), 0) / periodTraces.length
          : 0,
        error_rate_percent: periodTraces.length > 0 
          ? (periodTraces.filter(t => t.status === 'error').length / periodTraces.length) * 100
          : 0,
        throughput_rpm: this.calculateThroughput(period),
        availability_percent: this.calculateAvailability(periodTraces)
      },
      business_metrics: {
        total_conversions: this.calculateConversions(periodEvents),
        conversion_rate_percent: this.calculateConversionRate(periodEvents),
        revenue: this.calculateRevenue(periodEvents),
        cost_per_acquisition: this.calculateCAC(periodEvents)
      },
      top_features: this.getTopFeatures(userActions)
    };
  }

  /**
   * Helper methods for dashboard calculations
   */
  private getPeriodStart(now: DateTime, period: BusinessDashboard['period']): DateTime {
    switch (period) {
      case 'hour': return now.minus({ hours: 1 });
      case 'day': return now.minus({ days: 1 });
      case 'week': return now.minus({ weeks: 1 });
      case 'month': return now.minus({ months: 1 });
      default: return now.minus({ days: 1 });
    }
  }

  private calculateNewUsers(periodEvents: BusinessEvent[]): number {
    // Simplified: users who appear for first time in events
    const allUsers = new Set(this.events.filter(e => e.user_id).map(e => e.user_id));
    const periodUsers = new Set(periodEvents.filter(e => e.user_id).map(e => e.user_id));
    return periodUsers.size; // Simplified calculation
  }

  private calculateReturningUsers(periodEvents: BusinessEvent[]): number {
    // Users who have events in previous periods
    return 0; // Simplified for demo
  }

  private calculateRetentionRate(period: BusinessDashboard['period']): number {
    // Simplified retention calculation
    return 75.0; // Demo value
  }

  private calculateAvgSessionDuration(): number {
    const completedJourneys = Array.from(this.userJourneys.values())
      .filter(j => j.total_duration_ms);
    
    if (completedJourneys.length === 0) return 0;
    
    return completedJourneys.reduce((sum, j) => sum + (j.total_duration_ms || 0), 0) / completedJourneys.length;
  }

  private calculateThroughput(period: BusinessDashboard['period']): number {
    const now = DateTime.now();
    const periodStart = this.getPeriodStart(now, period);
    const periodEvents = this.events.filter(e => 
      DateTime.fromISO(e.timestamp) >= periodStart
    );
    
    const minutes = now.diff(periodStart).as('minutes');
    return minutes > 0 ? periodEvents.length / minutes : 0;
  }

  private calculateAvailability(traces: TraceContext[]): number {
    if (traces.length === 0) return 100.0;
    const successfulTraces = traces.filter(t => t.status === 'success').length;
    return (successfulTraces / traces.length) * 100;
  }

  private calculateConversions(periodEvents: BusinessEvent[]): number {
    return periodEvents.filter(e => 
      e.event_type.includes('conversion') || 
      e.event_type.includes('purchase') ||
      e.properties.conversion === true
    ).length;
  }

  private calculateConversionRate(periodEvents: BusinessEvent[]): number {
    const conversions = this.calculateConversions(periodEvents);
    const uniqueUsers = new Set(periodEvents.filter(e => e.user_id).map(e => e.user_id)).size;
    return uniqueUsers > 0 ? (conversions / uniqueUsers) * 100 : 0;
  }

  private calculateRevenue(periodEvents: BusinessEvent[]): number {
    return periodEvents
      .filter(e => e.value && e.value > 0)
      .reduce((sum, e) => sum + (e.value || 0), 0);
  }

  private calculateCAC(periodEvents: BusinessEvent[]): number {
    const newUsers = this.calculateNewUsers(periodEvents);
    const marketingCost = 100; // Demo value
    return newUsers > 0 ? marketingCost / newUsers : 0;
  }

  private getTopFeatures(userActions: BusinessEvent[]): BusinessDashboard['top_features'] {
    const featureUsage = new Map<string, { count: number; users: Set<string> }>();
    
    userActions.forEach(event => {
      const feature = event.properties.feature || event.event_type;
      if (!featureUsage.has(feature)) {
        featureUsage.set(feature, { count: 0, users: new Set() });
      }
      const usage = featureUsage.get(feature)!;
      usage.count++;
      if (event.user_id) {
        usage.users.add(event.user_id);
      }
    });

    return Array.from(featureUsage.entries())
      .map(([feature, usage]) => ({
        feature_name: feature,
        usage_count: usage.count,
        user_count: usage.users.size,
        avg_engagement_score: usage.users.size > 0 ? usage.count / usage.users.size : 0
      }))
      .sort((a, b) => b.usage_count - a.usage_count)
      .slice(0, 10);
  }

  /**
   * Get specific insights
   */
  public getInsights(type?: BusinessInsight['type'], limit: number = 10): BusinessInsight[] {
    let filtered = type ? this.insights.filter(i => i.type === type) : this.insights;
    return filtered
      .sort((a, b) => b.impact_score - a.impact_score)
      .slice(0, limit);
  }

  /**
   * Get user journey analysis
   */
  public getUserJourneyAnalysis(userId?: string): {
    total_journeys: number;
    avg_duration_ms: number;
    completion_rate: number;
    most_common_paths: string[];
    drop_off_points: string[];
  } {
    const journeys = userId 
      ? Array.from(this.userJourneys.values()).filter(j => j.user_id === userId)
      : Array.from(this.userJourneys.values());

    const completedJourneys = journeys.filter(j => j.completed);
    const avgDuration = journeys.length > 0 
      ? journeys.reduce((sum, j) => sum + (j.total_duration_ms || 0), 0) / journeys.length
      : 0;

    return {
      total_journeys: journeys.length,
      avg_duration_ms: avgDuration,
      completion_rate: journeys.length > 0 ? (completedJourneys.length / journeys.length) * 100 : 0,
      most_common_paths: [], // Simplified for demo
      drop_off_points: [] // Simplified for demo
    };
  }

  /**
   * Export analytics data (Salesforce format)
   */
  public exportAnalytics(): {
    events: BusinessEvent[];
    kpis: KPIMetric[];
    insights: BusinessInsight[];
    user_journeys: UserJourney[];
    export_timestamp: string;
  } {
    return {
      events: this.events,
      kpis: Array.from(this.kpis.values()),
      insights: this.insights,
      user_journeys: Array.from(this.userJourneys.values()),
      export_timestamp: DateTime.now().toISO()
    };
  }

  /**
   * Cleanup old data
   */
  public cleanup(retentionHours: number = 72): void {
    const cutoff = DateTime.now().minus({ hours: retentionHours });
    
    this.events = this.events.filter(e => DateTime.fromISO(e.timestamp) > cutoff);
    this.insights = this.insights.filter(i => DateTime.fromISO(i.created_at) > cutoff);
    
    console.log(`[BI_CLEANUP] Cleaned up data older than ${retentionHours} hours`);
  }
}