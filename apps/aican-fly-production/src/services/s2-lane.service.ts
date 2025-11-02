// LANE 3 (DevAge): S² Lane Routing and Performance Validation
// SOLID Principle: Single Responsibility & Dependency Inversion

import { IS2LaneService, ILoggingService, IConfigService } from './interfaces';
import { IS2LaneRequest, IS2LaneResponse } from '@/types/flight.types';
import axios from 'axios';

export class S2LaneRoutingService implements IS2LaneService {
  private readonly s2ApiUrl: string;
  private readonly s2Token: string;

  constructor(
    private readonly logging: ILoggingService,
    private readonly config: IConfigService
  ) {
    this.s2ApiUrl = config.get<string>('S2_API_URL') || 'http://127.0.0.1:5100';
    this.s2Token = config.getRequired<string>('AICAN_RELAY_TOKEN');
  }

  async routeToLane(request: IS2LaneRequest): Promise<IS2LaneResponse> {
    const startTime = Date.now();

    try {
      await this.logging.logInfo('Routing request to S² lane', {
        laneType: request.laneType,
        operation: request.operation,
        priority: request.priority
      });

      // Route based on lane type
      const response = await this.routeByLaneType(request);
      
      const processingTime = Date.now() - startTime;
      
      // Log performance metrics
      await this.logging.logMetric('s2_lane_routing_time', processingTime, {
        laneType: request.laneType,
        operation: request.operation,
        priority: request.priority,
        status: response.status
      });

      // Validate response time based on priority
      await this.validatePerformance(request, processingTime);

      return response;

    } catch (error) {
      const processingTime = Date.now() - startTime;
      
      await this.logging.logError(error as Error, {
        laneType: request.laneType,
        operation: request.operation,
        processingTime
      });

      return {
        laneType: request.laneType,
        operation: request.operation,
        status: 'error',
        error: (error as Error).message,
        timestamp: new Date().toISOString()
      };
    }
  }

  async getStatus(): Promise<{ status: string; activeAgents: number }> {
    try {
      // Check S² system status via relay API
      const response = await axios.get(`${this.s2ApiUrl}/status`, {
        headers: {
          'Authorization': `Bearer ${this.s2Token}`,
          'Content-Type': 'application/json'
        },
        timeout: 5000
      });

      const status = response.data;
      
      await this.logging.logInfo('S² system status retrieved', status);
      
      return {
        status: status.system || 'unknown',
        activeAgents: status.activeAgents || 0
      };

    } catch (error) {
      await this.logging.logError(error as Error, {
        operation: 'get_s2_status'
      });

      return {
        status: 'error',
        activeAgents: 0
      };
    }
  }

  private async routeByLaneType(request: IS2LaneRequest): Promise<IS2LaneResponse> {
    const laneEndpoints = {
      DevArch: '/lane/devarch',
      DevAge: '/lane/devage', 
      DevOps: '/lane/devops'
    };

    const endpoint = laneEndpoints[request.laneType];
    if (!endpoint) {
      throw new Error(`Unknown lane type: ${request.laneType}`);
    }

    const response = await axios.post(`${this.s2ApiUrl}${endpoint}`, {
      operation: request.operation,
      data: request.data,
      priority: request.priority,
      timestamp: new Date().toISOString()
    }, {
      headers: {
        'Authorization': `Bearer ${this.s2Token}`,
        'Content-Type': 'application/json'
      },
      timeout: this.getTimeoutForPriority(request.priority)
    });

    return {
      laneType: request.laneType,
      operation: request.operation,
      status: 'success',
      data: response.data,
      timestamp: new Date().toISOString()
    };
  }

  private async validatePerformance(request: IS2LaneRequest, processingTime: number): Promise<void> {
    const performanceThresholds = {
      critical: 500,  // 500ms max for critical requests
      high: 1000,     // 1s max for high priority
      medium: 2000,   // 2s max for medium priority
      low: 5000       // 5s max for low priority
    };

    const threshold = performanceThresholds[request.priority];
    
    if (processingTime > threshold) {
      await this.logging.logWarning('S² lane performance threshold exceeded', {
        laneType: request.laneType,
        operation: request.operation,
        priority: request.priority,
        processingTime,
        threshold,
        exceedBy: processingTime - threshold
      });

      // Log performance degradation metric
      await this.logging.logMetric('s2_lane_performance_degradation', 1, {
        laneType: request.laneType,
        priority: request.priority,
        severity: processingTime > threshold * 2 ? 'severe' : 'moderate'
      });
    }
  }

  private getTimeoutForPriority(priority: string): number {
    const timeouts = {
      critical: 1000,  // 1s timeout for critical
      high: 2000,      // 2s timeout for high
      medium: 5000,    // 5s timeout for medium
      low: 10000       // 10s timeout for low
    };

    return timeouts[priority as keyof typeof timeouts] || 5000;
  }
}

// Performance monitoring wrapper for S² lanes
export class S2PerformanceMonitor implements IS2LaneService {
  private readonly performanceHistory: Map<string, number[]> = new Map();

  constructor(
    private readonly baseService: IS2LaneService,
    private readonly logging: ILoggingService
  ) {}

  async routeToLane(request: IS2LaneRequest): Promise<IS2LaneResponse> {
    const startTime = Date.now();
    const performanceKey = `${request.laneType}:${request.operation}`;

    try {
      const response = await this.baseService.routeToLane(request);
      const processingTime = Date.now() - startTime;

      // Track performance history
      this.trackPerformance(performanceKey, processingTime);

      // Calculate and log performance trends
      await this.logPerformanceTrends(performanceKey, processingTime);

      return response;

    } catch (error) {
      const processingTime = Date.now() - startTime;
      this.trackPerformance(performanceKey, processingTime);
      throw error;
    }
  }

  async getStatus(): Promise<{ status: string; activeAgents: number }> {
    const status = await this.baseService.getStatus();
    
    // Enhance status with performance metrics
    const performanceMetrics = this.calculateOverallPerformance();
    
    await this.logging.logMetric('s2_overall_performance_score', performanceMetrics.score, {
      average_response_time: performanceMetrics.averageResponseTime.toString(),
      performance_trend: performanceMetrics.trend
    });

    return status;
  }

  private trackPerformance(key: string, processingTime: number): void {
    if (!this.performanceHistory.has(key)) {
      this.performanceHistory.set(key, []);
    }

    const history = this.performanceHistory.get(key)!;
    history.push(processingTime);

    // Keep only last 100 measurements to prevent memory growth
    if (history.length > 100) {
      history.shift();
    }
  }

  private async logPerformanceTrends(key: string, currentTime: number): Promise<void> {
    const history = this.performanceHistory.get(key) || [];
    
    if (history.length < 5) return; // Need at least 5 data points

    const recentAverage = history.slice(-5).reduce((a, b) => a + b, 0) / 5;
    const overallAverage = history.reduce((a, b) => a + b, 0) / history.length;

    const trend = recentAverage > overallAverage * 1.2 ? 'degrading' : 
                  recentAverage < overallAverage * 0.8 ? 'improving' : 'stable';

    await this.logging.logMetric('s2_lane_performance_trend', recentAverage, {
      lane_operation: key,
      trend,
      current_time: currentTime.toString(),
      recent_average: recentAverage.toString(),
      overall_average: overallAverage.toString()
    });
  }

  private calculateOverallPerformance(): {
    score: number;
    averageResponseTime: number;
    trend: string;
  } {
    const allTimes: number[] = [];
    
    for (const times of this.performanceHistory.values()) {
      allTimes.push(...times);
    }

    if (allTimes.length === 0) {
      return { score: 0, averageResponseTime: 0, trend: 'unknown' };
    }

    const averageResponseTime = allTimes.reduce((a, b) => a + b, 0) / allTimes.length;
    
    // Calculate performance score (0-100) based on response time thresholds
    const score = Math.max(0, Math.min(100, 
      100 - (averageResponseTime / 50) // Penalize slower response times
    ));

    // Determine trend based on recent vs older performance
    const halfPoint = Math.floor(allTimes.length / 2);
    const olderAvg = allTimes.slice(0, halfPoint).reduce((a, b) => a + b, 0) / halfPoint;
    const recentAvg = allTimes.slice(halfPoint).reduce((a, b) => a + b, 0) / (allTimes.length - halfPoint);

    const trend = recentAvg > olderAvg * 1.1 ? 'degrading' :
                  recentAvg < olderAvg * 0.9 ? 'improving' : 'stable';

    return { score, averageResponseTime, trend };
  }
}

// Factory for creating S² lane services
export class S2LaneServiceFactory {
  static create(
    logging: ILoggingService,
    config: IConfigService,
    enablePerformanceMonitoring = true
  ): IS2LaneService {
    let service: IS2LaneService = new S2LaneRoutingService(logging, config);

    if (enablePerformanceMonitoring) {
      service = new S2PerformanceMonitor(service, logging);
    }

    return service;
  }
}