/**
 * Golden Signals Monitoring System for AiCan Fly
 * Implements Google SRE's Four Golden Signals with automated rollback
 * 
 * The Four Golden Signals:
 * 1. Latency: Time to process requests
 * 2. Traffic: Demand being placed on the system  
 * 3. Errors: Rate of requests that fail
 * 4. Saturation: How "full" the service is
 */

import { monitoring } from './monitoring'

interface LatencyMetrics {
  p50: number  // 50th percentile
  p95: number  // 95th percentile
  p99: number  // 99th percentile
  mean: number
  count: number
}

interface TrafficMetrics {
  requestsPerSecond: number
  totalRequests: number
  concurrentConnections: number
}

interface ErrorMetrics {
  errorRate: number      // Percentage of failed requests
  total4xx: number      // Client errors
  total5xx: number      // Server errors
  totalErrors: number   // All errors
  totalRequests: number // Total requests for rate calculation
}

interface SaturationMetrics {
  cpuUsage: number      // CPU utilization percentage
  memoryUsage: number   // Memory utilization percentage
  connectionPool: number // Connection pool utilization
  queueDepth: number    // Request queue depth
}

interface GoldenSignalsSnapshot {
  timestamp: string
  latency: LatencyMetrics
  traffic: TrafficMetrics
  errors: ErrorMetrics
  saturation: SaturationMetrics
  overallHealth: 'healthy' | 'degraded' | 'critical'
  alertsTriggered: string[]
}

interface RollbackThresholds {
  errorRate: number     // Max error rate % before rollback
  p95Latency: number    // Max P95 latency in ms before rollback
  cpuUsage: number      // Max CPU usage % before rollback
  memoryUsage: number   // Max memory usage % before rollback
  consecutiveFailures: number // Number of consecutive checks before rollback
}

class GoldenSignalsMonitor {
  private latencyBuffer: number[] = []
  private requestTimestamps: number[] = []
  private errorCounts = { total4xx: 0, total5xx: 0, totalRequests: 0 }
  private consecutiveFailures = 0
  private rollbackCallbacks: (() => Promise<void>)[] = []
  
  private readonly thresholds: RollbackThresholds = {
    errorRate: 5.0,        // 5% error rate triggers rollback
    p95Latency: 2000,      // 2 second P95 latency triggers rollback
    cpuUsage: 80,          // 80% CPU usage triggers rollback
    memoryUsage: 85,       // 85% memory usage triggers rollback
    consecutiveFailures: 3  // 3 consecutive failures triggers rollback
  }

  private readonly bufferSize = 1000 // Keep last 1000 latency measurements
  private readonly windowSize = 60 * 1000 // 1 minute window for traffic calculations

  constructor() {
    // Start continuous monitoring every 30 seconds
    setInterval(() => {
      this.checkGoldenSignalsAndRollback()
    }, 30 * 1000)

    // Cleanup old data every 5 minutes
    setInterval(() => {
      this.cleanupOldData()
    }, 5 * 60 * 1000)
  }

  /**
   * Record request latency for Golden Signals tracking
   */
  recordRequestLatency(endpoint: string, duration: number, statusCode: number) {
    // Store latency for percentile calculations
    this.latencyBuffer.push(duration)
    if (this.latencyBuffer.length > this.bufferSize) {
      this.latencyBuffer.shift()
    }

    // Track request timestamp for traffic calculation
    this.requestTimestamps.push(Date.now())
    
    // Track errors
    this.errorCounts.totalRequests++
    if (statusCode >= 400 && statusCode < 500) {
      this.errorCounts.total4xx++
    } else if (statusCode >= 500) {
      this.errorCounts.total5xx++
    }

    // Log to existing monitoring system
    monitoring.recordResponseTime(endpoint, duration, statusCode)
    
    monitoring.info('Request processed', {
      endpoint,
      duration: `${duration}ms`,
      status: statusCode,
      golden_signals_tracked: true
    })
  }

  /**
   * Calculate latency metrics (Golden Signal #1)
   */
  private calculateLatencyMetrics(): LatencyMetrics {
    if (this.latencyBuffer.length === 0) {
      return { p50: 0, p95: 0, p99: 0, mean: 0, count: 0 }
    }

    const sorted = [...this.latencyBuffer].sort((a, b) => a - b)
    const count = sorted.length

    return {
      p50: this.percentile(sorted, 0.5),
      p95: this.percentile(sorted, 0.95),
      p99: this.percentile(sorted, 0.99),
      mean: sorted.reduce((sum, val) => sum + val, 0) / count,
      count
    }
  }

  /**
   * Calculate traffic metrics (Golden Signal #2)
   */
  private calculateTrafficMetrics(): TrafficMetrics {
    const now = Date.now()
    const windowStart = now - this.windowSize

    // Filter requests in the current window
    const recentRequests = this.requestTimestamps.filter(timestamp => timestamp >= windowStart)
    const requestsPerSecond = recentRequests.length / (this.windowSize / 1000)

    return {
      requestsPerSecond,
      totalRequests: this.errorCounts.totalRequests,
      concurrentConnections: 0 // Would need connection pool tracking
    }
  }

  /**
   * Calculate error metrics (Golden Signal #3)
   */
  private calculateErrorMetrics(): ErrorMetrics {
    const { total4xx, total5xx, totalRequests } = this.errorCounts
    const totalErrors = total4xx + total5xx
    const errorRate = totalRequests > 0 ? (totalErrors / totalRequests) * 100 : 0

    return {
      errorRate,
      total4xx,
      total5xx,
      totalErrors,
      totalRequests
    }
  }

  /**
   * Calculate saturation metrics (Golden Signal #4)
   */
  private calculateSaturationMetrics(): SaturationMetrics {
    const memUsage = process.memoryUsage()
    const cpuUsage = process.cpuUsage()

    // Convert memory to percentage (assuming 1GB max for simplicity)
    const maxMemory = 1024 * 1024 * 1024 // 1GB
    const memoryUsagePercent = (memUsage.heapUsed / maxMemory) * 100

    // CPU usage calculation (simplified)
    const cpuUsagePercent = Math.min(((cpuUsage.user + cpuUsage.system) / 1000000) / 10, 100)

    return {
      cpuUsage: cpuUsagePercent,
      memoryUsage: Math.min(memoryUsagePercent, 100),
      connectionPool: 0, // Would need connection pool monitoring
      queueDepth: 0      // Would need queue monitoring
    }
  }

  /**
   * Get current Golden Signals snapshot
   */
  getGoldenSignalsSnapshot(): GoldenSignalsSnapshot {
    const latency = this.calculateLatencyMetrics()
    const traffic = this.calculateTrafficMetrics()
    const errors = this.calculateErrorMetrics()
    const saturation = this.calculateSaturationMetrics()

    const alertsTriggered: string[] = []
    let overallHealth: 'healthy' | 'degraded' | 'critical' = 'healthy'

    // Check thresholds
    if (errors.errorRate > this.thresholds.errorRate) {
      alertsTriggered.push(`Error rate ${errors.errorRate.toFixed(2)}% exceeds threshold ${this.thresholds.errorRate}%`)
      overallHealth = 'critical'
    }

    if (latency.p95 > this.thresholds.p95Latency) {
      alertsTriggered.push(`P95 latency ${latency.p95}ms exceeds threshold ${this.thresholds.p95Latency}ms`)
      overallHealth = overallHealth === 'critical' ? 'critical' : 'degraded'
    }

    if (saturation.cpuUsage > this.thresholds.cpuUsage) {
      alertsTriggered.push(`CPU usage ${saturation.cpuUsage.toFixed(1)}% exceeds threshold ${this.thresholds.cpuUsage}%`)
      overallHealth = 'critical'
    }

    if (saturation.memoryUsage > this.thresholds.memoryUsage) {
      alertsTriggered.push(`Memory usage ${saturation.memoryUsage.toFixed(1)}% exceeds threshold ${this.thresholds.memoryUsage}%`)
      overallHealth = 'critical'
    }

    return {
      timestamp: new Date().toISOString(),
      latency,
      traffic,
      errors,
      saturation,
      overallHealth,
      alertsTriggered
    }
  }

  /**
   * Register rollback callback function
   */
  onRollbackRequired(callback: () => Promise<void>) {
    this.rollbackCallbacks.push(callback)
  }

  /**
   * Check Golden Signals and trigger rollback if needed
   */
  private async checkGoldenSignalsAndRollback() {
    try {
      const snapshot = this.getGoldenSignalsSnapshot()
      
      // Log current state
      monitoring.info('Golden Signals check', {
        health: snapshot.overallHealth,
        error_rate: `${snapshot.errors.errorRate.toFixed(2)}%`,
        p95_latency: `${snapshot.latency.p95}ms`,
        cpu_usage: `${snapshot.saturation.cpuUsage.toFixed(1)}%`,
        memory_usage: `${snapshot.saturation.memoryUsage.toFixed(1)}%`,
        alerts: snapshot.alertsTriggered.length
      })

      // Check if rollback is needed
      if (snapshot.overallHealth === 'critical' && snapshot.alertsTriggered.length > 0) {
        this.consecutiveFailures++
        
        monitoring.warn(`Critical health detected (failure ${this.consecutiveFailures}/${this.thresholds.consecutiveFailures})`, {
          alerts: snapshot.alertsTriggered,
          health: snapshot.overallHealth
        })

        if (this.consecutiveFailures >= this.thresholds.consecutiveFailures) {
          await this.triggerAutomatedRollback(snapshot)
        }
      } else {
        // Reset consecutive failures on healthy check
        if (this.consecutiveFailures > 0) {
          monitoring.info('System health recovered', {
            previous_failures: this.consecutiveFailures,
            current_health: snapshot.overallHealth
          })
        }
        this.consecutiveFailures = 0
      }

    } catch (error) {
      monitoring.error('Golden Signals check failed', error as Error)
    }
  }

  /**
   * Trigger automated rollback
   */
  private async triggerAutomatedRollback(snapshot: GoldenSignalsSnapshot) {
    monitoring.error('AUTOMATED ROLLBACK TRIGGERED', undefined, {
      reason: 'Golden Signals thresholds exceeded',
      consecutive_failures: this.consecutiveFailures,
      alerts: snapshot.alertsTriggered,
      thresholds: this.thresholds,
      current_metrics: {
        error_rate: snapshot.errors.errorRate,
        p95_latency: snapshot.latency.p95,
        cpu_usage: snapshot.saturation.cpuUsage,
        memory_usage: snapshot.saturation.memoryUsage
      }
    })

    // Execute all registered rollback callbacks
    for (const callback of this.rollbackCallbacks) {
      try {
        await callback()
        monitoring.info('Rollback callback executed successfully')
      } catch (error) {
        monitoring.error('Rollback callback failed', error as Error)
      }
    }

    // Reset consecutive failures after rollback attempt
    this.consecutiveFailures = 0
  }

  /**
   * Calculate percentile from sorted array
   */
  private percentile(sorted: number[], p: number): number {
    if (sorted.length === 0) return 0
    const index = Math.ceil(sorted.length * p) - 1
    return sorted[Math.max(0, Math.min(index, sorted.length - 1))]
  }

  /**
   * Cleanup old data to prevent memory leaks
   */
  private cleanupOldData() {
    const now = Date.now()
    const cutoff = now - this.windowSize

    // Clean old request timestamps
    this.requestTimestamps = this.requestTimestamps.filter(timestamp => timestamp >= cutoff)

    // Reset error counts periodically (every hour)
    const hourlyReset = 60 * 60 * 1000
    if (this.requestTimestamps.length === 0 || (now - this.requestTimestamps[0]) > hourlyReset) {
      this.errorCounts = { total4xx: 0, total5xx: 0, totalRequests: 0 }
      monitoring.info('Golden Signals counters reset')
    }
  }

  /**
   * Get current thresholds configuration
   */
  getThresholds(): RollbackThresholds {
    return { ...this.thresholds }
  }

  /**
   * Update rollback thresholds (use with caution in production)
   */
  updateThresholds(newThresholds: Partial<RollbackThresholds>) {
    Object.assign(this.thresholds, newThresholds)
    monitoring.info('Golden Signals thresholds updated', newThresholds)
  }
}

// Singleton instance
export const goldenSignals = new GoldenSignalsMonitor()

// Middleware wrapper for automatic Golden Signals tracking
export function withGoldenSignals(endpoint: string) {
  return function<T extends (...args: any[]) => Promise<Response>>(
    handler: T
  ): T {
    return (async (...args: any[]) => {
      const startTime = Date.now()
      let statusCode = 200

      try {
        const response = await handler(...args)
        
        // Extract status code from Response object
        statusCode = response.status
        
        return response
      } catch (error) {
        statusCode = 500
        throw error
      } finally {
        const duration = Date.now() - startTime
        goldenSignals.recordRequestLatency(endpoint, duration, statusCode)
      }
    }) as T
  }
}

export default goldenSignals