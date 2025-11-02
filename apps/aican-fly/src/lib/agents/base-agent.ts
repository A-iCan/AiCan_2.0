/**
 * Enterprise Base Agent - Salesforce-style architecture patterns
 * Following Google SRE and Microsoft TypeScript best practices
 */

import { z } from "zod";
import type { AgentConfig, AgentResponse, AgentError } from "@/src/types/agents";

export const BaseAgentConfigSchema = z.object({
  environment: z.enum(['development', 'staging', 'production']).default('production'),
  logging_level: z.enum(['debug', 'info', 'warn', 'error']).default('info'),
  timeout_ms: z.number().positive().default(30000),
  max_retries: z.number().min(0).max(10).default(3),
});

export abstract class BaseAgent {
  protected readonly config: AgentConfig;
  protected readonly startTime: number;
  
  constructor(config: Partial<AgentConfig> = {}) {
    this.config = BaseAgentConfigSchema.parse(config);
    this.startTime = Date.now();
  }

  protected abstract getAgentId(): string;

  protected createResponse<T>(
    success: boolean, 
    data?: T, 
    error?: string
  ): AgentResponse<T> {
    return {
      success,
      data,
      error,
      timestamp: new Date().toISOString(),
      execution_time_ms: Date.now() - this.startTime,
      agent_id: this.getAgentId()
    };
  }

  protected handleError(error: unknown): AgentError {
    if (error instanceof Error) {
      return new AgentError(error.message, 'AGENT_ERROR', 'high');
    }
    return new AgentError('Unknown error', 'UNKNOWN_ERROR', 'medium');
  }

  protected async withRetry<T>(
    operation: () => Promise<T>,
    retries: number = this.config.max_retries
  ): Promise<T> {
    let lastError: Error;
    
    for (let attempt = 0; attempt <= retries; attempt++) {
      try {
        return await operation();
      } catch (error) {
        lastError = error instanceof Error ? error : new Error('Unknown error');
        
        if (attempt === retries) {
          throw lastError;
        }
        
        // Exponential backoff
        const delay = Math.min(1000 * Math.pow(2, attempt), 10000);
        await new Promise(resolve => setTimeout(resolve, delay));
      }
    }
    
    throw lastError!;
  }

  protected log(level: 'debug' | 'info' | 'warn' | 'error', message: string, context?: Record<string, unknown>): void {
    const levels = { debug: 0, info: 1, warn: 2, error: 3 };
    const configLevel = levels[this.config.logging_level];
    const messageLevel = levels[level];
    
    if (messageLevel >= configLevel) {
      const logEntry = {
        timestamp: new Date().toISOString(),
        level,
        agent: this.getAgentId(),
        message,
        context
      };
      
      console.log(JSON.stringify(logEntry));
    }
  }

  public async healthCheck(): Promise<AgentResponse<{ status: string }>> {
    try {
      const status = await this.performHealthCheck();
      return this.createResponse(true, { status });
    } catch (error) {
      const agentError = this.handleError(error);
      return this.createResponse(false, undefined, agentError.message);
    }
  }

  protected async performHealthCheck(): Promise<string> {
    return 'healthy';
  }
}

// Factory pattern for agent creation
export class AgentFactory {
  private static instances = new Map<string, BaseAgent>();

  static create<T extends BaseAgent>(
    AgentClass: new (config?: Partial<AgentConfig>) => T,
    config?: Partial<AgentConfig>
  ): T {
    const key = AgentClass.name + JSON.stringify(config || {});
    
    if (!this.instances.has(key)) {
      this.instances.set(key, new AgentClass(config));
    }
    
    return this.instances.get(key) as T;
  }

  static clearInstances(): void {
    this.instances.clear();
  }
}