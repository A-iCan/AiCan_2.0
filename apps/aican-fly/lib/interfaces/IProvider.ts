/**
 * Provider Interface - SOLID Interface Segregation Principle
 * Microsoft Enterprise Architecture Pattern
 */

export interface IProvider {
  readonly name: string;
  search(query: SearchQuery): Promise<Itinerary[]>;
  healthCheck(): Promise<boolean>;
  getMetrics(): ProviderMetrics;
}

export interface IProviderFactory {
  createProvider(type: ProviderType, config: ProviderConfig): IProvider;
}

export interface IMetricsCollector {
  recordLatency(providerName: string, duration: number): void;
  recordSuccess(providerName: string): void;
  recordFailure(providerName: string, error: Error): void;
  getMetrics(providerName: string): ProviderMetrics;
  getAllMetrics(): Record<string, ProviderMetrics>;
  updateResultsCount(providerName: string, count: number): void;
}

export interface ICircuitBreaker {
  execute<T>(operation: () => Promise<T>): Promise<T>;
  getState(): CircuitBreakerState;
}

export interface IHealthChecker {
  checkProviderHealth(provider: IProvider): Promise<boolean>;
  checkSystemHealth(): Promise<SystemHealth>;
  checkMultipleProvidersHealth(providers: IProvider[]): Promise<Record<string, boolean>>;
}

export interface SearchQuery {
  origin: string;
  destination: string;
  departureDate: string;
  arriveByUTC?: string;
  minDurationMins?: number;
  maxDurationMins?: number;
  passengers?: number;
  cabinClass?: string;
}

export interface Itinerary {
  id: string;
  legs: FlightLeg[];
  priceUSD: number;
  totalDurationMins: number;
  arrivesByUTC: string;
  provider: string;
}

export interface FlightLeg {
  flightNo: string;
  airline: string;
  origin: string;
  destination: string;
  departUTC: string;
  arriveUTC: string;
  aircraft?: string;
}

export interface ProviderMetrics {
  successRate: number;
  avgResponseTime: number;
  resultsCount: number;
  lastSuccess: Date | null;
  circuitBreakerState: CircuitBreakerState;
}

export interface ProviderConfig {
  apiKey: string;
  environment: 'test' | 'production';
  timeout: number;
  maxRetries: number;
  [key: string]: any;
}

export enum ProviderType {
  AMADEUS = 'amadeus',
  SABRE = 'sabre', 
  DUFFEL = 'duffel'
}

export enum CircuitBreakerState {
  CLOSED = 'closed',
  OPEN = 'open',
  HALF_OPEN = 'half_open'
}

export interface SystemHealth {
  status: 'healthy' | 'degraded' | 'unhealthy';
  healthyProviders: number;
  totalProviders: number;
  avgSuccessRate: number;
  avgResponseTime: number;
}