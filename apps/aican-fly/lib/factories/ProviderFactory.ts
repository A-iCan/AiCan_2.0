/**
 * Provider Factory - SOLID Open/Closed and Dependency Inversion Principles
 * AWS Service Factory Pattern 
 */

import {IProvider, IProviderFactory, ProviderType, ProviderConfig} from '../interfaces/IProvider';
import {DuffelProvider} from '../providers/duffel-provider';

export class ProviderFactory implements IProviderFactory {
  private readonly providerRegistry: Map<ProviderType, new (config: ProviderConfig) => IProvider>;

  constructor() {
    this.providerRegistry = new Map();
    this.registerProviders();
    console.log('🏭 ProviderFactory initialized - AWS Service Factory pattern');
  }

  createProvider(type: ProviderType, config: ProviderConfig): IProvider {
    const ProviderClass = this.providerRegistry.get(type);
    
    if (!ProviderClass) {
      throw new Error(`Provider type ${type} is not registered. Available types: ${Array.from(this.providerRegistry.keys()).join(', ')}`);
    }

    try {
      const provider = new ProviderClass(config);
      console.log(`✅ Created ${type} provider - ${provider.name}`);
      return provider;
    } catch (error) {
      console.error(`❌ Failed to create ${type} provider:`, error);
      throw new Error(`Failed to create ${type} provider: ${(error as Error).message}`);
    }
  }

  // Microsoft pattern - batch provider creation
  createMultipleProviders(configs: Array<{type: ProviderType, config: ProviderConfig}>): IProvider[] {
    const providers: IProvider[] = [];
    const errors: string[] = [];

    for (const {type, config} of configs) {
      try {
        const provider = this.createProvider(type, config);
        providers.push(provider);
      } catch (error) {
        const errorMsg = `Failed to create ${type}: ${(error as Error).message}`;
        errors.push(errorMsg);
        console.error(`🚨 ${errorMsg}`);
      }
    }

    if (errors.length > 0) {
      console.warn(`⚠️ Provider creation completed with ${errors.length} errors:`, errors);
    }

    console.log(`🎯 Successfully created ${providers.length}/${configs.length} providers`);
    return providers;
  }

  // Google pattern - provider registry management
  registerProvider(type: ProviderType, providerClass: new (config: ProviderConfig) => IProvider): void {
    this.providerRegistry.set(type, providerClass);
    console.log(`📝 Registered provider: ${type}`);
  }

  getAvailableProviderTypes(): ProviderType[] {
    return Array.from(this.providerRegistry.keys());
  }

  isProviderTypeSupported(type: ProviderType): boolean {
    return this.providerRegistry.has(type);
  }

  private registerProviders(): void {
    // Register available providers
    this.providerRegistry.set(ProviderType.DUFFEL, DuffelProvider as any);
    
    // Future providers can be registered here following Open/Closed Principle:
    // this.providerRegistry.set(ProviderType.AMADEUS, AmadeusProvider);
    // this.providerRegistry.set(ProviderType.SABRE, SabreProvider);
    
    console.log(`📋 Registered ${this.providerRegistry.size} provider types`);
  }

  // Salesforce pattern - provider validation
  validateProviderConfig(type: ProviderType, config: ProviderConfig): {
    valid: boolean;
    errors: string[];
  } {
    const errors: string[] = [];

    // Common validations
    if (!config.apiKey || typeof config.apiKey !== 'string') {
      errors.push('apiKey is required and must be a string');
    }

    if (!config.environment || !['test', 'production'].includes(config.environment)) {
      errors.push('environment must be either "test" or "production"');
    }

    if (typeof config.timeout !== 'number' || config.timeout <= 0) {
      errors.push('timeout must be a positive number');
    }

    if (typeof config.maxRetries !== 'number' || config.maxRetries < 0) {
      errors.push('maxRetries must be a non-negative number');
    }

    // Provider-specific validations
    switch (type) {
      case ProviderType.DUFFEL:
        if (!config.apiKey.startsWith('duffel_')) {
          errors.push('Duffel API key must start with "duffel_"');
        }
        break;
      case ProviderType.AMADEUS:
        if (!config.apiSecret) {
          errors.push('Amadeus provider requires apiSecret');
        }
        break;
      case ProviderType.SABRE:
        if (!config.clientId || !config.clientSecret) {
          errors.push('Sabre provider requires clientId and clientSecret');
        }
        break;
    }

    return {
      valid: errors.length === 0,
      errors
    };
  }

  // AWS pattern - health-aware provider creation
  async createHealthyProvider(type: ProviderType, config: ProviderConfig): Promise<IProvider> {
    const validation = this.validateProviderConfig(type, config);
    if (!validation.valid) {
      throw new Error(`Invalid provider configuration: ${validation.errors.join(', ')}`);
    }

    const provider = this.createProvider(type, config);
    
    // Perform immediate health check
    try {
      const isHealthy = await provider.healthCheck();
      if (!isHealthy) {
        console.warn(`⚠️ Provider ${provider.name} created but failed initial health check`);
      }
    } catch (error) {
      console.error(`🚨 Provider ${provider.name} created but health check threw error:`, error);
    }

    return provider;
  }
}