import { NextResponse } from 'next/server';

/**
 * Flight API Health Endpoint
 * SRE Golden Signals monitoring for flight operations
 * Following SOLID principles with Single Responsibility
 */

interface FlightHealthMetrics {
  latency: number;
  traffic: number;
  errors: number;
  saturation: number;
  timestamp: string;
}

interface HealthResponse {
  status: 'healthy' | 'degraded' | 'unhealthy';
  service: string;
  version: string;
  goldenSignals: FlightHealthMetrics;
  endpoints: {
    search: boolean;
    booking: boolean;
    duffel: boolean;
  };
  slo: {
    availability: number;
    latency_p99: number;
    error_rate: number;
  };
}

class FlightHealthChecker {
  private startTime: number;

  constructor() {
    this.startTime = Date.now();
  }

  /**
   * Check flight API health with Golden Signals
   * Single Responsibility: Health checking only
   */
  async checkHealth(): Promise<HealthResponse> {
    const latencyStart = Date.now();
    
    try {
      // Test critical flight endpoints
      const endpointStatus = await this.checkEndpoints();
      
      // Calculate latency
      const latency = Date.now() - latencyStart;
      
      // Generate Golden Signals metrics
      const goldenSignals = this.generateGoldenSignals(latency);
      
      // Determine overall health status
      const status = this.evaluateHealthStatus(endpointStatus, goldenSignals);
      
      return {
        status,
        service: 'flight-api',
        version: '1.0.0-live',
        goldenSignals,
        endpoints: endpointStatus,
        slo: {
          availability: 99.9,
          latency_p99: 1000,
          error_rate: 0.1
        }
      };
      
    } catch (error) {
      return this.generateErrorResponse(error);
    }
  }

  /**
   * Check availability of critical flight endpoints
   * Interface Segregation: Specific to endpoint checking
   */
  private async checkEndpoints(): Promise<{ search: boolean; booking: boolean; duffel: boolean }> {
    const results = {
      search: false,
      booking: false,
      duffel: false
    };

    try {
      // Check flight search capability (simulated)
      results.search = await this.checkSearchEndpoint();
      
      // Check booking capability (simulated)
      results.booking = await this.checkBookingEndpoint();
      
      // Check Duffel API connection
      results.duffel = await this.checkDuffelConnection();
      
    } catch (error) {
      console.warn('Endpoint check warning:', error);
    }

    return results;
  }

  /**
   * Check flight search endpoint
   * Single Responsibility: Search endpoint verification
   */
  private async checkSearchEndpoint(): Promise<boolean> {
    try {
      // Simulate search endpoint check
      const mockSearchRequest = {
        origin: 'LAX',
        destination: 'JFK',
        date: new Date().toISOString().split('T')[0]
      };
      
      // In real implementation, this would call the actual search API
      // For now, return true to simulate healthy search
      return Promise.resolve(true);
      
    } catch (error) {
      console.error('Search endpoint check failed:', error);
      return false;
    }
  }

  /**
   * Check booking endpoint
   * Single Responsibility: Booking endpoint verification
   */
  private async checkBookingEndpoint(): Promise<boolean> {
    try {
      // Simulate booking endpoint check
      // In real implementation, this would verify booking capabilities
      return Promise.resolve(true);
      
    } catch (error) {
      console.error('Booking endpoint check failed:', error);
      return false;
    }
  }

  /**
   * Check Duffel API connection
   * Dependency Inversion: Depends on Duffel API abstraction
   */
  private async checkDuffelConnection(): Promise<boolean> {
    try {
      const duffelToken = process.env.DUFFEL_ACCESS_TOKEN;
      
      if (!duffelToken) {
        console.warn('Duffel access token not configured');
        return false;
      }

      // Simulate Duffel API health check
      // In real implementation, this would make an actual API call to Duffel
      const mockResponse = await Promise.resolve({
        ok: true,
        status: 200
      });

      return mockResponse.ok && mockResponse.status === 200;
      
    } catch (error) {
      console.error('Duffel connection check failed:', error);
      return false;
    }
  }

  /**
   * Generate Golden Signals metrics
   * Single Responsibility: Metrics generation
   */
  private generateGoldenSignals(latency: number): FlightHealthMetrics {
    return {
      latency: latency,
      traffic: this.calculateTrafficMetric(),
      errors: 0, // Reset on successful health check
      saturation: this.calculateSaturationMetric(),
      timestamp: new Date().toISOString()
    };
  }

  /**
   * Calculate traffic metric (requests per second)
   * Single Responsibility: Traffic calculation
   */
  private calculateTrafficMetric(): number {
    // Simulate traffic calculation
    // In real implementation, this would track actual request rates
    return Math.floor(Math.random() * 100) + 10;
  }

  /**
   * Calculate saturation metric (resource utilization)
   * Single Responsibility: Saturation calculation
   */
  private calculateSaturationMetric(): number {
    // Simulate resource utilization
    const memUsage = process.memoryUsage();
    return Math.floor((memUsage.heapUsed / memUsage.heapTotal) * 100);
  }

  /**
   * Evaluate overall health status
   * Open/Closed Principle: Extensible for new health criteria
   */
  private evaluateHealthStatus(
    endpoints: { search: boolean; booking: boolean; duffel: boolean },
    signals: FlightHealthMetrics
  ): 'healthy' | 'degraded' | 'unhealthy' {
    
    // Count healthy endpoints
    const healthyEndpoints = Object.values(endpoints).filter(Boolean).length;
    const totalEndpoints = Object.keys(endpoints).length;
    
    // Evaluate based on Golden Signals SLOs
    const highLatency = signals.latency > 2000; // 2 second threshold
    const highSaturation = signals.saturation > 85; // 85% threshold
    
    if (healthyEndpoints === totalEndpoints && !highLatency && !highSaturation) {
      return 'healthy';
    } else if (healthyEndpoints >= totalEndpoints / 2) {
      return 'degraded';
    } else {
      return 'unhealthy';
    }
  }

  /**
   * Generate error response
   * Single Responsibility: Error response generation
   */
  private generateErrorResponse(error: any): HealthResponse {
    return {
      status: 'unhealthy',
      service: 'flight-api',
      version: '1.0.0-live',
      goldenSignals: {
        latency: 0,
        traffic: 0,
        errors: 1,
        saturation: 0,
        timestamp: new Date().toISOString()
      },
      endpoints: {
        search: false,
        booking: false,
        duffel: false
      },
      slo: {
        availability: 99.9,
        latency_p99: 1000,
        error_rate: 0.1
      }
    };
  }
}

/**
 * GET /api/flights/health
 * Flight API health check endpoint with Golden Signals
 * Liskov Substitution: Can replace any health check endpoint
 */
export async function GET() {
  const healthChecker = new FlightHealthChecker();
  
  try {
    const healthResponse = await healthChecker.checkHealth();
    
    // Return appropriate HTTP status based on health
    const httpStatus = {
      'healthy': 200,
      'degraded': 200, // Still operational but with warnings
      'unhealthy': 503
    }[healthResponse.status];

    return NextResponse.json(healthResponse, { status: httpStatus });
    
  } catch (error) {
    console.error('Flight health check failed:', error);
    
    return NextResponse.json({
      status: 'unhealthy',
      service: 'flight-api',
      error: 'Health check failed',
      timestamp: new Date().toISOString()
    }, { status: 503 });
  }
}