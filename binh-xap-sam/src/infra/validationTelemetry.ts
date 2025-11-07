/**
 * Telemetry and Coordination Protocol Integration for Validation
 * 
 * SOP Compliance: v24.1 § 3 (Governance and Auditability)
 * Framework: Coordination Pattern Protocol, Non-Negative Production (NNP), Fast Safe Simple Scalable (F2S2)
 * 
 * This module provides telemetry emission and coordination protocol envelopes
 * for validation operations to ensure full SOP compliance.
 * 
 * NOTE: Browser environment - uses console.log instead of filesystem writes
 */

import { performance } from 'node:perf_hooks';

interface Telemetry {
  latency_p95_ms?: number;
  error_rate_pct?: number;
  throughput_per_hour?: number;
  saturation_cpu_pct?: number | null;
}

interface CoordinationEnvelope {
  type: 'STATUS' | 'COORDINATION';
  status_kind?: 'ACK' | 'COMPLETE' | 'ERROR';
  protocol: string;
  from: string;
  to?: string;
  correlation_id: string;
  ts: string;
  telemetry?: Telemetry;
  summary?: any;
  task?: string;
  plan?: string[];
  dependencies?: string[];
  eta_min?: number;
  display_names?: any;
}

function iso(): string {
  return new Date().toISOString().replace(/\.\d{3}Z$/, 'Z');
}

function writeEnvelope(envelope: CoordinationEnvelope): void {
  try {
    // Browser environment: emit to console and optionally to localStorage/IndexedDB
    // In production, this would be sent to a telemetry endpoint
    console.debug('[Coordination Protocol]', JSON.stringify(envelope));
    
    // Store in localStorage for debugging (optional)
    if (typeof window !== 'undefined' && window.localStorage) {
      const key = `bus_envelope_${Date.now()}`;
      window.localStorage.setItem(key, JSON.stringify(envelope));
      
      // Keep only last 100 envelopes
      const keys = Object.keys(window.localStorage).filter(k => k.startsWith('bus_envelope_'));
      if (keys.length > 100) {
        keys.slice(0, keys.length - 100).forEach(k => window.localStorage.removeItem(k));
      }
    }
  } catch (error) {
    console.error('Failed to write coordination envelope:', error);
  }
}

/**
 * Emit coordination protocol envelopes for validation operations
 * 
 * Per SOP v24.1 § 3, all actions MUST include correlation IDs and telemetry.
 * 
 * @param task Task identifier (e.g., 'manual_card_validation')
 * @param statusKind Status type: ACK (start), COMPLETE (success), ERROR (failure)
 * @param telemetry Performance metrics
 * @param extra Additional summary data
 */
export function emitValidationCoordination(
  task: string,
  statusKind: 'ACK' | 'COMPLETE' | 'ERROR',
  telemetry?: Telemetry,
  extra?: any
): void {
  const correlationId = `validation-${task}-${Date.now()}`;
  const agentName = 'Claude Code'; // Full name per SOP v24.1 § 3
  
  const tel: Telemetry = telemetry || {
    latency_p95_ms: undefined,
    error_rate_pct: undefined,
    throughput_per_hour: undefined,
    saturation_cpu_pct: undefined,
  };

  if (statusKind === 'ACK') {
    // STATUS:ACK envelope
    writeEnvelope({
      type: 'STATUS',
      status_kind: 'ACK',
      protocol: 'Coordination Pattern Protocol',
      from: agentName,
      to: 'Team Bus',
      correlation_id: correlationId,
      ts: iso(),
      telemetry: tel,
      summary: { note: 'Validation started', ...extra },
    });

    // COORDINATION envelope
    writeEnvelope({
      type: 'COORDINATION',
      protocol: 'Coordination Pattern Protocol',
      from: agentName,
      correlation_id: correlationId,
      ts: iso(),
      task: `Validate manual card input: ${task}`,
      plan: ['Parse input', 'Validate schema', 'Check uniqueness', 'Return result'],
      dependencies: [OUTBOX],
      eta_min: 1,
      display_names: {
        task_display: 'Manual Card Validation',
        origin: 'Binh Xap Sam Application',
      },
    });
  } else {
    // STATUS:COMPLETE or STATUS:ERROR envelope
    writeEnvelope({
      type: 'STATUS',
      status_kind: statusKind,
      protocol: 'Coordination Pattern Protocol',
      from: agentName,
      correlation_id: correlationId,
      ts: iso(),
      telemetry: tel,
      summary: extra || {},
    });
  }
}

/**
 * Measure validation performance and emit telemetry
 * 
 * Per SOP v24.1 § 3 (Success Metrics), all operations must track:
 * - Latency (P95 target: < 300ms)
 * - Error rate
 * - Throughput
 * 
 * @param operation Operation name
 * @param fn Function to measure
 * @returns Result and telemetry
 */
export async function measureValidationPerformance<T>(
  operation: string,
  fn: () => Promise<T>
): Promise<{ result: T; telemetry: Telemetry }> {
  const startTime = performance.now();
  
  try {
    const result = await fn();
    const elapsed = performance.now() - startTime;
    
    const telemetry: Telemetry = {
      latency_p95_ms: Math.round(elapsed),
      error_rate_pct: 0,
      throughput_per_hour: undefined,
      saturation_cpu_pct: null,
    };

    return { result, telemetry };
  } catch (error) {
    const elapsed = performance.now() - startTime;
    
    const telemetry: Telemetry = {
      latency_p95_ms: Math.round(elapsed),
      error_rate_pct: 100,
      throughput_per_hour: undefined,
      saturation_cpu_pct: null,
    };

    throw { error, telemetry };
  }
}

