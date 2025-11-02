/**
 * Claude Manager Agent - LLM Operations Management
 * Enterprise-grade Claude API management with intelligent routing and optimization
 * Following patterns from Google, AWS, Microsoft, Salesforce
 */

import { EventEmitter } from 'events';
import { CircuitBreaker } from '../circuit';
import { withRetry } from '../retry';

export interface ClaudeConfig {
  apiKey: string;
  baseUrl: string;
  model: string;
  maxTokens: number;
  temperature: number;
  timeout: number;
  maxRetries: number;
}

export interface ClaudeRequest {
  id: string;
  prompt: string;
  system?: string;
  maxTokens?: number;
  temperature?: number;
  stop?: string[];
  metadata?: Record<string, any>;
}

export interface ClaudeResponse {
  id: string;
  content: string;
  model: string;
  usage: {
    inputTokens: number;
    outputTokens: number;
    totalTokens: number;
  };
  finishReason: string;
  responseTime: number;
  timestamp: Date;
}

export interface ClaudeMetrics {
  total_requests: number;
  successful_requests: number;
  failed_requests: number;
  avg_response_time: number;
  total_input_tokens: number;
  total_output_tokens: number;
  success_rate: number;
  requests_per_minute: number;
  circuit_breaker_state: string;
  last_request: Date | null;
}

export class ClaudeManagerAgent extends EventEmitter {
  private circuitBreaker: CircuitBreaker;
  private metrics: ClaudeMetrics;
  private requestHistory: Array<{ timestamp: Date; success: boolean; responseTime: number }> = [];
  private rateLimitQueue: ClaudeRequest[] = [];
  private isProcessingQueue = false;

  constructor(private config: ClaudeConfig) {
    super();
    
    this.circuitBreaker = new CircuitBreaker({
      failureThreshold: 3,
      cooldownMs: 30_000,
      halfOpenMax: 2
    });

    this.metrics = {
      total_requests: 0,
      successful_requests: 0,
      failed_requests: 0,
      avg_response_time: 0,
      total_input_tokens: 0,
      total_output_tokens: 0,
      success_rate: 100,
      requests_per_minute: 0,
      circuit_breaker_state: 'closed',
      last_request: null
    };

    this.startQueueProcessor();
    this.startMetricsUpdater();
  }

  /**
   * Execute Claude request with enterprise-grade error handling and monitoring
   */
  async executeRequest(request: ClaudeRequest): Promise<ClaudeResponse> {
    console.log(`🤖 Claude request: ${request.id} (${request.prompt.length} chars)`);
    
    return await this.circuitBreaker.exec(async () => {
      return await withRetry(async () => {
        const startTime = Date.now();
        
        try {
          // Add to rate limit queue
          this.rateLimitQueue.push(request);
          
          // Wait for queue processing
          const response = await this.processQueuedRequest(request);
          
          const responseTime = Date.now() - startTime;
          
          // Update metrics
          this.updateMetrics({
            success: true,
            responseTime,
            inputTokens: this.estimateTokens(request.prompt + (request.system || '')),
            outputTokens: this.estimateTokens(response.content)
          });

          this.emit('request:success', request, response);
          
          console.log(`✅ Claude response: ${request.id} (${responseTime}ms, ${response.usage.totalTokens} tokens)`);
          
          return response;
          
        } catch (error) {
          const responseTime = Date.now() - startTime;
          
          this.updateMetrics({
            success: false,
            responseTime,
            inputTokens: 0,
            outputTokens: 0
          });

          this.emit('request:error', request, error);
          
          console.error(`❌ Claude error: ${request.id} - ${error}`);
          throw error;
        }
      }, { 
        retries: this.config.maxRetries, 
        baseMs: 1000
      });
    });
  }

  /**
   * Process queued request with rate limiting
   */
  private async processQueuedRequest(request: ClaudeRequest): Promise<ClaudeResponse> {
    // Wait for request to be processed by queue
    return new Promise((resolve, reject) => {
      const checkQueue = () => {
        const index = this.rateLimitQueue.findIndex(r => r.id === request.id);
        if (index === -1) {
          // Request was processed, check for response
          this.once(`response:${request.id}`, resolve);
          this.once(`error:${request.id}`, reject);
        } else {
          // Still in queue, check again
          setTimeout(checkQueue, 100);
        }
      };
      
      checkQueue();
    });
  }

  /**
   * Queue processor with rate limiting (respects Claude API limits)
   */
  private startQueueProcessor(): void {
    this.isProcessingQueue = true;
    
    const processNext = async () => {
      if (this.rateLimitQueue.length === 0) {
        setTimeout(processNext, 100);
        return;
      }

      const request = this.rateLimitQueue.shift()!;
      
      try {
        const response = await this.sendToClaudeAPI(request);
        this.emit(`response:${request.id}`, response);
        
      } catch (error) {
        this.emit(`error:${request.id}`, error);
      }

      // Rate limiting: respect Claude API limits (adjust based on your tier)
      await this.sleep(100); // 100ms between requests
      
      setTimeout(processNext, 0);
    };

    processNext();
  }

  /**
   * Send request to Claude API
   */
  private async sendToClaudeAPI(request: ClaudeRequest): Promise<ClaudeResponse> {
    const payload = {
      model: this.config.model,
      max_tokens: request.maxTokens || this.config.maxTokens,
      temperature: request.temperature !== undefined ? request.temperature : this.config.temperature,
      messages: [
        ...(request.system ? [{ role: 'system', content: request.system }] : []),
        { role: 'user', content: request.prompt }
      ],
      ...(request.stop && { stop: request.stop })
    };

    const response = await fetch(`${this.config.baseUrl}/messages`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${this.config.apiKey}`,
        'Content-Type': 'application/json',
        'Claude-Version': '2024-06-01'
      },
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(this.config.timeout)
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Claude API error: ${response.status} ${errorText}`);
    }

    const data = await response.json();
    
    return {
      id: request.id,
      content: data.content[0]?.text || '',
      model: data.model,
      usage: {
        inputTokens: data.usage?.input_tokens || 0,
        outputTokens: data.usage?.output_tokens || 0,
        totalTokens: (data.usage?.input_tokens || 0) + (data.usage?.output_tokens || 0)
      },
      finishReason: data.stop_reason || 'unknown',
      responseTime: 0, // Will be set by caller
      timestamp: new Date()
    };
  }

  /**
   * Intelligent prompt optimization for better Claude performance
   */
  optimizePrompt(originalPrompt: string, context?: {
    taskType: 'code' | 'analysis' | 'creative' | 'reasoning';
    complexity: 'simple' | 'medium' | 'complex';
    outputFormat: 'text' | 'json' | 'code' | 'markdown';
  }): string {
    let optimizedPrompt = originalPrompt;

    if (context) {
      // Add context-specific instructions
      const instructions: string[] = [];
      
      if (context.taskType === 'code') {
        instructions.push('Focus on clean, production-ready code with proper error handling.');
      } else if (context.taskType === 'analysis') {
        instructions.push('Provide structured analysis with clear reasoning and evidence.');
      }

      if (context.outputFormat === 'json') {
        instructions.push('Return response in valid JSON format only.');
      } else if (context.outputFormat === 'code') {
        instructions.push('Return only the requested code without explanations.');
      }

      if (instructions.length > 0) {
        optimizedPrompt = `${instructions.join(' ')}\n\n${originalPrompt}`;
      }
    }

    // Token optimization: truncate if too long
    const estimatedTokens = this.estimateTokens(optimizedPrompt);
    if (estimatedTokens > this.config.maxTokens * 0.7) { // Leave room for response
      console.warn(`⚠️  Prompt too long (${estimatedTokens} tokens), truncating...`);
      const targetLength = Math.floor(optimizedPrompt.length * 0.7);
      optimizedPrompt = optimizedPrompt.substring(0, targetLength) + '...';
    }

    return optimizedPrompt;
  }

  /**
   * Batch processing for multiple requests
   */
  async executeBatch(requests: ClaudeRequest[], options?: {
    maxConcurrency?: number;
    failFast?: boolean;
  }): Promise<Array<ClaudeResponse | Error>> {
    const maxConcurrency = options?.maxConcurrency || 3;
    const failFast = options?.failFast ?? false;

    console.log(`🔄 Processing batch of ${requests.length} Claude requests (max concurrency: ${maxConcurrency})`);

    const results: Array<ClaudeResponse | Error> = [];
    
    for (let i = 0; i < requests.length; i += maxConcurrency) {
      const batch = requests.slice(i, i + maxConcurrency);
      
      const batchPromises = batch.map(async request => {
        try {
          return await this.executeRequest(request);
        } catch (error) {
          if (failFast) throw error;
          return error instanceof Error ? error : new Error(String(error));
        }
      });

      const batchResults = await Promise.all(batchPromises);
      results.push(...batchResults);

      // Check for failures in fail-fast mode
      if (failFast && batchResults.some(result => result instanceof Error)) {
        throw new Error('Batch processing failed in fail-fast mode');
      }
    }

    const successCount = results.filter(r => !(r instanceof Error)).length;
    console.log(`✅ Batch complete: ${successCount}/${requests.length} successful`);

    return results;
  }

  /**
   * Update performance metrics
   */
  private updateMetrics(update: {
    success: boolean;
    responseTime: number;
    inputTokens: number;
    outputTokens: number;
  }): void {
    this.metrics.total_requests++;
    this.metrics.last_request = new Date();

    if (update.success) {
      this.metrics.successful_requests++;
    } else {
      this.metrics.failed_requests++;
    }

    // Update success rate
    this.metrics.success_rate = (this.metrics.successful_requests / this.metrics.total_requests) * 100;

    // Update average response time
    const totalTime = this.metrics.avg_response_time * (this.metrics.total_requests - 1);
    this.metrics.avg_response_time = (totalTime + update.responseTime) / this.metrics.total_requests;

    // Update token usage
    this.metrics.total_input_tokens += update.inputTokens;
    this.metrics.total_output_tokens += update.outputTokens;

    // Add to request history (keep last 100 requests)
    this.requestHistory.push({
      timestamp: new Date(),
      success: update.success,
      responseTime: update.responseTime
    });

    if (this.requestHistory.length > 100) {
      this.requestHistory.shift();
    }

    // Update circuit breaker state
    this.metrics.circuit_breaker_state = this.circuitBreaker.state();
  }

  /**
   * Start metrics updater for real-time statistics
   */
  private startMetricsUpdater(): void {
    setInterval(() => {
      // Calculate requests per minute based on recent history
      const oneMinuteAgo = new Date(Date.now() - 60000);
      const recentRequests = this.requestHistory.filter(req => req.timestamp > oneMinuteAgo);
      this.metrics.requests_per_minute = recentRequests.length;

      this.emit('metrics:updated', this.metrics);
    }, 10000); // Update every 10 seconds
  }

  /**
   * Get current performance metrics
   */
  getMetrics(): ClaudeMetrics {
    return { ...this.metrics };
  }

  /**
   * Health check for Claude service
   */
  async healthCheck(): Promise<boolean> {
    try {
      const testRequest: ClaudeRequest = {
        id: `health-check-${Date.now()}`,
        prompt: 'Say "healthy" if you can respond.',
        maxTokens: 10
      };

      const response = await this.executeRequest(testRequest);
      return response.content.toLowerCase().includes('healthy');
      
    } catch (error) {
      console.error('Claude health check failed:', error);
      return false;
    }
  }

  /**
   * Estimate token count (rough approximation)
   */
  private estimateTokens(text: string): number {
    // Rough estimation: 1 token ≈ 4 characters
    return Math.ceil(text.length / 4);
  }

  /**
   * Utility sleep function
   */
  private sleep(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  /**
   * Shutdown Claude manager gracefully
   */
  async shutdown(): Promise<void> {
    console.log('🛑 Shutting down Claude Manager Agent...');
    this.isProcessingQueue = false;
    
    // Wait for pending requests to complete (max 30 seconds)
    const timeout = 30000;
    const start = Date.now();
    
    while (this.rateLimitQueue.length > 0 && (Date.now() - start) < timeout) {
      await this.sleep(1000);
    }
    
    console.log('✅ Claude Manager Agent shutdown complete');
  }
}