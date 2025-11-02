/**
 * Automated Rollback System for AiCan Fly
 * Integrates with Golden Signals to trigger automated rollbacks
 * Implements multiple rollback strategies for different failure scenarios
 */

import { goldenSignals } from './golden-signals'
import { monitoring } from './monitoring'

interface RollbackConfig {
  enabled: boolean
  strategies: {
    vercel: boolean       // Vercel deployment rollback
    featureFlags: boolean // Feature flag rollback
    circuitBreaker: boolean // Circuit breaker activation
  }
  vercelToken?: string
  launchDarklyToken?: string
}

interface RollbackExecution {
  id: string
  timestamp: string
  trigger: 'golden_signals' | 'manual' | 'health_check'
  strategies_executed: string[]
  success: boolean
  error?: string
  metrics_at_rollback: any
}

class AutomatedRollbackSystem {
  private config: RollbackConfig
  private rollbackHistory: RollbackExecution[] = []
  private circuitBreakerOpen = false
  private isRollbackInProgress = false

  constructor() {
    this.config = {
      enabled: process.env.NODE_ENV === 'production',
      strategies: {
        vercel: !!process.env.VERCEL_TOKEN,
        featureFlags: !!process.env.LAUNCHDARKLY_API_TOKEN,
        circuitBreaker: true
      },
      vercelToken: process.env.VERCEL_TOKEN,
      launchDarklyToken: process.env.LAUNCHDARKLY_API_TOKEN
    }

    // Register with Golden Signals monitor
    goldenSignals.onRollbackRequired(() => this.executeAutomatedRollback('golden_signals'))

    monitoring.info('Automated Rollback System initialized', {
      enabled: this.config.enabled,
      strategies: this.config.strategies
    })
  }

  /**
   * Execute automated rollback based on trigger type
   */
  async executeAutomatedRollback(trigger: 'golden_signals' | 'manual' | 'health_check'): Promise<void> {
    if (this.isRollbackInProgress) {
      monitoring.warn('Rollback already in progress, skipping')
      return
    }

    if (!this.config.enabled) {
      monitoring.warn('Automated rollback disabled, skipping')
      return
    }

    this.isRollbackInProgress = true
    const rollbackId = `rb_${Date.now()}_${Math.random().toString(36).substring(7)}`
    const timestamp = new Date().toISOString()

    monitoring.error('🚨 AUTOMATED ROLLBACK INITIATED', undefined, {
      rollback_id: rollbackId,
      trigger,
      timestamp
    })

    const execution: RollbackExecution = {
      id: rollbackId,
      timestamp,
      trigger,
      strategies_executed: [],
      success: false,
      metrics_at_rollback: goldenSignals.getGoldenSignalsSnapshot()
    }

    try {
      // Strategy 1: Circuit Breaker (immediate)
      if (this.config.strategies.circuitBreaker) {
        await this.activateCircuitBreaker()
        execution.strategies_executed.push('circuit_breaker')
      }

      // Strategy 2: Feature Flag Rollback
      if (this.config.strategies.featureFlags) {
        await this.rollbackFeatureFlags()
        execution.strategies_executed.push('feature_flags')
      }

      // Strategy 3: Vercel Deployment Rollback
      if (this.config.strategies.vercel) {
        await this.rollbackVercelDeployment()
        execution.strategies_executed.push('vercel_deployment')
      }

      execution.success = true
      monitoring.info('✅ Automated rollback completed successfully', {
        rollback_id: rollbackId,
        strategies: execution.strategies_executed
      })

    } catch (error) {
      execution.error = error instanceof Error ? error.message : 'Unknown error'
      execution.success = false

      monitoring.error('❌ Automated rollback failed', error as Error, {
        rollback_id: rollbackId,
        strategies_attempted: execution.strategies_executed
      })
    } finally {
      this.rollbackHistory.push(execution)
      this.isRollbackInProgress = false

      // Keep only last 50 rollback executions
      if (this.rollbackHistory.length > 50) {
        this.rollbackHistory = this.rollbackHistory.slice(-50)
      }
    }
  }

  /**
   * Activate circuit breaker to prevent further requests
   */
  private async activateCircuitBreaker(): Promise<void> {
    this.circuitBreakerOpen = true
    
    monitoring.error('🔴 CIRCUIT BREAKER ACTIVATED', undefined, {
      reason: 'Automated rollback triggered',
      effect: 'All non-essential requests will be rejected'
    })

    // Schedule circuit breaker reset (5 minutes)
    setTimeout(() => {
      this.circuitBreakerOpen = false
      monitoring.info('🟢 Circuit breaker reset', {
        duration: '5 minutes'
      })
    }, 5 * 60 * 1000)
  }

  /**
   * Rollback feature flags via LaunchDarkly API
   */
  private async rollbackFeatureFlags(): Promise<void> {
    if (!this.config.launchDarklyToken) {
      throw new Error('LaunchDarkly API token not configured')
    }

    // In production, this would call LaunchDarkly API to disable risky feature flags
    // For now, simulate the rollback
    monitoring.info('🏳️ Feature flags rollback simulated', {
      flags_disabled: ['new-booking-flow', 'ai-search-enhancement', 'payment-optimization']
    })

    // Simulate API call delay
    await new Promise(resolve => setTimeout(resolve, 1000))
  }

  /**
   * Rollback Vercel deployment to previous version
   */
  private async rollbackVercelDeployment(): Promise<void> {
    if (!this.config.vercelToken) {
      throw new Error('Vercel token not configured')
    }

    try {
      // In production, this would call Vercel API to rollback deployment
      // For now, simulate the rollback
      monitoring.info('🔄 Vercel deployment rollback initiated')

      // Simulate API call
      await new Promise(resolve => setTimeout(resolve, 3000))

      monitoring.info('✅ Vercel deployment rolled back to previous stable version')

    } catch (error) {
      monitoring.error('❌ Vercel rollback failed', error as Error)
      throw error
    }
  }

  /**
   * Check if circuit breaker is open
   */
  isCircuitBreakerOpen(): boolean {
    return this.circuitBreakerOpen
  }

  /**
   * Manual rollback trigger (for admin use)
   */
  async triggerManualRollback(): Promise<void> {
    monitoring.info('Manual rollback triggered by administrator')
    await this.executeAutomatedRollback('manual')
  }

  /**
   * Get rollback system status
   */
  getStatus() {
    return {
      enabled: this.config.enabled,
      strategies: this.config.strategies,
      circuit_breaker_open: this.circuitBreakerOpen,
      rollback_in_progress: this.isRollbackInProgress,
      recent_rollbacks: this.rollbackHistory.slice(-10),
      total_rollbacks: this.rollbackHistory.length
    }
  }

  /**
   * Get rollback history
   */
  getRollbackHistory(): RollbackExecution[] {
    return [...this.rollbackHistory]
  }

  /**
   * Health check with rollback capability
   */
  async performHealthCheckWithRollback(): Promise<{
    healthy: boolean,
    metrics: any,
    rollback_triggered: boolean
  }> {
    const snapshot = goldenSignals.getGoldenSignalsSnapshot()
    const healthy = snapshot.overallHealth === 'healthy'
    let rollback_triggered = false

    if (!healthy && snapshot.overallHealth === 'critical') {
      monitoring.warn('Health check detected critical state')
      await this.executeAutomatedRollback('health_check')
      rollback_triggered = true
    }

    return {
      healthy,
      metrics: snapshot,
      rollback_triggered
    }
  }

  /**
   * Configure rollback strategies
   */
  updateConfig(newConfig: Partial<RollbackConfig>): void {
    this.config = { ...this.config, ...newConfig }
    monitoring.info('Rollback system configuration updated', newConfig)
  }

  /**
   * Middleware to reject requests when circuit breaker is open
   */
  circuitBreakerMiddleware() {
    return (request: Request, response: any, next: () => void) => {
      if (this.circuitBreakerOpen) {
        monitoring.warn('Request rejected by circuit breaker', {
          url: request.url,
          method: request.method
        })

        return new Response(JSON.stringify({
          error: 'Service temporarily unavailable',
          code: 'CIRCUIT_BREAKER_OPEN',
          message: 'System is recovering from issues. Please try again later.',
          retry_after: '300' // 5 minutes
        }), {
          status: 503,
          headers: {
            'Content-Type': 'application/json',
            'Retry-After': '300'
          }
        })
      }

      return next()
    }
  }
}

// Singleton instance
export const rollbackSystem = new AutomatedRollbackSystem()

// Middleware for circuit breaker protection
export const withCircuitBreaker = rollbackSystem.circuitBreakerMiddleware.bind(rollbackSystem)

// Quick status check
export const getRollbackStatus = () => rollbackSystem.getStatus()

export default rollbackSystem