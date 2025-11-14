/**
 * TelemetryService - MLOps/Monitoring Service
 * Tracks performance metrics, errors, and usage statistics
 *
 * OPTIMIZATION #5: Event Batching
 * Reduces I/O operations by batching events instead of sending individually.
 * Expected improvement: ~50% reduction in I/O calls (10 events = 1 batch)
 */
interface TelemetryEvent {
  event: string;
  props?: Record<string, any>;
  ts?: number;
}

export class TelemetryService {
  private apiBaseUrl: string;
  private startTime: number = 0;

  // Optimization #5: Event batching configuration
  private eventQueue: TelemetryEvent[] = [];
  private readonly BATCH_SIZE = 10;
  private readonly BATCH_TIMEOUT_MS = 5000;
  private flushTimer: NodeJS.Timeout | null = null;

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
   * Flush queued events to backend (Optimization #5)
   */
  private async flush(): Promise<void> {
    if (this.eventQueue.length === 0) return;

    const eventsToSend = [...this.eventQueue];
    this.eventQueue = [];

    // Clear timer if one was set
    if (this.flushTimer) {
      clearTimeout(this.flushTimer);
      this.flushTimer = null;
    }

    // Try to send batch to backend, but don't block on failure
    return fetch(`${this.apiBaseUrl}/api/telemetry/batch`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ batch: eventsToSend, count: eventsToSend.length })
    }).catch((err) => {
      console.warn("Batch telemetry failed:", err);
      // Log locally as fallback
      console.log(`[TELEMETRY BATCH] ${eventsToSend.length} events`, eventsToSend);
    }).then(() => {
      // Reset timer after logging
      this.startTime = 0;
    });
  }

  /**
   * Post telemetry event (batched)
   * Events are queued and sent in batches for efficiency (Optimization #5)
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

    this.eventQueue.push(eventData);

    // Flush if batch is full
    if (this.eventQueue.length >= this.BATCH_SIZE) {
      return this.flush();
    }

    // Set flush timer if not already set
    if (!this.flushTimer) {
      this.flushTimer = setTimeout(() => this.flush(), this.BATCH_TIMEOUT_MS);
    }

    return Promise.resolve();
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

  /**
   * Force flush all pending events (useful before page unload)
   */
  async flushAll(): Promise<void> {
    return this.flush();
  }
}

// Export singleton instance
export const telemetryService = new TelemetryService();

