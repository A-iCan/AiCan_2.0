/**
 * Circuit Breaker Service - SOLID Single Responsibility Principle
 * Netflix Hystrix Pattern Implementation
 */

import {ICircuitBreaker, CircuitBreakerState} from '../interfaces/IProvider';

interface CircuitBreakerConfig {
  failureThreshold: number;
  cooldownMs: number;
  halfOpenMax: number;
  timeoutMs?: number;
}

export class CircuitBreakerService implements ICircuitBreaker {
  private state: CircuitBreakerState = CircuitBreakerState.CLOSED;
  private failureCount = 0;
  private successCount = 0;
  private lastFailureTime = 0;
  private halfOpenAttempts = 0;

  constructor(private readonly config: CircuitBreakerConfig) {
    console.log('🔌 CircuitBreakerService initialized - Netflix Hystrix pattern');
  }

  async execute<T>(operation: () => Promise<T>): Promise<T> {
    // Check if circuit should transition from OPEN to HALF_OPEN
    if (this.state === CircuitBreakerState.OPEN) {
      if (Date.now() - this.lastFailureTime >= this.config.cooldownMs) {
        console.log('🔄 Circuit Breaker: Transitioning to HALF_OPEN');
        this.state = CircuitBreakerState.HALF_OPEN;
        this.halfOpenAttempts = 0;
      } else {
        throw new Error('Circuit breaker is OPEN - operation rejected');
      }
    }

    // Reject if HALF_OPEN and exceeded max attempts
    if (this.state === CircuitBreakerState.HALF_OPEN && 
        this.halfOpenAttempts >= this.config.halfOpenMax) {
      throw new Error('Circuit breaker HALF_OPEN max attempts exceeded');
    }

    try {
      // Execute operation with optional timeout
      let result: T;
      
      if (this.config.timeoutMs) {
        result = await Promise.race([
          operation(),
          new Promise<never>((_, reject) => 
            setTimeout(() => reject(new Error('Operation timeout')), this.config.timeoutMs!)
          )
        ]);
      } else {
        result = await operation();
      }

      // Handle success
      this.handleSuccess();
      return result;

    } catch (error) {
      // Handle failure
      this.handleFailure();
      throw error;
    }
  }

  getState(): CircuitBreakerState {
    return this.state;
  }

  getMetrics(): {
    state: CircuitBreakerState;
    failureCount: number;
    successCount: number;
    failureRate: number;
    lastFailureTime: number;
    halfOpenAttempts: number;
  } {
    const totalAttempts = this.failureCount + this.successCount;
    const failureRate = totalAttempts > 0 ? (this.failureCount / totalAttempts) * 100 : 0;

    return {
      state: this.state,
      failureCount: this.failureCount,
      successCount: this.successCount,
      failureRate: Math.round(failureRate),
      lastFailureTime: this.lastFailureTime,
      halfOpenAttempts: this.halfOpenAttempts
    };
  }

  // Manual circuit breaker control
  forceOpen(): void {
    console.log('🚨 Circuit Breaker: Forced OPEN');
    this.state = CircuitBreakerState.OPEN;
    this.lastFailureTime = Date.now();
  }

  forceClosed(): void {
    console.log('✅ Circuit Breaker: Forced CLOSED');
    this.state = CircuitBreakerState.CLOSED;
    this.failureCount = 0;
    this.halfOpenAttempts = 0;
  }

  reset(): void {
    console.log('🔄 Circuit Breaker: Reset to initial state');
    this.state = CircuitBreakerState.CLOSED;
    this.failureCount = 0;
    this.successCount = 0;
    this.lastFailureTime = 0;
    this.halfOpenAttempts = 0;
  }

  private handleSuccess(): void {
    this.successCount++;

    if (this.state === CircuitBreakerState.HALF_OPEN) {
      console.log('✅ Circuit Breaker: HALF_OPEN success - transitioning to CLOSED');
      this.state = CircuitBreakerState.CLOSED;
      this.failureCount = 0;
      this.halfOpenAttempts = 0;
    }
  }

  private handleFailure(): void {
    this.failureCount++;
    this.lastFailureTime = Date.now();

    if (this.state === CircuitBreakerState.HALF_OPEN) {
      this.halfOpenAttempts++;
      console.log(`❌ Circuit Breaker: HALF_OPEN failure (${this.halfOpenAttempts}/${this.config.halfOpenMax})`);
      
      if (this.halfOpenAttempts >= this.config.halfOpenMax) {
        console.log('🚨 Circuit Breaker: HALF_OPEN failed - back to OPEN');
        this.state = CircuitBreakerState.OPEN;
      }
    } else if (this.state === CircuitBreakerState.CLOSED) {
      if (this.failureCount >= this.config.failureThreshold) {
        console.log(`🚨 Circuit Breaker: Failure threshold reached (${this.failureCount}/${this.config.failureThreshold}) - transitioning to OPEN`);
        this.state = CircuitBreakerState.OPEN;
      }
    }
  }

  // AWS pattern - health check for circuit breaker itself
  isHealthy(): boolean {
    return this.state === CircuitBreakerState.CLOSED || 
           (this.state === CircuitBreakerState.HALF_OPEN && this.halfOpenAttempts < this.config.halfOpenMax);
  }

  // Google SRE pattern - error budget calculation
  getErrorBudget(): {
    budgetRemaining: number;
    budgetUsed: number;
    budgetPercentage: number;
  } {
    const totalAttempts = this.failureCount + this.successCount;
    const allowedFailures = Math.floor(totalAttempts * 0.1); // 10% error budget
    const budgetUsed = this.failureCount;
    const budgetRemaining = Math.max(0, allowedFailures - budgetUsed);
    const budgetPercentage = totalAttempts > 0 ? (budgetRemaining / allowedFailures) * 100 : 100;

    return {
      budgetRemaining,
      budgetUsed,
      budgetPercentage: Math.round(budgetPercentage)
    };
  }
}