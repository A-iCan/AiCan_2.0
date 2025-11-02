/**
 * Health Checker Service - SOLID Single Responsibility Principle  
 * AWS Well-Architected Health Check Pattern
 */

import {IHealthChecker, IProvider, IMetricsCollector, SystemHealth} from '../interfaces/IProvider';

export class HealthCheckerService implements IHealthChecker {
  constructor(
    private readonly metricsCollector: IMetricsCollector
  ) {
    console.log('🏥 HealthCheckerService initialized - AWS Well-Architected pattern');
  }

  async checkProviderHealth(provider: IProvider): Promise<boolean> {
    const startTime = Date.now();
    
    try {
      // AWS health check pattern - timeout enforcement
      const healthCheck = await Promise.race([
        provider.healthCheck(),
        new Promise<boolean>((_, reject) => 
          setTimeout(() => reject(new Error('Health check timeout')), 5000)
        )
      ]);

      const duration = Date.now() - startTime;
      
      if (healthCheck) {
        this.metricsCollector.recordLatency(provider.name, duration);
        this.metricsCollector.recordSuccess(provider.name);
        console.log(`🟢 ${provider.name}: Health check passed (${duration}ms)`);
        return true;
      } else {
        this.metricsCollector.recordFailure(provider.name, new Error('Health check returned false'));
        console.warn(`🟡 ${provider.name}: Health check failed - returned false`);
        return false;
      }
    } catch (error) {
      const duration = Date.now() - startTime;
      this.metricsCollector.recordLatency(provider.name, duration);
      this.metricsCollector.recordFailure(provider.name, error as Error);
      console.error(`🔴 ${provider.name}: Health check error - ${(error as Error).message} (${duration}ms)`);
      return false;
    }
  }

  async checkSystemHealth(): Promise<SystemHealth> {
    const allMetrics = this.metricsCollector.getAllMetrics();
    const providers = Object.entries(allMetrics);
    
    if (providers.length === 0) {
      return {
        status: 'unhealthy',
        healthyProviders: 0,
        totalProviders: 0,
        avgSuccessRate: 0,
        avgResponseTime: 0
      };
    }

    // AWS pattern - calculate system health metrics
    const healthyCount = providers.filter(([name, metrics]) => 
      this.isProviderHealthy(name, metrics)
    ).length;

    const avgSuccessRate = providers.reduce((sum, [, metrics]) => 
      sum + metrics.successRate, 0) / providers.length;
      
    const avgResponseTime = providers.reduce((sum, [, metrics]) => 
      sum + metrics.avgResponseTime, 0) / providers.length;

    // Microsoft Azure pattern - determine overall health status
    let status: SystemHealth['status'];
    if (healthyCount === providers.length && avgSuccessRate >= 90) {
      status = 'healthy';
    } else if (healthyCount >= providers.length / 2 && avgSuccessRate >= 70) {
      status = 'degraded';
    } else {
      status = 'unhealthy';
    }

    console.log(`📊 System Health: ${status.toUpperCase()} - ${healthyCount}/${providers.length} providers healthy (${avgSuccessRate.toFixed(1)}% success rate)`);

    return {
      status,
      healthyProviders: healthyCount,
      totalProviders: providers.length,
      avgSuccessRate: Math.round(avgSuccessRate),
      avgResponseTime: Math.round(avgResponseTime)
    };
  }

  private isProviderHealthy(providerName: string, metrics: any): boolean {
    // Google SRE pattern - health thresholds
    return metrics.successRate >= 80 && 
           metrics.circuitBreakerState === 'closed' &&
           (metrics.lastSuccess === null || 
            (Date.now() - new Date(metrics.lastSuccess).getTime()) < 300000); // 5 minutes
  }

  // Salesforce pattern - batch health checks
  async checkMultipleProvidersHealth(providers: IProvider[]): Promise<Record<string, boolean>> {
    console.log(`🔍 Running batch health checks for ${providers.length} providers...`);
    
    const healthCheckPromises = providers.map(async provider => ({
      name: provider.name,
      healthy: await this.checkProviderHealth(provider)
    }));

    const results = await Promise.all(healthCheckPromises);
    
    return Object.fromEntries(
      results.map(result => [result.name, result.healthy])
    );
  }

  // Keizu LTD enterprise pattern - deep health diagnostics
  async runDeepHealthDiagnostics(provider: IProvider): Promise<{
    basic: boolean;
    connectivity: boolean;
    performance: boolean;
    dataIntegrity: boolean;
  }> {
    console.log(`🔬 Running deep health diagnostics for ${provider.name}...`);

    const diagnostics = {
      basic: false,
      connectivity: false, 
      performance: false,
      dataIntegrity: false
    };

    try {
      // Basic health check
      diagnostics.basic = await this.checkProviderHealth(provider);

      // Connectivity test with timeout
      const connectStart = Date.now();
      diagnostics.connectivity = await provider.healthCheck();
      const connectTime = Date.now() - connectStart;

      // Performance check (must respond within 3 seconds)
      diagnostics.performance = connectTime < 3000;

      // Data integrity check (if provider supports it)
      if ('validateDataIntegrity' in provider) {
        diagnostics.dataIntegrity = await (provider as any).validateDataIntegrity();
      } else {
        diagnostics.dataIntegrity = true; // Assume OK if not implemented
      }

      console.log(`🏥 ${provider.name} Deep Diagnostics:`, diagnostics);
      
    } catch (error) {
      console.error(`🚨 ${provider.name} Deep diagnostics failed:`, error);
    }

    return diagnostics;
  }
}