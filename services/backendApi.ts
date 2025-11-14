/**
 * Backend API Client for Blackjack Flask REST API
 * 
 * Provides TypeScript client for integrating with Flask REST API (localhost:5001)
 * Per-Hand sync strategy for real-time advice and metrics
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5001';

export interface HealthResponse {
  status: string;
  timestamp: string;
  service: string;
}

export interface FeatureFlag {
  enabled: boolean;
  hypothesis_id: string;
  name: string;
  rollout_percentage: number;
  strategy_name: string;
  timestamp: string;
}

export interface GameState {
  status: string;
  feature_flag: FeatureFlag;
  rollback_count: number;
  timestamp: string;
}

export interface MetricData {
  win_rate: number;
  hands_played: number;
  wins: number;
  losses: number;
  pushes: number;
  p_value: number;
  effect_size: number;
  fp_rate: number;
  regression_detected: number;
  timestamp: string;
}

export interface MetricsResponse {
  status: string;
  metric: MetricData;
  timestamp: string;
}

export interface PlayHandsRequest {
  hands: number;
  seed?: number;
}

export interface PlayHandsResponse {
  status: string;
  hands_played: number;
  wins: number;
  losses: number;
  pushes: number;
  win_rate: number;
  total_payout: number;
  avg_payout: number;
  deck_utilization: number;
  timestamp: string;
}

export interface Card {
  rank: string;
  suit: string;
}

export interface AdviceRequest {
  player_hand: Card[];
  dealer_card: Card;
  deck_count: number;
}

export interface AdviceResponse {
  status: string;
  advice: string;
  win_probability: number;
  strategy: string;
  strategy_enabled: boolean;
  guardrail_status: string;
  confidence: number;
  timestamp: string;
}

export interface StrategyToggleRequest {
  action: 'enable' | 'disable';
  rollout_percentage?: number;
}

export interface StrategyToggleResponse {
  status: string;
  message: string;
  feature_flag: FeatureFlag;
  timestamp: string;
}

class BackendApiClient {
  private baseUrl: string;

  constructor(baseUrl: string = API_BASE_URL) {
    this.baseUrl = baseUrl;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`;
    const response = await fetch(url, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
    });

    if (!response.ok) {
      throw new Error(`API Error: ${response.status} ${response.statusText}`);
    }

    return response.json();
  }

  /**
   * Health check endpoint
   */
  async health(): Promise<HealthResponse> {
    return this.request<HealthResponse>('/health');
  }

  /**
   * Get current game state (feature flags, rollback count)
   */
  async getState(): Promise<GameState> {
    return this.request<GameState>('/api/state');
  }

  /**
   * Get latest metrics (win rate, hands played, etc.)
   */
  async getLatestMetrics(): Promise<MetricsResponse> {
    return this.request<MetricsResponse>('/api/metrics/latest');
  }

  /**
   * Play N hands of blackjack (automated)
   */
  async playHands(request: PlayHandsRequest): Promise<PlayHandsResponse> {
    return this.request<PlayHandsResponse>('/api/play', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }

  /**
   * Get strategy advice for current hand (per-hand sync)
   */
  async getAdvice(request: AdviceRequest): Promise<AdviceResponse> {
    return this.request<AdviceResponse>('/api/advice', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }

  /**
   * Toggle MVP strategy on/off
   */
  async toggleStrategy(request: StrategyToggleRequest): Promise<StrategyToggleResponse> {
    return this.request<StrategyToggleResponse>('/api/strategy/toggle', {
      method: 'POST',
      body: JSON.stringify(request),
    });
  }
}

// Export singleton instance
export const backendApi = new BackendApiClient();

