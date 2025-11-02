/**
 * Metrics Collector Service - SOLID Single Responsibility Principle
 * Microsoft Azure Application Insights Pattern
 */

import {IMetricsCollector, ProviderMetrics, CircuitBreakerState} from '../interfaces/IProvider';

export class MetricsCollectorService implements IMetricsCollector {
  private metrics: Map<string, ProviderMetrics> = new Map();
  private readonly smoothingFactor = 0.1; // Exponential moving average
  
  constructor() {
    console.log('🔬 MetricsCollectorService initialized - Azure Application Insights pattern');
  }

  recordLatency(providerName: string, duration: number): void {
    const metrics = this.getOrCreateMetrics(providerName);
    
    // Update average response time using exponential moving average
    metrics.avgResponseTime = metrics.avgResponseTime === 0 
      ? duration
      : (1 - this.smoothingFactor) * metrics.avgResponseTime + this.smoothingFactor * duration;
  }

  recordSuccess(providerName: string): void {
    const metrics = this.getOrCreateMetrics(providerName);
    
    // Update success rate using exponential moving average
    metrics.successRate = (1 - this.smoothingFactor) * metrics.successRate + this.smoothingFactor * 100;
    metrics.lastSuccess = new Date();
    
    console.log(`✅ ${providerName}: Success recorded (${metrics.successRate.toFixed(1)}% success rate)`);
  }

  recordFailure(providerName: string, error: Error): void {
    const metrics = this.getOrCreateMetrics(providerName);
    
    // Update success rate using exponential moving average  
    metrics.successRate = (1 - this.smoothingFactor) * metrics.successRate;
    
    console.error(`❌ ${providerName}: Failure recorded - ${error.message} (${metrics.successRate.toFixed(1)}% success rate)`);
  }

  getMetrics(providerName: string): ProviderMetrics {
    return this.getOrCreateMetrics(providerName);
  }

  getAllMetrics(): Record<string, ProviderMetrics> {
    return Object.fromEntries(this.metrics);
  }

  updateResultsCount(providerName: string, count: number): void {
    const metrics = this.getOrCreateMetrics(providerName);
    metrics.resultsCount = count;
  }

  updateCircuitBreakerState(providerName: string, state: CircuitBreakerState): void {
    const metrics = this.getOrCreateMetrics(providerName);
    metrics.circuitBreakerState = state;
  }

  private getOrCreateMetrics(providerName: string): ProviderMetrics {
    if (!this.metrics.has(providerName)) {
      this.metrics.set(providerName, {
        successRate: 100,
        avgResponseTime: 0,
        resultsCount: 0,
        lastSuccess: null,
        circuitBreakerState: CircuitBreakerState.CLOSED
      });
    }
    
    return this.metrics.get(providerName)!;
  }

  // Microsoft Azure pattern - health assessment
  assessProviderHealth(providerName: string): 'healthy' | 'degraded' | 'unhealthy' {
    const metrics = this.getMetrics(providerName);
    
    if (metrics.successRate >= 90 && metrics.circuitBreakerState === CircuitBreakerState.CLOSED) {
      return 'healthy';
    } else if (metrics.successRate >= 70 && metrics.circuitBreakerState !== CircuitBreakerState.OPEN) {
      return 'degraded';  
    } else {
      return 'unhealthy';
    }
  }

  // Google SRE pattern - service level indicators
  getSLI(providerName: string): {
    availability: number;
    latency: number;
    errorRate: number;
  } {
    const metrics = this.getMetrics(providerName);
    
    return {
      availability: metrics.successRate,
      latency: metrics.avgResponseTime,
      errorRate: 100 - metrics.successRate
    };
  }
}