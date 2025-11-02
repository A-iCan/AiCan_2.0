/**
 * Enterprise Metrics Collection Service
 * Following Google SRE, AWS CloudWatch, and Microsoft Azure Monitor patterns
 */

// // import luxon temporarily disabled

export interface MetricPoint {
  timestamp: string;
  value: number;
  tags?: Record<string, string>;
}

export interface GoldenSignals {
  latency: MetricPoint[];
  traffic: MetricPoint[];
  errors: MetricPoint[];
  saturation: MetricPoint[];
}

export interface SystemMetrics {
  memory_usage: MetricPoint[];
  cpu_usage: MetricPoint[];
  response_time: MetricPoint[];
  uptime: MetricPoint[];
}

export class MetricsCollector {
  private static instance: MetricsCollector;
  private goldenSignals: GoldenSignals;
  private systemMetrics: SystemMetrics;
  private maxDataPoints: number = 100; // Keep last 100 data points
  
  private constructor() {
    this.goldenSignals = {
      latency: [],
      traffic: [],
      errors: [],
      saturation: []
    };
    
    this.systemMetrics = {
      memory_usage: [],
      cpu_usage: [],
      response_time: [],
      uptime: []
    };
  }

  public static getInstance(): MetricsCollector {
    if (!MetricsCollector.instance) {
      MetricsCollector.instance = new MetricsCollector();
    }
    return MetricsCollector.instance;
  }

  /**
   * Record latency metric (Google SRE Golden Signal #1)
   */
  public recordLatency(responseTime: number, endpoint?: string): void {
    const point: MetricPoint = {
      timestamp: DateTime.now().toISO(),
      value: responseTime,
      tags: endpoint ? { endpoint } : undefined
    };
    
    this.addMetricPoint(this.goldenSignals.latency, point);
  }

  /**
   * Record traffic metric (Google SRE Golden Signal #2)
   */
  public recordTraffic(requestCount: number, endpoint?: string): void {
    const point: MetricPoint = {
      timestamp: DateTime.now().toISO(),
      value: requestCount,
      tags: endpoint ? { endpoint } : undefined
    };
    
    this.addMetricPoint(this.goldenSignals.traffic, point);
  }

  /**
   * Record error metric (Google SRE Golden Signal #3)
   */
  public recordError(errorCount: number, errorType?: string): void {
    const point: MetricPoint = {
      timestamp: DateTime.now().toISO(),
      value: errorCount,
      tags: errorType ? { error_type: errorType } : undefined
    };
    
    this.addMetricPoint(this.goldenSignals.errors, point);
  }

  /**
   * Record saturation metric (Google SRE Golden Signal #4)
   */
  public recordSaturation(utilizationPercent: number, resource?: string): void {
    const point: MetricPoint = {
      timestamp: DateTime.now().toISO(),
      value: utilizationPercent,
      tags: resource ? { resource } : undefined
    };
    
    this.addMetricPoint(this.goldenSignals.saturation, point);
  }

  /**
   * Record system memory usage
   */
  public recordMemoryUsage(memoryMB: number): void {
    const point: MetricPoint = {
      timestamp: DateTime.now().toISO(),
      value: memoryMB
    };
    
    this.addMetricPoint(this.systemMetrics.memory_usage, point);
  }

  /**
   * Record CPU usage
   */
  public recordCPUUsage(cpuPercent: number): void {
    const point: MetricPoint = {
      timestamp: DateTime.now().toISO(),
      value: cpuPercent
    };
    
    this.addMetricPoint(this.systemMetrics.cpu_usage, point);
  }

  /**
   * Record response time
   */
  public recordResponseTime(responseTimeMs: number, endpoint?: string): void {
    const point: MetricPoint = {
      timestamp: DateTime.now().toISO(),
      value: responseTimeMs,
      tags: endpoint ? { endpoint } : undefined
    };
    
    this.addMetricPoint(this.systemMetrics.response_time, point);
  }

  /**
   * Record system uptime
   */
  public recordUptime(uptimeSeconds: number): void {
    const point: MetricPoint = {
      timestamp: DateTime.now().toISO(),
      value: uptimeSeconds
    };
    
    this.addMetricPoint(this.systemMetrics.uptime, point);
  }

  /**
   * Get Golden Signals metrics
   */
  public getGoldenSignals(): GoldenSignals {
    return { ...this.goldenSignals };
  }

  /**
   * Get System metrics
   */
  public getSystemMetrics(): SystemMetrics {
    return { ...this.systemMetrics };
  }

  /**
   * Calculate SLO compliance (Service Level Objective)
   * Following Google SRE practices for error budget calculation
   */
  public calculateSLOCompliance(targetUptime: number = 99.9): {
    uptime: number;
    errorBudget: number;
    compliance: 'compliant' | 'warning' | 'breach';
  } {
    const recentErrors = this.goldenSignals.errors.slice(-24); // Last 24 data points
    const totalRequests = this.goldenSignals.traffic.slice(-24);
    
    if (recentErrors.length === 0 || totalRequests.length === 0) {
      return { uptime: 100, errorBudget: 100, compliance: 'compliant' };
    }

    const totalErrorCount = recentErrors.reduce((sum, point) => sum + point.value, 0);
    const totalRequestCount = totalRequests.reduce((sum, point) => sum + point.value, 0);
    
    const errorRate = totalRequestCount > 0 ? (totalErrorCount / totalRequestCount) * 100 : 0;
    const actualUptime = 100 - errorRate;
    const errorBudget = Math.max(0, 100 - targetUptime);
    const usedErrorBudget = Math.max(0, targetUptime - actualUptime);
    const remainingErrorBudget = Math.max(0, errorBudget - usedErrorBudget);
    
    let compliance: 'compliant' | 'warning' | 'breach' = 'compliant';
    if (actualUptime < targetUptime) {
      compliance = remainingErrorBudget > 0 ? 'warning' : 'breach';
    }

    return {
      uptime: actualUptime,
      errorBudget: remainingErrorBudget,
      compliance
    };
  }

  /**
   * Get performance percentiles (P50, P95, P99)
   * Following AWS CloudWatch and Datadog patterns
   */
  public getLatencyPercentiles(): {
    p50: number;
    p95: number;
    p99: number;
  } {
    const latencyValues = this.goldenSignals.latency
      .slice(-100) // Last 100 data points
      .map(point => point.value)
      .sort((a, b) => a - b);

    if (latencyValues.length === 0) {
      return { p50: 0, p95: 0, p99: 0 };
    }

    const p50Index = Math.floor(latencyValues.length * 0.5);
    const p95Index = Math.floor(latencyValues.length * 0.95);
    const p99Index = Math.floor(latencyValues.length * 0.99);

    return {
      p50: latencyValues[p50Index] || 0,
      p95: latencyValues[p95Index] || 0,
      p99: latencyValues[p99Index] || 0
    };
  }

  /**
   * Clean up old metrics to prevent memory leaks
   */
  public cleanupOldMetrics(): void {
    const cutoffTime = DateTime.now().minus({ hours: 24 }).toISO();
    
    // Clean Golden Signals
    Object.keys(this.goldenSignals).forEach(key => {
      const typedKey = key as keyof GoldenSignals;
      this.goldenSignals[typedKey] = this.goldenSignals[typedKey].filter(
        point => point.timestamp > cutoffTime
      );
    });

    // Clean System Metrics
    Object.keys(this.systemMetrics).forEach(key => {
      const typedKey = key as keyof SystemMetrics;
      this.systemMetrics[typedKey] = this.systemMetrics[typedKey].filter(
        point => point.timestamp > cutoffTime
      );
    });
  }

  /**
   * Add metric point and maintain max data points limit
   */
  private addMetricPoint(metricArray: MetricPoint[], point: MetricPoint): void {
    metricArray.push(point);
    
    // Keep only the most recent data points
    if (metricArray.length > this.maxDataPoints) {
      metricArray.splice(0, metricArray.length - this.maxDataPoints);
    }
  }

  /**
   * Start automatic cleanup interval
   */
  public startCleanupInterval(): void {
    // Clean up old metrics every hour
    setInterval(() => {
      this.cleanupOldMetrics();
    }, 60 * 60 * 1000);
  }

  /**
   * Export metrics for external monitoring systems (Prometheus, DataDog, etc.)
   */
  public exportMetrics(): {
    golden_signals: GoldenSignals;
    system_metrics: SystemMetrics;
    slo_compliance: {
      uptime: number;
      errorBudget: number;
      compliance: 'compliant' | 'warning' | 'breach';
    };
    latency_percentiles: {
      p50: number;
      p95: number;
      p99: number;
    };
    export_timestamp: string;
  } {
    return {
      golden_signals: this.getGoldenSignals(),
      system_metrics: this.getSystemMetrics(),
      slo_compliance: this.calculateSLOCompliance(),
      latency_percentiles: this.getLatencyPercentiles(),
      export_timestamp: DateTime.now().toISO()
    };
  }
}