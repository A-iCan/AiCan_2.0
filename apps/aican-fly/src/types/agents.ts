/**
 * Enterprise-grade type definitions for AI agents
 * Following Microsoft TypeScript best practices and AWS operational excellence
 */

// Core system types
export interface SystemMetrics {
  timestamp: string;
  cpu_percent: number;
  memory_percent: number;
  disk_percent: number;
  network_latency_ms: number;
  active_connections: number;
  error_rate: number;
  response_time_p95: number;
  throughput_rps: number;
  availability_percent: number;
}

export interface HealthAssessment {
  assessment_id: string;
  timestamp: string;
  overall_health_score: number;
  health_status: 'healthy' | 'degraded' | 'critical' | 'failing';
  component_health: Record<string, number>;
  current_issues: SystemIssue[];
  critical_alerts: SystemIssue[];
  system_stability: StabilityInfo;
  immediate_actions: ActionItem[];
  capacity_analysis: Record<string, unknown>;
  performance_insights: Record<string, unknown>;
  next_assessment_in_seconds: number;
}

export interface SystemIssue {
  type: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  description: string;
  component: string;
  impact: string;
  auto_recoverable: boolean;
}

export interface StabilityInfo {
  score: number;
  trend: 'improving' | 'stable' | 'degrading';
  risk_factors: string[];
}

export interface ActionItem {
  action: string;
  priority: 'critical' | 'high' | 'medium' | 'low';
  execution_time_seconds: number;
  description: string;
  automation_available: boolean;
}

// Flight prediction types
export interface PredictionRequest {
  origin: string;
  destination: string;
  departure_date: string;
  return_date?: string;
  passenger_count: number;
  historical_data_days: number;
}

export interface MarketAnalysis {
  route_popularity: number;
  seasonal_demand: number;
  price_volatility: number;
  booking_window_optimal: number;
  competition_level: number;
}

export interface PredictionResult {
  route: string;
  predictions: {
    price_forecast: PriceForecast;
    optimal_booking_window: number;
    confidence_score: number;
    market_trends: MarketAnalysis;
  };
  recommendations: OptimizationRecommendations;
  generated_at: string;
  expires_at: string;
}

export interface PriceForecast {
  current_estimate: number;
  next_7_days: Array<{
    date: string;
    predicted_price: number;
    confidence: number;
  }>;
  price_change_probability: {
    increase: number;
    decrease: number;
    stable: number;
  };
}

export interface OptimizationRecommendations {
  booking_strategy: 'book_now' | 'wait_monitor';
  alternative_dates: Array<{
    date: string;
    price_saving: number;
    reason: string;
  }>;
  route_alternatives: Array<{
    route: string;
    price_saving: number;
    duration_increase: string;
  }>;
  best_time_to_book: {
    optimal_days_ahead: number;
    price_monitoring_alerts: boolean;
    notification_threshold: number;
  };
}

// UX optimization types
export interface UserContext {
  user_id?: string;
  session_id: string;
  device_type: 'mobile' | 'tablet' | 'desktop';
  browser: string;
  location: {
    country: string;
    timezone: string;
    language: string;
  };
  user_preferences: {
    currency: string;
    language: string;
    accessibility_needs?: string[];
    communication_preferences?: string[];
  };
  behavioral_history?: {
    previous_searches?: unknown[];
    booking_history?: unknown[];
    interaction_patterns?: unknown[];
    conversion_events?: unknown[];
  };
}

export interface PersonalizedExperience {
  personalization_id: string;
  user_segment: string;
  confidence_score: number;
  customizations: {
    layout: Record<string, unknown>;
    content: Record<string, unknown>;
    functionality: Record<string, unknown>;
    behavioral_triggers: Record<string, unknown>;
  };
  real_time_adaptations: unknown[];
  a_b_test_variations: unknown[];
  performance_optimizations: Record<string, unknown>;
  accessibility_enhancements: Record<string, unknown>;
}

// Security and compliance types
export interface Vulnerability {
  id: string;
  type: 'injection' | 'broken_auth' | 'sensitive_exposure' | 'xxe' | 'broken_access' | 'security_config' | 'xss' | 'deserialization' | 'vulnerable_components' | 'logging_monitoring';
  severity: 'low' | 'medium' | 'high' | 'critical';
  cwe_id?: string;
  description: string;
  location: string;
  remediation: string;
  automated_fix_available: boolean;
}

export interface SecurityScanResult {
  scan_id: string;
  timestamp: string;
  total_vulnerabilities: number;
  severity_breakdown: Record<string, number>;
  vulnerabilities: Vulnerability[];
  security_score: number;
  risk_assessment: string;
  automated_fixes_available: number;
  recommendations: unknown[];
  compliance_impact: Record<string, unknown>;
}

export interface ComplianceCheck {
  framework: string;
  requirement_id: string;
  description: string;
  status: 'compliant' | 'non_compliant' | 'partially_compliant' | 'not_applicable';
  evidence?: string[];
  remediation_steps?: string[];
  priority: 'low' | 'medium' | 'high' | 'critical';
}

// Booking optimization types
export interface UserBehavior {
  user_id?: string;
  session_id: string;
  page_views: Array<{
    page: string;
    timestamp: string;
    duration_seconds: number;
  }>;
  search_patterns: Array<{
    query: string;
    timestamp: string;
    results_viewed: number;
  }>;
  abandonment_points: string[];
  conversion_stage: 'search' | 'selection' | 'booking' | 'payment' | 'confirmed' | 'abandoned';
}

export interface OptimizationResult {
  user_segment: string;
  optimization_score: number;
  recommendations: {
    ui_changes: unknown[];
    flow_modifications: unknown[];
    personalization: unknown[];
    ab_tests: ABTestConfig[];
  };
  expected_conversion_lift: number;
  confidence_score: number;
  implementation_priority: 'critical' | 'high' | 'medium' | 'low';
  real_time_actions: unknown[];
}

export interface ABTestConfig {
  test_id: string;
  variant_name: string;
  traffic_split: number;
  success_metric: string;
  minimum_sample_size: number;
  expected_runtime_days: number;
}

// Performance monitoring types  
export interface ScalingDemand {
  current_load: number;
  predicted_load: number;
  time_horizon_hours: number;
}

export interface ScalingAction {
  scaling_decision: 'scale_up' | 'scale_down' | 'maintain';
  target_configuration: Record<string, unknown>;
  execution_strategy: Record<string, unknown>;
  cost_optimization: Record<string, unknown>;
  performance_impact: Record<string, unknown>;
}

// Common interfaces for all agents
export interface AgentConfig {
  environment: 'development' | 'staging' | 'production';
  logging_level: 'debug' | 'info' | 'warn' | 'error';
  timeout_ms: number;
  max_retries: number;
}

export interface AgentResponse<T = unknown> {
  success: boolean;
  data?: T;
  error?: string;
  timestamp: string;
  execution_time_ms: number;
  agent_id: string;
}

// Error types
export class AgentError extends Error {
  constructor(
    message: string,
    public code: string,
    public severity: 'low' | 'medium' | 'high' | 'critical'
  ) {
    super(message);
    this.name = 'AgentError';
  }
}

export class ValidationError extends AgentError {
  constructor(message: string, public field: string) {
    super(message, 'VALIDATION_ERROR', 'medium');
    this.name = 'ValidationError';
  }
}

export class SystemError extends AgentError {
  constructor(message: string) {
    super(message, 'SYSTEM_ERROR', 'critical');
    this.name = 'SystemError';
  }
}