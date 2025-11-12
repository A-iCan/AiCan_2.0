/**
 * TelemetryService - MLOps/Monitoring Service
 * Tracks performance metrics, errors, and usage statistics
 */
interface TelemetryEvent {
  event: string;
  props?: Record<string, any>;
  ts?: number;
}

export class TelemetryService {
  private apiBaseUrl: string;
  private startTime: number = 0;

  constructor(apiBaseUrl: string = '') {
    this.apiBaseUrl = apiBaseUrl;
  }

  /**
   * Start performance timer
   */
  startTimer(): void {
    this.startTime = performance.now();
  }

  /**
   * Get elapsed time since startTimer() was called
   */
  private getDuration(): number {
    if (this.startTime === 0) return 0;
    return performance.now() - this.startTime;
  }

  /**
   * Post telemetry event to backend
   */
  post(event: string, props?: Record<string, any>): Promise<void> {
    const eventData: TelemetryEvent = {
      event,
      props: {
        ...props,
        duration: props?.duration || this.getDuration()
      },
      ts: Date.now()
    };

    // Try to send to backend, but don't block on failure
    return fetch(`${this.apiBaseUrl}/api/telemetry`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(eventData)
    }).catch((err) => {
      console.warn("Telemetry failed:", err);
      // Log locally as fallback
      console.log(`[TELEMETRY] ${event}`, eventData);
    }).then(() => {
      // Reset timer after logging
      if (event === 'ANALYSIS_COMPLETE' || event === 'ANALYSIS_ERROR') {
        this.startTime = 0;
      }
    });
  }

  /**
   * Log analysis completion
   */
  logAnalysisComplete(details: Record<string, any>): void {
    this.post('ANALYSIS_COMPLETE', details);
  }

  /**
   * Log analysis error
   */
  logError(error: string, pipeline: string = 'HYBRID_NEXUS_V1'): void {
    this.post('ANALYSIS_ERROR', { error, pipeline });
  }
}

// Export singleton instance
export const telemetryService = new TelemetryService();

