/**
 * Provider Orchestrator - SOLID Dependency Inversion Principle
 * Microsoft Azure Service Bus Pattern with Dependency Injection
 * Following enterprise patterns from Google, AWS, Microsoft, Salesforce
 */

import {IProvider, IProviderFactory, IMetricsCollector, IHealthChecker, ICircuitBreaker, SearchQuery, Itinerary, SystemHealth, ProviderConfig, ProviderType} from '../interfaces/IProvider';

// Re-export types for external consumption
export type {ProviderConfig, ProviderType};

export class ProviderOrchestrator {
  private providers: Map<string, IProvider> = new Map();

  constructor(
    private readonly providerFactory: IProviderFactory,
    private readonly metricsCollector: IMetricsCollector,
    private readonly healthChecker: IHealthChecker,
    private readonly circuitBreaker: ICircuitBreaker
  ) {
    console.log('🎼 ProviderOrchestrator initialized - Microsoft Azure Service Bus pattern with DI');
  }

  /**
   * Add providers using the factory - SOLID Open/Closed Principle
   */
  addProvider(provider: IProvider): void {
    this.providers.set(provider.name, provider);
    console.log(`✅ Added provider: ${provider.name}`);
  }

  /**
   * Remove provider - SOLID Single Responsibility 
   */
  removeProvider(providerName: string): boolean {
    const removed = this.providers.delete(providerName);
    if (removed) {
      console.log(`➖ Removed provider: ${providerName}`);
    }
    return removed;
  }

  /**
   * Initialize multiple providers from configurations
   * Microsoft pattern - batch initialization with error handling
   */
  initializeProvidersFromConfigs(configs: Array<{name: string, provider: IProvider}>): void {
    let successCount = 0;
    const errors: string[] = [];

    for (const config of configs) {
      try {
        this.addProvider(config.provider);
        successCount++;
      } catch (error) {
        const errorMsg = `Failed to initialize ${config.name}: ${(error as Error).message}`;
        errors.push(errorMsg);
        console.error(`❌ ${errorMsg}`);
      }
    }

    if (errors.length > 0) {
      console.warn(`⚠️ Provider initialization completed with ${errors.length} errors`);
    }

    console.log(`📊 Successfully initialized ${successCount}/${configs.length} providers`);
  }

  /**
   * Execute intelligent multi-provider search with arrival-first optimization
   * SOLID Single Responsibility - delegates to injected services
   */
  async search(query: SearchQuery): Promise<Itinerary[]> {
    console.log(`🔍 Starting multi-provider search for ${query.origin} → ${query.destination}`);
    
    return await this.circuitBreaker.execute(async () => {
      const startTime = Date.now();
      
      // Get healthy providers using injected health checker
      const healthyProviders = await this.getHealthyProviders();
      
      if (healthyProviders.length === 0) {
        throw new Error('No healthy providers available for search');
      }

      console.log(`⚡ Using ${healthyProviders.length} healthy providers: ${healthyProviders.map(p => p.name).join(', ')}`);

      // Execute searches in parallel with individual error handling
      const searchPromises = healthyProviders.map(provider => 
        this.searchWithProvider(provider, query, startTime)
      );

      // Wait for all providers to complete (or fail)
      const results = await Promise.allSettled(searchPromises);
      
      // Process results and update metrics using injected service
      const allItineraries: Itinerary[] = [];
      
      results.forEach((result, index) => {
        const provider = healthyProviders[index];
        const responseTime = Date.now() - startTime;
        
        if (result.status === 'fulfilled') {
          const itineraries = result.value;
          allItineraries.push(...itineraries);
          
          // Use injected metrics collector
          this.metricsCollector.recordLatency(provider.name, responseTime);
          this.metricsCollector.recordSuccess(provider.name);
          this.metricsCollector.updateResultsCount(provider.name, itineraries.length);
          
          console.log(`✅ ${provider.name}: ${itineraries.length} results in ${responseTime}ms`);
        } else {
          // Use injected metrics collector
          this.metricsCollector.recordLatency(provider.name, responseTime);
          this.metricsCollector.recordFailure(provider.name, new Error(result.reason));
          this.metricsCollector.updateResultsCount(provider.name, 0);
          
          console.error(`❌ ${provider.name}: ${result.reason}`);
        }
      });

      // Deduplicate and optimize results by arrival time
      const optimizedResults = this.optimizeByArrival(allItineraries, query);
      
      console.log(`🎯 Search complete: ${allItineraries.length} total results, ${optimizedResults.length} optimized for arrival`);
      
      return optimizedResults;
    });
  }

  /**
   * Search with individual provider including error handling and timeout
   * AWS Lambda pattern - timeout enforcement
   */
  private async searchWithProvider(provider: IProvider, query: SearchQuery, startTime: number): Promise<Itinerary[]> {
    const timeout = 15000; // 15 second timeout per provider
    const searchStart = Date.now();
    
    try {
      const result = await Promise.race([
        provider.search(query),
        new Promise<never>((_, reject) => 
          setTimeout(() => reject(new Error(`${provider.name} search timeout`)), timeout)
        )
      ]);

      const searchDuration = Date.now() - searchStart;
      this.metricsCollector.recordLatency(provider.name, searchDuration);
      
      return result;
    } catch (error) {
      const searchDuration = Date.now() - searchStart;
      this.metricsCollector.recordLatency(provider.name, searchDuration);
      throw error;
    }
  }

  /**
   * Get providers that are healthy and available for search
   * Uses injected health checker service - SOLID Dependency Inversion
   */
  private async getHealthyProviders(): Promise<IProvider[]> {
    const providers = Array.from(this.providers.values());
    
    if (providers.length === 0) {
      console.warn('⚠️ No providers registered for health checking');
      return [];
    }

    // Use injected health checker for batch health checks
    const healthResults = await this.healthChecker.checkMultipleProvidersHealth(providers);
    
    const healthyProviders = providers.filter(provider => healthResults[provider.name] === true);
    
    console.log(`🏥 Health check complete: ${healthyProviders.length}/${providers.length} providers healthy`);
    
    return healthyProviders;
  }

  /**
   * Optimize results by arrival time constraints
   * Implements intelligent filtering and sorting for arrival-first use case
   */
  private optimizeByArrival(itineraries: Itinerary[], query: SearchQuery): Itinerary[] {
    let filtered = itineraries;

    // Filter by arrival time if constraint specified
    if (query.arriveByUTC) {
      const arriveBy = new Date(query.arriveByUTC).getTime();
      filtered = filtered.filter(itinerary => {
        const arrivalTime = new Date(itinerary.arrivesByUTC).getTime();
        return arrivalTime <= arriveBy;
      });
    }

    // Filter by duration constraints
    if (query.minDurationMins) {
      filtered = filtered.filter(itinerary => 
        itinerary.totalDurationMins >= query.minDurationMins!
      );
    }

    if (query.maxDurationMins) {
      filtered = filtered.filter(itinerary => 
        itinerary.totalDurationMins <= query.maxDurationMins!
      );
    }

    // Deduplicate by flight numbers and times (same flight from different providers)
    const deduped = this.deduplicateFlights(filtered);

    // Sort by arrival time (earliest arrival first for arrival-first optimization)
    deduped.sort((a, b) => {
      const arrivalA = new Date(a.arrivesByUTC).getTime();
      const arrivalB = new Date(b.arrivesByUTC).getTime();
      
      // Primary sort: arrival time
      if (arrivalA !== arrivalB) {
        return arrivalA - arrivalB;
      }
      
      // Secondary sort: price (lower better)
      const priceA = a.priceUSD || 9999;
      const priceB = b.priceUSD || 9999;
      if (priceA !== priceB) {
        return priceA - priceB;
      }
      
      // Tertiary sort: duration (shorter better)
      return a.totalDurationMins - b.totalDurationMins;
    });

    // Return top results (limit to prevent overwhelming response)
    return deduped.slice(0, 50);
  }

  /**
   * Deduplicate flights that are the same across different providers
   */
  private deduplicateFlights(itineraries: Itinerary[]): Itinerary[] {
    const seen = new Set<string>();
    const deduped: Itinerary[] = [];

    for (const itinerary of itineraries) {
      // Create unique key based on flight details
      const key = itinerary.legs
        .map(leg => `${leg.flightNo}-${leg.departUTC}-${leg.arriveUTC}`)
        .join('|');

      if (!seen.has(key)) {
        seen.add(key);
        deduped.push(itinerary);
      }
    }

    return deduped;
  }

  /**
   * Get comprehensive provider performance metrics
   * Delegates to injected metrics collector - SOLID Single Responsibility
   */
  getProviderMetrics(): Record<string, any> {
    return this.metricsCollector.getAllMetrics();
  }

  /**
   * Get overall orchestrator health status
   * Uses injected health checker - SOLID Dependency Inversion
   */
  async getHealthStatus(): Promise<SystemHealth> {
    return await this.healthChecker.checkSystemHealth();
  }

  /**
   * Get individual provider health status
   */
  getProviderHealth(providerName: string): 'healthy' | 'degraded' | 'unhealthy' {
    const metrics = this.metricsCollector.getMetrics(providerName);
    
    if (metrics.successRate >= 90) {
      return 'healthy';
    } else if (metrics.successRate >= 70) {
      return 'degraded';  
    } else {
      return 'unhealthy';
    }
  }

  /**
   * Force health check on all providers
   * Uses injected health checker - SOLID Dependency Inversion  
   */
  async runHealthChecks(): Promise<Record<string, boolean>> {
    const providers = Array.from(this.providers.values());
    
    if (providers.length === 0) {
      console.warn('⚠️ No providers registered for health checks');
      return {};
    }
    
    return await this.healthChecker.checkMultipleProvidersHealth(providers);
  }

  /**
   * Get list of registered provider names
   */
  getRegisteredProviders(): string[] {
    return Array.from(this.providers.keys());
  }

  /**
   * Check if specific provider is registered
   */
  hasProvider(providerName: string): boolean {
    return this.providers.has(providerName);
  }

  /**
   * Get provider count
   */
  getProviderCount(): number {
    return this.providers.size;
  }
}