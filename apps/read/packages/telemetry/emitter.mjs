/**
 * Telemetry Event Emitter
 * Lightweight client for emitting impression, engagement, and monetization events
 * Events are persisted to Redis/KV for bandit learning
 */

export class TelemetryEmitter {
  constructor(config = {}) {
    this.endpoint = config.endpoint || process.env.TELEMETRY_ENDPOINT || null;
    this.bufferSize = config.bufferSize || 100;
    this.flushInterval = config.flushInterval || 5000; // 5 seconds
    this.buffer = [];
    this.autoFlush = config.autoFlush !== false;
    
    if (this.autoFlush) {
      this.startAutoFlush();
    }
  }

  /**
   * Emit an impression event
   */
  impression({ videoId, experiment_id, variant_id, context = {}, correlation_id }) {
    return this.emit('impression', {
      ts: new Date().toISOString(),
      videoId,
      experiment_id,
      variant_id,
      context,
      correlation_id: correlation_id || this.generateCorrelationId()
    });
  }

  /**
   * Emit an engagement event
   */
  engagement({ videoId, event_type, payload = {}, correlation_id }) {
    return this.emit('engagement', {
      ts: new Date().toISOString(),
      videoId,
      event_type,
      payload,
      correlation_id: correlation_id || this.generateCorrelationId()
    });
  }

  /**
   * Emit a monetization event
   */
  monetization({ videoId, revenue, currency = 'USD', correlation_id }) {
    return this.emit('monetization', {
      ts: new Date().toISOString(),
      videoId,
      revenue,
      currency,
      correlation_id: correlation_id || this.generateCorrelationId()
    });
  }

  /**
   * Generic emit function
   */
  async emit(eventType, eventData) {
    const event = {
      event_type: eventType,
      ...eventData
    };

    this.buffer.push(event);

    // Flush if buffer is full
    if (this.buffer.length >= this.bufferSize) {
      await this.flush();
    }

    return event;
  }

  /**
   * Flush events to the endpoint
   */
  async flush() {
    if (this.buffer.length === 0) return;

    const events = [...this.buffer];
    this.buffer = [];

    if (!this.endpoint) {
      // No endpoint configured, log locally (dev mode)
      console.log('[Telemetry] Events (no endpoint):', events.length);
      return events;
    }

    try {
      const response = await fetch(this.endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ events })
      });

      if (!response.ok) {
        console.error('[Telemetry] Flush failed:', response.status);
        // Re-add events to buffer for retry (efficient concatenation)
        this.buffer = [...events, ...this.buffer];
      }

      return events;
    } catch (err) {
      console.error('[Telemetry] Flush error:', err);
      // Re-add events to buffer for retry (efficient concatenation)
      this.buffer = [...events, ...this.buffer];
      throw err;
    }
  }

  /**
   * Start auto-flush interval
   */
  startAutoFlush() {
    this.flushTimer = setInterval(() => {
      this.flush().catch(err => console.error('[Telemetry] Auto-flush error:', err));
    }, this.flushInterval);
  }

  /**
   * Stop auto-flush
   */
  stopAutoFlush() {
    if (this.flushTimer) {
      clearInterval(this.flushTimer);
      this.flushTimer = null;
    }
  }

  /**
   * Generate a unique correlation ID
   */
  generateCorrelationId() {
    return `${Date.now()}-${Math.random().toString(36).substring(2, 11)}`;
  }

  /**
   * Close and cleanup
   */
  async close() {
    this.stopAutoFlush();
    await this.flush();
  }
}

// Singleton instance
let defaultEmitter = null;

export function getEmitter(config) {
  if (!defaultEmitter) {
    defaultEmitter = new TelemetryEmitter(config);
  }
  return defaultEmitter;
}

export function emit(eventType, eventData) {
  return getEmitter().emit(eventType, eventData);
}
